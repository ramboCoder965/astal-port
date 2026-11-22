#!/usr/bin/env python3
"""Run two isolated, silent interpreter boots and compare their frame evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--frames', type=int, default=900)
    parser.add_argument('--out', type=Path, default=Path('work/astal'))
    args = parser.parse_args()
    if args.frames < 60 or args.frames % 60:
        parser.error('--frames must be a positive multiple of 60')
    args.out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='boot-check-', dir=args.out)).resolve()
    runs = []
    for number in (1, 2):
        run = folder / str(number)
        run.mkdir()
        with (run / 'run.log').open('w') as log:
            environment = {k: v for k, v in os.environ.items() if not k.startswith('SATRECOMP_')}
            environment.update(SATRECOMP_NO_BLOCKS='1', SATRECOMP_NO_CALLS='1')
            subprocess.run([
                str(args.exe.resolve()), '--disc', str(args.disc.resolve()),
                '--headless', '--mute', '--video', 'software', '--frames', str(args.frames),
                '--backup', str(run / 'backup.bin'), '--settings', str(run / 'settings.ini'),
                '--shot-every', f'60:{run}/frame-', '--hash-log', str(run / 'hashes.txt'),
                '--stats',
            ], env=environment, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
        hashes = (run / 'hashes.txt').read_bytes()
        if len(hashes.splitlines()) != args.frames:
            raise RuntimeError(f'{run}: incomplete per-frame hashes')
        log = (run / 'run.log').read_text()
        if not re.search(r'blocks in build 0 \(and 0 functions', log):
            raise RuntimeError(f'{run}: expected interpreter-only execution')
        if 'stopped by an exception' in log or 'not implemented' in log:
            raise RuntimeError(f'{run}: runtime reported an exception or missing BIOS service')
        pictures = {}
        nonblack = []
        for picture in sorted(run.glob('frame-*.png')):
            with Image.open(picture) as image:
                if image.size != (320, 224):
                    raise RuntimeError(f'{picture}: unexpected native boot resolution {image.size}')
                if image.convert('RGB').getbbox():
                    nonblack.append(picture.name)
            pictures[picture.name] = hashlib.sha256(picture.read_bytes()).hexdigest()
        if len(pictures) != args.frames // 60 or not nonblack:
            raise RuntimeError(f'{run}: missing or entirely black screenshots')
        runs.append((hashes, pictures, nonblack))
    if runs[0] != runs[1]:
        raise RuntimeError(f'Boot runs differ: {folder}')
    report = {'frames': args.frames, 'runs': 2, 'matching_state_hashes': True,
              'matching_pngs': len(runs[0][1]), 'nonblack_pngs': runs[0][2],
              'hash_log_sha256': hashlib.sha256(runs[0][0]).hexdigest(),
              'visual_logo_confirmation': 'requires owner check'}
    (folder / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'PASS: {folder}/report.json')


if __name__ == '__main__':
    main()
