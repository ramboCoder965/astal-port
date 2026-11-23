#!/usr/bin/env python3
"""Automated Software-vs-GPU parity and runtime-warning regression harness."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_coverage import check_test_writes, collect_warnings, parse_test_writes
from compare_ref import compare_rgb_arrays, load_rgb


@dataclass(frozen=True)
class ParityCase:
    name: str
    movie: str
    frames: int
    checkpoints: tuple[int, ...]
    max_mad: float
    min_pct_within_8: float
    test_writes: tuple[str, ...] = ()
    suite: str = 'core'
    expected_sw_sha256: dict[int, str] = field(default_factory=dict)
    forbidden_sw_sha256: dict[int, str] = field(default_factory=dict)


CASES: tuple[ParityCase, ...] = (
    ParityCase(
        name='r31',
        movie='games/astal/movies/scenes-play/r31.txt',
        frames=2400,
        checkpoints=(2400,),
        max_mad=1.2,
        min_pct_within_8=98.0,
        test_writes=('637:060DBB82:0004',),
        # Hardware disables gradation in CRMD=1 (RAMCTL=0x130E); lock SW hash to prevent regression.
        expected_sw_sha256={2400: '86abe3a58088835e5cb9b8e64c3baf08b84462a1375c021b29b14d56fc915a21'},
    ),
    ParityCase(
        name='r64',
        movie='games/astal/movies/scenes-play/r64.txt',
        frames=3600,
        checkpoints=(2400, 3000, 3600),
        max_mad=1.5,
        min_pct_within_8=95.0,
        test_writes=('637:060DBB82:0004',),
    ),
    ParityCase(
        name='r12',
        movie='games/astal/movies/scenes-play/r12.txt',
        frames=2400,
        checkpoints=(2400,),
        max_mad=0.5,
        min_pct_within_8=99.0,
        test_writes=('637:060DBB82:0004',),
    ),
    ParityCase(
        name='r22',
        movie='games/astal/movies/scenes-play/r22.txt',
        frames=2400,
        checkpoints=(2400,),
        max_mad=1.5,
        min_pct_within_8=97.5,
        test_writes=('637:060DBB82:0004',),
    ),
    ParityCase(
        name='boot',
        movie='games/astal/movies/boot.txt',
        frames=900,
        checkpoints=(600, 900),
        max_mad=0.1,
        min_pct_within_8=99.9,
        suite='extended',
    ),
    ParityCase(
        name='options-probe',
        movie='games/astal/movies/options-probe.txt',
        frames=3600,
        checkpoints=(1500, 2100, 3300),
        max_mad=0.3,
        min_pct_within_8=99.9,
        suite='extended',
    ),
    ParityCase(
        name='gameplay-extended',
        movie='games/astal/movies/gameplay-extended.txt',
        frames=3600,
        checkpoints=(2400, 3000, 3600),
        max_mad=0.5,
        min_pct_within_8=99.5,
        suite='extended',
    ),
    ParityCase(
        name='mode01-logo',
        movie='games/astal/movies/mode01-logo.txt',
        frames=1300,
        checkpoints=(900, 1200),
        max_mad=0.1,
        min_pct_within_8=99.9,
        suite='extended',
    ),
    ParityCase(
        name='mode03-bpt',
        movie='games/astal/movies/mode03-bpt.txt',
        frames=2400,
        checkpoints=(1200, 1800, 2400),
        max_mad=0.3,
        min_pct_within_8=99.9,
        suite='extended',
    ),
    ParityCase(
        name='mode05-cpt',
        movie='games/astal/movies/mode05-cpt.txt',
        frames=2400,
        checkpoints=(1200, 1800, 2400),
        max_mad=0.3,
        min_pct_within_8=99.9,
        suite='extended',
    ),
)


def select_cases(suite, names):
    if names:
        by_name = {c.name: c for c in CASES}
        missing = [n for n in names if n not in by_name]
        if missing:
            raise ValueError(f'Unknown case(s): {", ".join(missing)}')
        return [by_name[n] for n in names]
    if suite == 'core':
        return [c for c in CASES if c.suite == 'core']
    return list(CASES)


def png_rgba_sha256(path):
    arr = np.asarray(Image.open(path).convert('RGBA'), dtype=np.uint8)
    return hashlib.sha256(arr.tobytes()).hexdigest()


def evaluate_logs(sw_log, gpu_log, expected_test_writes):
    errors = []
    for label, log in (('sw', sw_log), ('gpu', gpu_log)):
        warns = collect_warnings(log)
        if warns:
            errors.append(f'{label}: runtime warnings: {warns[:3]}')
        try:
            check_test_writes(log, list(expected_test_writes))
        except RuntimeError as exc:
            errors.append(f'{label}: {exc}')
    for marker in ('No GPU renderer', 'SDL_Init:'):
        if marker in gpu_log:
            errors.append(f'gpu: fell back or failed init ({marker})')
    return errors


def evaluate_checkpoints(case, sw_dir, gpu_dir, diff_dir=None):
    results = []
    errors = []
    for frame in case.checkpoints:
        sw_png = sw_dir / f'frame-{frame:06d}.png'
        gpu_png = gpu_dir / f'frame-{frame:06d}.png'
        if not sw_png.exists() or not gpu_png.exists():
            errors.append(f'@{frame}: missing screenshot ({sw_png.exists()=}, {gpu_png.exists()=})')
            continue
        sw_arr = load_rgb(sw_png)
        gpu_arr = load_rgb(gpu_png)
        if sw_arr.shape != (224, 320, 3) or gpu_arr.shape != (224, 320, 3):
            errors.append(f'@{frame}: unexpected dimensions sw={sw_arr.shape} gpu={gpu_arr.shape}')
            continue
        if int(sw_arr.max()) == 0 or int(gpu_arr.max()) == 0:
            errors.append(f'@{frame}: all-black frame')
            continue
        metrics = compare_rgb_arrays(sw_arr, gpu_arr)
        metrics['frame'] = frame
        sw_sha = png_rgba_sha256(sw_png)
        metrics['sw_rgba_sha256'] = sw_sha
        if frame in case.expected_sw_sha256 and sw_sha != case.expected_sw_sha256[frame]:
            errors.append(f'@{frame}: SW SHA-256 mismatch ({sw_sha} != {case.expected_sw_sha256[frame]})')
        if frame in case.forbidden_sw_sha256 and sw_sha == case.forbidden_sw_sha256[frame]:
            errors.append(f'@{frame}: SW SHA-256 matched forbidden regressed hash ({sw_sha})')
        if metrics['mad'] > case.max_mad:
            errors.append(f'@{frame}: MAD {metrics["mad"]:.4f} > {case.max_mad:.4f}')
        if metrics['pct_within_8'] < case.min_pct_within_8:
            errors.append(f'@{frame}: pct_within_8 {metrics["pct_within_8"]:.3f}% < {case.min_pct_within_8:.3f}%')
        if errors and diff_dir is not None:
            diff_dir.mkdir(parents=True, exist_ok=True)
            vis = np.clip(np.abs(gpu_arr - sw_arr) * 4, 0, 255).astype(np.uint8)
            Image.fromarray(vis, mode='RGB').save(diff_dir / f'diff-{frame:06d}.png')
        results.append(metrics)
    return results, errors


def _run_mode(exe, disc, case, mode, out_dir, timeout):
    out_dir.mkdir(parents=True, exist_ok=True)
    step = int(np.gcd.reduce(case.checkpoints))
    env = {k: v for k, v in os.environ.items() if not k.startswith('SATRECOMP_')}
    for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(key, None)
    env['SDL_AUDIODRIVER'] = 'dummy'
    env['SDL_VIDEODRIVER'] = 'offscreen' if mode == 'gpu' else 'dummy'
    if case.test_writes:
        env['SATRECOMP_TEST_WRITES'] = ','.join(parse_test_writes(case.test_writes, case.frames))
    cmd = [
        str(exe),
        '--disc', str(disc),
        '--movie', str(case.movie),
        '--headless', '--mute',
        '--frames', str(case.frames),
        '--video', mode,
        '--settings', str(out_dir / 'settings.ini'),
        '--backup', str(out_dir / 'backup.bin'),
        '--shot-every', f'{step}:{out_dir / "frame-"}',
    ]
    if mode == 'gpu':
        cmd.extend(['--internal-scale', '1', '--output', '320x224'])
    proc = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    log_text = proc.stdout or ''
    (out_dir / 'run.log').write_text(log_text)
    if proc.returncode != 0:
        raise RuntimeError(f'{case.name} ({mode}) exited with code {proc.returncode}')
    return log_text


def run_case(exe, disc, case, root_out, timeout, diff_on_fail):
    case_dir = root_out / case.name
    sw_dir = case_dir / 'sw'
    gpu_dir = case_dir / 'gpu'
    expected_tw = parse_test_writes(case.test_writes, case.frames) if case.test_writes else []
    errors = []
    sw_log = ''
    gpu_log = ''
    try:
        sw_log = _run_mode(exe, disc, case, 'software', sw_dir, timeout)
    except Exception as exc:
        errors.append(str(exc))
    try:
        gpu_log = _run_mode(exe, disc, case, 'gpu', gpu_dir, timeout)
    except Exception as exc:
        errors.append(str(exc))
    if sw_log and gpu_log:
        errors.extend(evaluate_logs(sw_log, gpu_log, expected_tw))
    diff_dir = (case_dir / 'diff') if diff_on_fail else None
    checkpoints, cp_errors = evaluate_checkpoints(case, sw_dir, gpu_dir, diff_dir=diff_dir)
    errors.extend(cp_errors)
    return {
        'name': case.name,
        'movie': case.movie,
        'frames': case.frames,
        'passed': len(errors) == 0,
        'errors': errors,
        'checkpoints': checkpoints,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--exe', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--suite', choices=('core', 'extended'), default='core')
    parser.add_argument('--case', action='append', default=[], dest='cases')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=180)
    parser.add_argument('--out', type=Path, default=Path('work/astal'))
    parser.add_argument('--diff-on-fail', action='store_true')
    args = parser.parse_args(argv)

    cases = select_cases(args.suite, args.cases)
    args.out.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix='gpu-parity-', dir=args.out))
    workers = max(1, min(args.jobs, len(cases)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(
            lambda c: run_case(args.exe, args.disc, c, run_dir, args.timeout, args.diff_on_fail),
            cases,
        ))
    passed = all(r['passed'] for r in results)
    report = {'passed': passed, 'suite': args.suite, 'cases': results}
    report_path = run_dir / 'report.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    for r in results:
        status = 'PASS' if r['passed'] else 'FAIL'
        summary = ', '.join(f"@{c['frame']} mad={c['mad']:.4f} within8={c['pct_within_8']:.2f}%" for c in r['checkpoints'])
        print(f"{status} {r['name']}: {summary}" + (f" | errors={r['errors']}" if r['errors'] else ''))
    print(f'Report: {report_path}')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
