#!/usr/bin/env python3
"""Record alternate-title scene choices from a verified 3S selector RAM capture.

All generated movies, RAM and block databases stay under ignored work/. This is
coverage exploration: selected overlays are checked, not gameplay correctness.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selector-ram', type=Path, required=True)
    parser.add_argument('--extracted', type=Path, default=Path('work/disc/3S'))
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--exe', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--frames', type=int, default=3600)
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--scene', action='append', help='two-digit selector label; repeatable; default all')
    parser.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    if args.frames < 1800 or not 1 <= args.jobs <= 4:
        parser.error('at least 1800 frames and 1 through 4 jobs are required')
    ram = args.selector_ram.read_bytes()
    if len(ram) != 0x100000 or int.from_bytes(ram[0xdbb82:0xdbb84], 'big') != 4:
        parser.error('expected a complete high-RAM dump from the alternate-title selector')
    count = int.from_bytes(ram[0x8a58:0x8a5c], 'big')
    labels = [ram[0x8a1c + 2*i:0x8a1e + 2*i].decode('ascii') for i in range(count)] if 0 < count <= 30 else []
    if not labels or len(set(labels)) != count or any(not re.fullmatch(r'[0-9]{2}', label) for label in labels):
        parser.error('selector scene table failed validation')
    selected = list(dict.fromkeys(args.scene or labels))
    if any(label not in labels for label in selected):
        parser.error('requested scene is absent from this selector')
    programs = {label: (args.extracted / f'R{label}.BIN').read_bytes() for label in labels}
    for label, data in programs.items():
        if len(data) < 0x140:
            parser.error(f'R{label}.BIN is too short for overlay identification')
    fingerprints = {}
    for label, data in programs.items():
        offsets = [offset for offset in range(0, len(data)-63, 64)
                   if len(set(data[offset:offset+64])) > 8 and all(
                       other == label or candidate[offset:offset+64] != data[offset:offset+64]
                       for other, candidate in programs.items())][:3]
        if len(offsets) != 3:
            parser.error(f'R{label}.BIN lacks three distinct identifying spans')
        fingerprints[label] = offsets
    folder = Path(tempfile.mkdtemp(prefix='scenes-', dir='work/astal')).resolve()
    print(f'Evidence: {folder}', flush=True)

    def identify(snapshot):
        return [label for label, data in programs.items() if all(
            snapshot[0x2000+offset:0x2040+offset] == data[offset:offset+64]
            for offset in fingerprints[label])]

    def record(label):
        destination = folder / ('r' + label)
        destination.mkdir()
        index = labels.index(label)
        movie = destination / 'movie.txt'
        lines = ['# Coverage-only selector input; requires mode-04 test write at frame 637.',
                 '0 0000 0000', '600 0800 0000', '604 0000 0000',
                 '900 0800 0000', '904 0000 0000', '1000 2000 0000',
                 '1004 0000 0000', '1200 0800 0000', '1204 0000 0000']
        for press in range(index):
            frame = 1300 + press * 8
            lines += [f'{frame} 2000 0000', f'{frame+4} 0000 0000']
        confirm = 1320 + index * 8
        lines += [f'{confirm} 0800 0000', f'{confirm+4} 0000 0000']
        movie.write_text('\n'.join(lines) + '\n')
        environment = {key: value for key, value in os.environ.items() if not key.startswith('SATRECOMP_')}
        for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
            environment.pop(key, None)
        environment.update(SDL_AUDIO_DRIVER='dummy', SDL_VIDEO_DRIVER='dummy',
                           SATRECOMP_TEST_WRITES='637:060DBB82:0004',
                           SATRECOMP_RAM_TRACE=f'{destination / "trace.bin"}:1600:300')
        command = [str(args.exe.resolve()), '--disc', str(args.disc.resolve()), '--headless', '--mute',
                   '--video', 'software', '--frames', str(args.frames), '--movie', str(movie),
                   '--settings', str(destination / 'settings.ini'), '--backup', str(destination / 'backup.bin'),
                   '--record-blocks', str(destination / 'blocks.txt'), '--stats',
                   '--dump-ram', str(destination) + '/', '--hash-log', str(destination / 'hashes.txt'),
                   '--shot-every', f'600:{destination / "frame-"}']
        try:
            with (destination / 'run.log').open('w') as log:
                subprocess.run(command, env=environment, stdout=log, stderr=subprocess.STDOUT,
                               timeout=args.timeout, check=True)
            log = (destination / 'run.log').read_text()
            if 'test write 637 060DBB82 0004' not in log or 'stopped by an exception' in log:
                raise RuntimeError('probe write missing or guest exception')
            snapshots = (destination / 'trace.bin').read_bytes()
            if len(snapshots) % 0x100000:
                raise RuntimeError('incomplete RAM trace')
            observations = [{'frame': 1600 + 300*i, 'programs': identify(snapshots[offset:offset+0x100000])}
                            for i, offset in enumerate(range(0, len(snapshots), 0x100000))]
            final = (destination / 'high.bin').read_bytes()
            observations.append({'frame': args.frames, 'programs': identify(final)})
            seen = any(observation['programs'] == [label] for observation in observations)
            result = {'scene': label, 'selection_index': index, 'observations': observations,
                      'selected_overlay_observed': seen,
                      'end_state': [int.from_bytes(final[offset:offset+2], 'big') for offset in (0xdbb82,0xdbb84,0xdbb86)],
                      'movie': str(movie), 'movie_sha256': hashlib.sha256(movie.read_bytes()).hexdigest()}
            print(f'R{label}: selected overlay {"observed" if seen else "NOT observed"}; state {result["end_state"]}', flush=True)
            return result
        except (OSError, subprocess.SubprocessError, RuntimeError) as error:
            print(f'R{label}: FAILED {error}', flush=True)
            return {'scene': label, 'error': str(error), 'selected_overlay_observed': False}

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(record, selected))
    report = {'frames': args.frames, 'selector_ram_sha256': hashlib.sha256(ram).hexdigest(),
              'test_writes': ['637:060DBB82:0004'], 'fingerprint_offsets': fingerprints, 'results': results,
              'scope': 'Exploration only; translated repeatability and reference accuracy require separate checks.'}
    (folder / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Report: {folder / "report.json"}', flush=True)
    if not all(result['selected_overlay_observed'] for result in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
