#!/usr/bin/env python3
"""Compare Windows Direct3D 11 (--video d3d11 under Wine) vs SDL_GPU (--video gpu) pixel-for-pixel and hash-for-hash."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from check_coverage import read_hashes, read_stats, windows_path
from pngdiff import compare_images


D3D11_CASES = (
    ('boot', 'games/astal/movies/boot.txt', 900, (), 300, '320x224', 1, False),
    ('mode01-logo', 'games/astal/movies/mode01-logo.txt', 1200, ('637:060DBB82:0001',), 300, '320x224', 1, False),
    ('mode03-bpt', 'games/astal/movies/mode03-bpt.txt', 1800, ('637:060DBB82:0003',), 600, '320x224', 1, False),
    ('r11-native', 'games/astal/movies/gameplay-extended.txt', 3000, (), 600, '320x224', 1, False),
    ('r11-widescreen', 'games/astal/movies/gameplay-extended.txt', 2400, (), 600, '398x224', 1, True),
    ('r11-highres-4x', 'games/astal/movies/menu-start.txt', 1800, (), 600, '1280x896', 4, False),
    ('r12', 'games/astal/movies/scenes-play/r12.txt', 2400, ('637:060DBB82:0004',), 600, '320x224', 1, False),
    ('r22', 'games/astal/movies/scenes-play/r22.txt', 2400, ('637:060DBB82:0004',), 600, '320x224', 1, False),
    ('r31', 'games/astal/movies/scenes-play/r31.txt', 2400, ('637:060DBB82:0004',), 600, '320x224', 1, False),
    ('r64', 'games/astal/movies/scenes-play/r64.txt', 2400, ('637:060DBB82:0004',), 600, '320x224', 1, False),
)


def run_backend(binary, disc, movie, frames, test_writes, shot_every, output_size, internal_scale,
                widescreen, video_mode, out_dir, wine=None, wine_prefix=None, timeout=600):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hashes_path = out_dir / 'hashes.txt'
    backup_path = out_dir / 'backup.bin'
    settings_path = out_dir / 'settings.ini'
    shot_prefix = out_dir / 'frame-'

    env = {k: v for k, v in os.environ.items() if not k.startswith('SATRECOMP_')}
    for k in ('DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(k, None)
    env['SDL_AUDIO_DRIVER'] = 'dummy'
    env['SDL_VIDEO_DRIVER'] = 'dummy' if wine else 'offscreen'
    env['SATRECOMP_VERIFY_CODE'] = '1'
    if test_writes:
        env['SATRECOMP_TEST_WRITES'] = ','.join(test_writes)

    if wine:
        wine_dir = Path(wine).resolve().parent
        if (wine_dir / 'x86_64-unix').exists() or (wine_dir / 'x86_64-windows').exists():
            env['WINEDLLPATH'] = str(wine_dir)
        if (wine_dir / 'x86_64-windows').exists():
            env['WINEPATH'] = windows_path(wine_dir / 'x86_64-windows')
        env.update(
            WINEDEBUG='-all',
            WINEPREFIX=str(Path(wine_prefix).resolve()),
            WINEDLLOVERRIDES='winemenubuilder.exe=d;winedbg.exe=d',
        )
        p = windows_path
        cmd = [str(Path(wine).resolve()), str(Path(binary).resolve())]
    else:
        p = lambda path: str(Path(path).resolve())
        cmd = [str(Path(binary).resolve())]

    cmd += [
        '--disc', p(disc),
        '--settings', p(settings_path),
        '--backup', p(backup_path),
        '--movie', p(movie),
        '--video', video_mode,
        '--output', output_size,
        '--internal-scale', str(internal_scale),
        '--frames', str(frames),
        '--hash-log', p(hashes_path),
        '--shot-every', f'{shot_every}:{p(shot_prefix)}',
        '--headless', '--mute', '--stats',
    ]
    if widescreen:
        cmd.append('--widescreen')

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
    log = proc.stdout + proc.stderr
    (out_dir / 'run.log').write_text(log, encoding='utf-8')
    if proc.returncode != 0:
        raise RuntimeError(f'{video_mode} failed (rc={proc.returncode}): {log[-400:]}')
    stats = read_stats(log, translated=True)
    hashes = [line.strip() for line in read_hashes(hashes_path, frames)]
    shots = sorted(out_dir.glob('frame-*.png'))
    return {'stats': stats, 'hashes': hashes, 'shots': shots}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--linux-binary', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--windows-binary', type=Path, default=Path('build/astal-windows/astal.exe'))
    parser.add_argument('--wine', type=Path, default=Path('work/deps/wine/usr/lib/x86_64-linux-gnu/wine/wine'))
    parser.add_argument('--wine-prefix', type=Path, default=Path('work/wine-prefix'))
    parser.add_argument('--case', action='append', help='subset of cases to run (repeatable)')
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    cases = list(D3D11_CASES)
    if args.case:
        wanted = set(args.case)
        cases = [c for c in cases if c[0] in wanted]
        if not cases:
            parser.error(f'No matching cases for {args.case}')

    results = []
    with tempfile.TemporaryDirectory(prefix='d3d11-parity-', dir=root / 'work/astal') as tmp:
        work = Path(tmp)
        for name, movie_rel, frames, test_writes, shot_every, out_size, scale, wide in cases:
            movie = root / movie_rel
            sdl_res = run_backend(
                args.linux_binary, args.disc, movie, frames, test_writes, shot_every,
                out_size, scale, wide, 'gpu', work / name / 'sdl-gpu',
            )
            d3d_res = run_backend(
                args.windows_binary, args.disc, movie, frames, test_writes, shot_every,
                out_size, scale, wide, 'd3d11', work / name / 'd3d11',
                wine=args.wine, wine_prefix=args.wine_prefix,
            )
            hashes_exact = (sdl_res['hashes'] == d3d_res['hashes'])
            shot_diffs = []
            assert len(sdl_res['shots']) == len(d3d_res['shots']) and sdl_res['shots'], f'missing shots for {name}'
            for s_path, d_path in zip(sdl_res['shots'], d3d_res['shots']):
                diff = compare_images(s_path, d_path)
                shot_diffs.append({'frame': s_path.name, 'exact': diff['exact_match'],
                                   'diff_pixels': diff.get('diff_pixels', 0),
                                   'max_delta': diff.get('max_channel_delta', 0)})
            all_exact = hashes_exact and all(item['exact'] for item in shot_diffs)
            status = 'PASS' if all_exact else 'FAIL'
            print(f'{status} {name} ({out_size}, scale={scale}, {frames}f): hashes_exact={hashes_exact}, '
                  f'shots_exact={sum(1 for s in shot_diffs if s["exact"])}/{len(shot_diffs)}', flush=True)
            results.append({'case': name, 'passed': all_exact, 'hashes_exact': hashes_exact, 'shots': shot_diffs})
            if not all_exact:
                for s in shot_diffs:
                    if not s['exact']:
                        print(f'  DIFF {s["frame"]}: diff_pixels={s["diff_pixels"]}, max_delta={s["max_delta"]}', flush=True)

    passed = all(r['passed'] for r in results)
    print(f'SUMMARY: {sum(1 for r in results if r["passed"])}/{len(results)} D3D11 vs SDL_GPU cases pixel-identical', flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
