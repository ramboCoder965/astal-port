#!/usr/bin/env python3
"""Scan a release directory or archive to ensure no game, BIOS, or generated game-code data is present."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile
import zipfile

from verify_disc import SUPPORTED_USA_PRESSINGS


FORBIDDEN_EXTENSIONS = {'.cue', '.chd', '.iso', '.mdf', '.mds', '.bmp'}
FORBIDDEN_FILENAMES = {'blocks.txt'}
GENERATED_BLOCKS_RE = re.compile(r'^blocks_(\d+|index)\.cpp$')
SATURN_BIOS_SIZE = 512 * 1024
SATURN_HEADER_MAGIC = b'SEGA SEGASATURN'


def collect_disc_hashes(disc_dir):
    hashes = {}
    for pressing, (t1_hash, t2_hash) in SUPPORTED_USA_PRESSINGS.items():
        hashes[t1_hash] = f'Astal (USA) ({pressing}) Track 1'
        hashes[t2_hash] = f'Astal (USA) ({pressing}) Track 2'
    if disc_dir is not None:
        root = Path(disc_dir)
        for path in sorted(root.rglob('*')):
            if path.is_file():
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                hashes[digest] = path.name
    return hashes


def check_blob(rel_path, data, forbidden_hashes):
    reasons = []
    name = Path(rel_path).name
    suffix = Path(rel_path).suffix.lower()
    if suffix in FORBIDDEN_EXTENSIONS:
        reasons.append(f'forbidden extension {suffix}')
    if name in FORBIDDEN_FILENAMES or GENERATED_BLOCKS_RE.match(name):
        reasons.append(f'forbidden generated/database filename {name}')
    if len(data) == SATURN_BIOS_SIZE and (b'SEGA' in data[:64] or b'SATURN' in data[:64]):
        reasons.append('looks like a 512 KiB Saturn BIOS image')
    if data[:len(SATURN_HEADER_MAGIC)] == SATURN_HEADER_MAGIC:
        reasons.append('contains Sega Saturn disc header')
    digest = hashlib.sha256(data).hexdigest()
    if digest in forbidden_hashes:
        reasons.append(f'matches forbidden disc hash ({forbidden_hashes[digest]})')
    return reasons


def scan_target(target_path, disc_dir=None):
    target = Path(target_path)
    forbidden = collect_disc_hashes(disc_dir)
    findings = []
    scanned = 0

    if target.is_dir():
        for path in sorted(target.rglob('*')):
            if not path.is_file():
                continue
            scanned += 1
            rel = str(path.relative_to(target))
            for reason in check_blob(rel, path.read_bytes(), forbidden):
                findings.append({'path': rel, 'reason': reason})
    elif target.suffix.lower() == '.zip':
        with zipfile.ZipFile(target) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                scanned += 1
                for reason in check_blob(info.filename, zf.read(info.filename), forbidden):
                    findings.append({'path': info.filename, 'reason': reason})
    elif '.tar' in target.name.lower() or target.suffix.lower() in {'.tgz', '.tbz2', '.txz'}:
        with tarfile.open(target) as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                scanned += 1
                extracted = tf.extractfile(member)
                data = extracted.read() if extracted else b''
                for reason in check_blob(member.name, data, forbidden):
                    findings.append({'path': member.name, 'reason': reason})
    else:
        raise ValueError(f'Unsupported package target: {target}')

    return {'clean': len(findings) == 0, 'scanned_files': scanned, 'findings': findings}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='release directory, .zip, or .tar.* archive')
    parser.add_argument('--disc-dir', type=Path, help='optional extracted disc directory to hash-scan against')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    report = scan_target(args.target, disc_dir=args.disc_dir)
    if args.json:
        print(json.dumps(report, indent=2))
    elif report['clean']:
        print(f"CLEAN: scanned {report['scanned_files']} files, 0 forbidden items")
    else:
        for item in report['findings']:
            print(f"FORBIDDEN {item['path']}: {item['reason']}")
    return 0 if report['clean'] else 1


if __name__ == '__main__':
    sys.exit(main())
