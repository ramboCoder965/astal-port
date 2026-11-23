#!/usr/bin/env python3
"""Run CI and release verification: unit tests, runtime tests, Linux/Wine movie suite, and clean-archive smoke test."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from check_coverage import collect_warnings, read_hashes, read_stats, windows_path


CORE_MOVIES = (
    ('games/astal/movies/boot.txt', 900, ()),
    ('games/astal/movies/menu-start.txt', 1800, ()),
    ('games/astal/movies/gameplay-extended.txt', 3600, ()),
    ('games/astal/movies/mode01-logo.txt', 1200, ('637:060DBB82:0001',)),
    ('games/astal/movies/mode03-bpt.txt', 1800, ('637:060DBB82:0003',)),
    ('games/astal/movies/mode05-cpt.txt', 2400, ('637:060DBB82:0005', '637:060DBB84:000D', '637:060DBB86:0000')),
)

FULL_EXTRA_MOVIES = (
    ('games/astal/movies/gameplay-probe.txt', 3600, ()),
    ('games/astal/movies/gameplay-2p-bird.txt', 3600, ()),
    ('games/astal/movies/mode07-autodemo.txt', 3600, ('637:060DBB82:0007',)),
    ('games/astal/movies/options-probe.txt', 3600, ()),
    ('games/astal/movies/stage-select.txt', 2400, ('637:060DBB82:0004',)),
    ('games/astal/movies/attract-cycle.txt', 6600, ()),
)


def discover_movies(root, suite='core'):
    """Return ordered list of (movie_path, frames, test_writes) for the selected suite."""
    root = Path(root)
    entries = list(CORE_MOVIES)
    if suite == 'full':
        entries.extend(FULL_EXTRA_MOVIES)
        scenes_play = sorted((root / 'games/astal/movies/scenes-play').glob('r*.txt'))
        for path in scenes_play:
            entries.append((path.relative_to(root).as_posix(), 3600, ('637:060DBB82:0004',)))
    return [(root / rel, frames, test_writes) for rel, frames, test_writes in entries]


def run_movie_once(binary, disc, movie, frames, out_dir, test_writes=(), wine=None, wine_prefix=None, timeout=600):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hashes_path = out_dir / 'hashes.txt'
    backup_path = out_dir / 'backup.bin'
    settings_path = out_dir / 'settings.ini'

    env = {
        'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
        'HOME': str(out_dir / 'home'),
        'XDG_DATA_HOME': str(out_dir / 'xdg-data'),
        'SDL_AUDIO_DRIVER': 'dummy',
        'SDL_VIDEO_DRIVER': 'dummy',
        'SATRECOMP_VERIFY_CODE': '1',
    }
    if test_writes:
        env['SATRECOMP_TEST_WRITES'] = ','.join(test_writes)
    (out_dir / 'home').mkdir(exist_ok=True)
    (out_dir / 'xdg-data').mkdir(exist_ok=True)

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
        cmd = [
            str(Path(wine).resolve()),
            str(Path(binary).resolve()),
            '--disc', windows_path(Path(disc)),
            '--settings', windows_path(settings_path),
            '--backup', windows_path(backup_path),
            '--movie', windows_path(Path(movie)),
            '--hash-log', windows_path(hashes_path),
            '--frames', str(frames),
            '--headless', '--mute', '--video', 'software', '--stats',
        ]
    else:
        cmd = [
            str(Path(binary).resolve()),
            '--disc', str(Path(disc).resolve()),
            '--settings', str(settings_path.resolve()),
            '--backup', str(backup_path.resolve()),
            '--movie', str(Path(movie).resolve()),
            '--hash-log', str(hashes_path.resolve()),
            '--frames', str(frames),
            '--headless', '--mute', '--video', 'software', '--stats',
        ]

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
    log = proc.stdout + proc.stderr
    (out_dir / 'run.log').write_text(log, encoding='utf-8')
    if proc.returncode != 0:
        raise RuntimeError(f'{Path(movie).name} failed (rc={proc.returncode}): {log[-400:]}')
    stats = read_stats(log, translated=True)
    warnings = collect_warnings(log)
    if warnings:
        raise RuntimeError(f'{Path(movie).name} emitted warnings: {warnings[:3]}')
    hashes = read_hashes(hashes_path, frames)
    return {'stats': stats, 'hashes': hashes, 'final_hash': hashes[-1]}


def verify_clean_release_archives(linux_tar, windows_zip, disc, movie, frames=1800,
                                  wine=None, wine_prefix=None):
    """Extract release archives into isolated temp directories and verify both reach gameplay identically."""
    with tempfile.TemporaryDirectory(prefix='clean-linux-') as ltmp, \
         tempfile.TemporaryDirectory(prefix='clean-win-') as wtmp:
        with tarfile.open(linux_tar, 'r:gz') as tf:
            tf.extractall(ltmp, filter='data')
        linux_dir = next(Path(ltmp).iterdir())
        linux_launcher = linux_dir / 'astal'
        linux_bin = linux_dir / 'bin' / 'astal'
        bundled_sdl = (linux_dir / 'lib' / 'libSDL3.so.0').resolve()

        # Verify bundled libSDL3.so.0 is resolved when LD_LIBRARY_PATH is set like the launcher does.
        ldd_env = {
            'PATH': '/usr/bin:/bin',
            'LD_LIBRARY_PATH': str(linux_dir / 'lib'),
        }
        ldd_out = subprocess.check_output(['ldd', str(linux_bin)], env=ldd_env, text=True)
        if str(bundled_sdl) not in ldd_out:
            raise RuntimeError(f'Bundled libSDL3.so.0 not resolved in clean env:\n{ldd_out}')

        linux_res = run_movie_once(linux_launcher, disc, movie, frames, Path(ltmp) / 'run')

        win_res = None
        if wine and windows_zip:
            with zipfile.ZipFile(windows_zip) as zf:
                zf.extractall(wtmp)
            win_dir = next(Path(wtmp).iterdir())
            win_exe = win_dir / 'astal.exe'
            win_res = run_movie_once(
                win_exe, disc, movie, frames, Path(wtmp) / 'run',
                wine=wine, wine_prefix=wine_prefix,
            )
            if win_res['hashes'] != linux_res['hashes']:
                diff = next(i for i, (a, b) in enumerate(zip(linux_res['hashes'], win_res['hashes']), 1) if a != b)
                raise RuntimeError(f'Clean release archive mismatch between Linux and Wine at frame {diff}')

        return {
            'linux_final_hash': linux_res['final_hash'],
            'linux_recompiled': linux_res['stats']['recompiled'],
            'wine_final_hash': win_res['final_hash'] if win_res else None,
            'wine_matches_linux': (win_res is not None and win_res['hashes'] == linux_res['hashes']),
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('none', 'core', 'full'), default='core')
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--linux-binary', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--windows-binary', type=Path, default=Path('build/astal-windows/astal.exe'))
    parser.add_argument('--wine', type=Path)
    parser.add_argument('--wine-prefix', type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--skip-unit', action='store_true')
    parser.add_argument('--skip-runtime', action='store_true')
    parser.add_argument('--check-archives', action='store_true')
    parser.add_argument('--release-dir', type=Path, default=Path('work/release'))
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent

    if not args.skip_unit:
        print('=== Python unit tests ===', flush=True)
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(root / 'tools'), '-p', 'test_*.py'], check=True)

    if not args.skip_runtime:
        print('=== Runtime C++ tests ===', flush=True)
        subprocess.run([sys.executable, str(root / 'tools/check_runtime.py')], cwd=root, check=True)

    if args.suite != 'none':
        movies = discover_movies(root, args.suite)
        print(f'=== Movie suite ({args.suite}: {len(movies)} movies) ===', flush=True)
        with tempfile.TemporaryDirectory(prefix='ci-movies-', dir=root / 'work/astal') as work_dir:
            work_path = Path(work_dir)

            def run_linux(item):
                movie_path, frames, test_writes = item
                name = movie_path.stem
                res = run_movie_once(
                    args.linux_binary, args.disc, movie_path, frames, work_path / 'linux' / name,
                    test_writes=test_writes,
                )
                print(f'LINUX PASS {movie_path.relative_to(root)} ({frames}f, {res["final_hash"]})', flush=True)
                return movie_path, frames, test_writes, res

            with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
                linux_results = list(pool.map(run_linux, movies))

            if args.wine:
                if not args.wine_prefix:
                    parser.error('--wine-prefix is required with --wine')
                for movie_path, frames, test_writes, linux_res in linux_results:
                    name = movie_path.stem
                    win_res = run_movie_once(
                        args.windows_binary, args.disc, movie_path, frames, work_path / 'wine' / name,
                        test_writes=test_writes, wine=args.wine, wine_prefix=args.wine_prefix,
                    )
                    if win_res['hashes'] != linux_res['hashes']:
                        diff = next(i for i, (a, b) in enumerate(zip(linux_res['hashes'], win_res['hashes']), 1) if a != b)
                        raise RuntimeError(f'Linux vs Wine mismatch on {movie_path.name} at frame {diff}')
                    print(f'WINE  PASS {movie_path.relative_to(root)} ({frames}f, matches Linux)', flush=True)

    if args.check_archives:
        print('=== Clean release archive acceptance test ===', flush=True)
        linux_tar = args.release_dir / 'astal-linux-x86_64.tar.gz'
        windows_zip = args.release_dir / 'astal-windows-x86_64.zip'
        summary = verify_clean_release_archives(
            linux_tar=linux_tar,
            windows_zip=windows_zip if windows_zip.is_file() else None,
            disc=args.disc,
            movie=root / 'games/astal/movies/menu-start.txt',
            frames=1800,
            wine=args.wine,
            wine_prefix=args.wine_prefix,
        )
        print('CLEAN ARCHIVE ACCEPTANCE PASS:', json.dumps(summary), flush=True)

    return 0


if __name__ == '__main__':
    sys.exit(main())
