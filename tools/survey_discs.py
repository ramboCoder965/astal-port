#!/usr/bin/env python3
"""Read-only survey of the supplied Astal MODE1/2352 discs; no game bytes in report."""
import argparse
import hashlib
import json
from pathlib import Path

SECTOR = 2352
PAYLOAD = 2048
SYNC = b'\x00' + b'\xff' * 10 + b'\x00'


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


class Disc:
    def __init__(self, path):
        self.path = path
        self.stream = path.open('rb')
        self.sectors = path.stat().st_size // SECTOR
        if path.stat().st_size % SECTOR:
            self.stream.close()
            raise ValueError(f'Partial raw sector: {path}')

    def read(self, lba, size):
        if lba < 0 or size < 0 or lba * PAYLOAD + size > self.sectors * PAYLOAD:
            raise ValueError('Extent outside image')
        result = bytearray()
        while len(result) < size:
            self.stream.seek(lba * SECTOR)
            raw = self.stream.read(SECTOR)
            if len(raw) != SECTOR or raw[:12] != SYNC or raw[15] != 1:
                raise ValueError(f'Not a MODE1 sector at LBA {lba}')
            result.extend(raw[16:16 + min(PAYLOAD, size - len(result))])
            lba += 1
        return bytes(result)

    def close(self):
        self.stream.close()


def dual(record, start, width):
    little = int.from_bytes(record[start:start + width], 'little')
    big = int.from_bytes(record[start + width:start + width * 2], 'big')
    if little != big:
        raise ValueError('ISO endian copies disagree')
    return little


def record_fields(record):
    if len(record) < 34 or record[0] != len(record):
        raise ValueError('Invalid ISO directory record')
    if record[25] & 0x80 or record[26] or record[27] or record[1]:
        raise ValueError('Unsupported multi-extent/interleaved/extended-attribute file')
    name_size = record[32]
    if 33 + name_size > len(record):
        raise ValueError('Truncated ISO name')
    return dual(record, 2, 4), dual(record, 10, 4), record[25], record[33:33 + name_size]


def extract(disc, destination):
    pvd = disc.read(16, PAYLOAD)
    if pvd[:7] != b'\x01CD001\x01' or dual(pvd, 128, 2) != PAYLOAD:
        raise ValueError('Expected primary ISO9660 descriptor with 2048-byte blocks')
    total = dual(pvd, 80, 4)
    # This mixed-mode disc counts the audio track in its volume size.
    # Every actual file extent is still checked against the data track by read().
    files = []
    visited = set()

    def walk(record, relative):
        lba, size, flags, _ = record_fields(record)
        if lba * PAYLOAD + size > total * PAYLOAD:
            raise ValueError('Extent outside ISO volume')
        if flags & 2:
            if (lba, size) in visited:
                raise ValueError('Directory cycle or alias')
            visited.add((lba, size))
            data = disc.read(lba, size)
            cursor = 0
            while cursor < len(data):
                length = data[cursor]
                if not length:
                    cursor = (cursor // PAYLOAD + 1) * PAYLOAD
                    continue
                if cursor + length > len(data) or cursor % PAYLOAD + length > PAYLOAD:
                    raise ValueError('Directory record crosses sector or extent')
                child = data[cursor:cursor + length]
                _, _, _, name = record_fields(child)
                if name not in (b'\x00', b'\x01'):
                    name = name.decode('ascii').split(';')[0]
                    if name in ('', '.', '..') or '/' in name or '\\' in name:
                        raise ValueError('Unsafe ISO filename')
                    walk(child, relative / name)
                cursor += length
        else:
            if relative.as_posix() == 'CDDA1' and lba == disc.sectors + 149 and size == 8926 * PAYLOAD:
                files.append(dict(path='CDDA1', size=size, lba=lba, sha256=None,
                                  note='CD-DA pseudo-file; INDEX 01 of track 2, compare raw audio track hash'))
                return
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            data = disc.read(lba, size)
            if target.exists():
                if target.is_symlink() or target.read_bytes() != data:
                    raise ValueError(f'Existing output differs: {target}')
            else:
                target.write_bytes(data)
            files.append(dict(path=relative.as_posix(), size=size, lba=lba,
                              sha256=hashlib.sha256(data).hexdigest()))

    walk(pvd[156:156 + pvd[156]], Path())
    header = disc.read(0, 256)
    if header[:16] != b'SEGA SEGASATURN ':
        raise ValueError('Not a Saturn boot header')
    fields = dict(hardware=(0,16), maker=(16,32), product=(32,42), version=(42,48),
                  date=(48,56), disc=(56,64), region=(64,80), peripherals=(80,96), title=(96,208))
    boot = {key: header[a:b].decode('ascii').strip() for key, (a,b) in fields.items()}
    boot.update({key: int.from_bytes(header[a:a+4], 'big') for key,a in
                 [('ip_size',224), ('stack',232), ('slave_stack',236),
                  ('first_read_address',240), ('first_read_size',244)]})
    return dict(volume=pvd[40:72].decode('ascii').strip(), volume_blocks=total, data_sectors=disc.sectors, header=boot,
                files=sorted(files, key=lambda item: item['path']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--versions', type=Path, default=Path('versions'))
    parser.add_argument('--output', type=Path, default=Path('work/disc'))
    parser.add_argument('--report', type=Path, default=Path('work/disc-survey.json'))
    args = parser.parse_args()
    source = args.versions.resolve()
    for output in (args.output.resolve(), args.report.resolve()):
        if output == source or source in output.parents:
            parser.error('Outputs must not be inside versions')
    result = {}
    pressings = [(p, f'Astal (USA) ({p})') for p in ('1S', '2S', '3S')]
    pressings += [('JP-3A', 'Kisuishou Densetsu Astal (Japan) (3A)'),
                  ('JP-1M4M', 'Kisuishou Densetsu Astal (Japan) (1M, 4M)')]
    for pressing, name in pressings:
        folder = args.versions / name
        if not folder.is_dir():
            continue
        tracks = sorted(folder.glob('*.bin'))
        cue = folder / (name + '.cue')
        expected = ('CATALOG 0000000000000\n'
                    f'FILE "{name} (Track 1).bin" BINARY\n'
                    '  TRACK 01 MODE1/2352\n    INDEX 01 00:00:00\n'
                    f'FILE "{name} (Track 2).bin" BINARY\n'
                    '  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:01:74\n')
        if cue.read_text() != expected or len(tracks) != 2:
            raise ValueError(f'Unexpected layout: {cue}')
        print(f'Surveying {pressing}', flush=True)
        disc = Disc(tracks[0])
        try:
            survey = extract(disc, args.output / pressing)
        finally:
            disc.close()
        survey['cue'] = cue.read_text()
        survey['tracks'] = [dict(path=str(p), size=p.stat().st_size, sha256=sha256_file(p)) for p in tracks]
        result[pressing] = survey
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(f'Report: {args.report}')


if __name__ == '__main__':
    main()
