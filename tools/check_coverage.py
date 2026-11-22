#!/usr/bin/env python3
"""Check translated movies against the interpreter, three Linux runs, and optional Wine."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image


def parse_test_writes(entries, frames):
    result = []
    for entry in entries:
        match = re.fullmatch(r'(\d+):([0-9a-fA-F]{8}):([0-9a-fA-F]{1,4})', entry)
        if not match:
            raise ValueError('test writes require FRAME:RAM_WORD:VALUE (decimal frame, hex address/value)')
        when, address, value = int(match[1]), int(match[2], 16), int(match[3], 16)
        if not (0 <= when < min(frames, 2**64) and 0x06000000 <= address <= 0x060ffffe and address % 2 == 0):
            raise ValueError('test write must target an even high-RAM word within the checked frames')
        result.append(f'{when}:{address:08X}:{value:04X}')
    # Runtime applies simultaneous writes in their supplied order.
    return sorted(result, key=lambda entry: int(entry.split(':')[0]))


def check_test_writes(log, expected):
    actual = [f'{when}:{address}:{value}' for when, address, value in
              re.findall(r'^test write (\d+) ([0-9A-F]{8}) ([0-9A-F]{4})$', log, re.MULTILINE)]
    if actual != expected:
        raise RuntimeError('Test writes were missing, unexpected or applied out of order')


def read_hashes(path, frames):
    lines = path.read_text().splitlines()
    if len(lines) != frames:
        raise RuntimeError(f'{path}: expected {frames} frames, got {len(lines)}')
    for number, line in enumerate(lines, 1):
        if not re.fullmatch(rf'{number} [0-9a-fA-F]{{16}}', line):
            raise RuntimeError(f'{path}: invalid hash at frame {number}')
    return lines


def read_stats(log, translated):
    match = re.search(r'block runs: recompiled (\d+) \([^)]*\), interpreted (\d+) \([^)]*\), '
                      r'single-stepped (\d+), lifted routines run (\d+) times', log)
    if not match:
        raise RuntimeError('Missing block statistics')
    stats = dict(zip(('recompiled', 'interpreted', 'single_stepped', 'lifted'), map(int, match.groups())))
    if stats['single_stepped'] or stats['lifted']:
        raise RuntimeError(f'Unexpected single-step or lifted execution: {stats}')
    if translated and (not stats['recompiled'] or stats['interpreted']):
        raise RuntimeError(f'Translated run has interpreter fallbacks: {stats}')
    if not translated and (stats['recompiled'] or not stats['interpreted']):
        raise RuntimeError(f'Interpreter control did not run as expected: {stats}')
    if translated and '(audit: none went unnoticed)' not in log:
        raise RuntimeError('Translated run did not pass the code-write audit')
    for message in ('stopped by an exception', 'BIOS service at', 'doesn\'t match this runtime',
                    'AUDIT: changes went unnoticed'):
        if message in log:
            raise RuntimeError(f'Runtime failure: {message}')
    return stats


def windows_path(path):
    return 'Z:' + str(path.resolve())


def compare(reference, candidate):
    if reference['hashes'] != candidate['hashes']:
        frame = next(i for i, (a, b) in enumerate(zip(reference['hashes'], candidate['hashes']), 1) if a != b)
        raise RuntimeError(f"{candidate['name']}: state differs from interpreter at frame {frame}")
    if reference['pictures'] != candidate['pictures']:
        raise RuntimeError(f"{candidate['name']}: sampled pixels differ from interpreter")


WARNING_PREFIXES = (
    'CD drive:',
    'video: composition',
    'video: layers',
    'video: unsupported',
    'video: RBG0:',
    'video: NBG',
    'video: sprites (framebuffer rotation)',
    'sound CPU:',
    'satrecomp: the CD drive did not get ready',
)


def collect_warnings(log):
    return [line for line in log.splitlines()
            if line.startswith(WARNING_PREFIXES) or 'CPU: illegal instruction' in line]


def infer_shot_every(pictures):
    for name in sorted(pictures):
        match = re.fullmatch(r'frame-(\d+)\.png', name)
        if match:
            return int(match[1])
    return None


def run(args, folder, name, mode, windows=False):
    destination = folder / name
    destination.mkdir()
    environment = {k: v for k, v in os.environ.items() if not k.startswith('SATRECOMP_')}
    for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
        environment.pop(key, None)
    environment.update(SDL_AUDIO_DRIVER='dummy', SDL_VIDEO_DRIVER='dummy')
    # Check code writes are noticed; generated code must never execute a stale overlay.
    environment['SATRECOMP_VERIFY_CODE'] = '1'
    if args.test_write:
        environment['SATRECOMP_TEST_WRITES'] = ','.join(args.test_write)
    if mode == 'interpreter':
        environment.update(SATRECOMP_NO_BLOCKS='1', SATRECOMP_NO_CALLS='1')
    elif mode == 'blocks':
        environment.update(SATRECOMP_NO_FUNCTIONS='1', SATRECOMP_NO_CALLS='1')
    if windows:
        wine_dir = args.wine.resolve().parent
        if 'WINEDLLPATH' not in environment and ((wine_dir / 'x86_64-unix').exists() or
                                                  (wine_dir / 'x86_64-windows').exists()):
            environment['WINEDLLPATH'] = str(wine_dir)
        environment.update(WINEPREFIX=str(args.wine_prefix.resolve()), WINEDEBUG='-all',
                           WINEDLLOVERRIDES='winemenubuilder.exe=d;winedbg.exe=d')
        command = [str(args.wine.resolve()), str(args.windows_exe.resolve())]
        path = windows_path
    else:
        command = [str(args.exe.resolve())]
        path = lambda p: str(p.resolve())
    command += ['--disc', path(args.disc), '--headless', '--mute', '--video', 'software',
                '--frames', str(args.frames), '--movie', path(args.movie),
                '--settings', path(destination / 'settings.ini'),
                '--backup', path(destination / 'backup.bin'), '--stats',
                '--dump-ram', path(destination) + '/',
                '--hash-log', path(destination / 'hashes.txt'),
                '--shot-every', f'{args.shot_every}:{path(destination / "frame-")}']
    with (destination / 'run.log').open('w') as log:
        subprocess.run(command, env=environment, stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=args.timeout)
    log = (destination / 'run.log').read_text()
    stats = read_stats(log, mode != 'interpreter')
    check_test_writes(log, args.test_write)
    hashes = read_hashes(destination / 'hashes.txt', args.frames)
    ram = (destination / 'high.bin').read_bytes()
    if len(ram) != 0x100000:
        raise RuntimeError(f'{destination}: incomplete high work RAM dump')
    mode = int.from_bytes(ram[0xdbb82:0xdbb84], 'big')
    if args.expect_mode is not None and mode != args.expect_mode:
        raise RuntimeError(f'{destination}: expected mode {args.expect_mode:02x}, got {mode:02x}')
    pictures = {}
    for picture in sorted(destination.glob('frame-*.png')):
        with Image.open(picture) as image:
            pixels = image.convert('RGBA')
            pictures[picture.name] = [*pixels.size, hashlib.sha256(pixels.tobytes()).hexdigest()]
    if len(pictures) != args.frames // args.shot_every:
        raise RuntimeError(f'{destination}: missing sampled pictures')
    warnings = collect_warnings(log)
    return {'name': name, 'stats': stats, 'hashes': hashes, 'pictures': pictures, 'end_mode': mode,
            'runtime_warnings': warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--movie', type=Path, default=Path('games/astal/movies/boot.txt'))
    parser.add_argument('--frames', type=int, default=900)
    parser.add_argument('--exe', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--out', type=Path, default=Path('work/astal'))
    parser.add_argument('--shot-every', type=int, default=None)
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--expect-mode', type=int, choices=range(10),
                        help='require the verified 3S mode word at exit (decimal 0 through 9)')
    parser.add_argument('--test-write', action='append', default=[], metavar='FRAME:ADDRESS:VALUE',
                        help='headless coverage only: set a high-RAM word before a frame; repeatable')
    parser.add_argument('--wine', type=Path)
    parser.add_argument('--windows-exe', type=Path, default=Path('build/astal-windows/astal.exe'))
    parser.add_argument('--wine-prefix', type=Path)
    parser.add_argument('--wine-reference', type=Path,
                        help='check only Wine against a completed native report, without repeating native runs')
    args = parser.parse_args()
    if args.frames <= 0 or (args.shot_every is not None and (args.shot_every <= 0 or args.frames < args.shot_every)) or args.timeout <= 0:
        parser.error('positive frame, screenshot interval and timeout values are required')
    if args.wine and not args.wine_prefix:
        parser.error('--wine-prefix is required with --wine to isolate the test')
    if args.wine_reference and not args.wine:
        parser.error('--wine-reference requires --wine')
    try:
        args.test_write = parse_test_writes(args.test_write, args.frames)
    except ValueError as error:
        parser.error(str(error))
    reference = None
    tasks = [('interpreter', 'interpreter', False), ('blocks', 'blocks', False),
             ('native-1', 'native', False), ('native-2', 'native', False), ('native-3', 'native', False)]
    if args.wine:
        tasks.append(('wine', 'native', True))
    if args.wine_reference:
        saved = json.loads(args.wine_reference.read_text())
        if (not saved.get('passed') or saved['frames'] != args.frames or
                saved['movie_sha256'] != hashlib.sha256(args.movie.read_bytes()).hexdigest() or
                saved.get('test_writes', []) != args.test_write):
            raise RuntimeError('Native reference report does not match the movie, frame count and test writes')
        reference = {'hashes': read_hashes(args.wine_reference.parent / 'interpreter/hashes.txt', args.frames),
                     'pictures': saved['results'][0]['pictures']}
        if args.shot_every is None:
            args.shot_every = infer_shot_every(reference['pictures']) or 300
        if args.expect_mode is None:
            args.expect_mode = saved.get('expected_end_mode')
        tasks = [('wine', 'native', True)]
    if args.shot_every is None:
        args.shot_every = 300
    if args.shot_every <= 0 or args.frames < args.shot_every:
        parser.error('positive frame, screenshot interval and timeout values are required')
    args.out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f'coverage-{args.movie.stem}-', dir=args.out)).resolve()
    print(f'Evidence: {folder}', flush=True)
    results = []
    for name, mode, windows in tasks:
        result = run(args, folder, name, mode, windows)
        if reference:
            compare(reference, result)
        elif results:
            compare(results[0], result)
        results.append(result)
        print(f'{name}: checked {args.frames} frame hashes; {result["stats"]}', flush=True)
    for result in results:
        result['hash_log_sha256'] = hashlib.sha256(('\n'.join(result.pop('hashes')) + '\n').encode()).hexdigest()
    report = {'frames': args.frames, 'movie': str(args.movie), 'test_writes': args.test_write,
              'expected_end_mode': args.expect_mode,
              'movie_sha256': hashlib.sha256(args.movie.read_bytes()).hexdigest(),
              'results': results, 'passed': True,
              'scope': 'Translation and repeatability only; scene/reference accuracy is not certified.'}
    if args.wine_reference:
        report['native_reference_report'] = str(args.wine_reference.resolve())
    (folder / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'PASS: {folder}/report.json', flush=True)


if __name__ == '__main__':
    main()
