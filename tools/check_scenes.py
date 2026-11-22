#!/usr/bin/env python3
"""Replay recorded selector movies through the coverage checker; optionally compare Wine."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recording-report', type=Path, required=True)
    parser.add_argument('--scene', action='append', help='selector label; repeatable; default all recorded choices')
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--wine', type=Path)
    parser.add_argument('--wine-prefix', type=Path)
    parser.add_argument('--native-reference', type=Path, help='batch report from a completed native check')
    parser.add_argument('--timeout', type=int, default=600, help='timeout per individual movie run')
    args = parser.parse_args()
    if not 1 <= args.jobs <= 4 or args.timeout <= 0:
        parser.error('1 through 4 jobs and a positive timeout are required')
    if bool(args.wine) != bool(args.native_reference) or (args.wine and not args.wine_prefix):
        parser.error('Wine requires --native-reference and --wine-prefix, and vice versa')
    recording = json.loads(args.recording_report.read_text())
    choices = {result['scene']: result for result in recording['results']}
    if not choices or any(not re.fullmatch(r'[0-9]{2}', scene) for scene in choices):
        parser.error('recording report requires two-digit scene choices')
    selected = list(dict.fromkeys(args.scene or choices))
    if any(scene not in choices or not choices[scene]['selected_overlay_observed'] for scene in selected):
        parser.error('each requested scene must have a verified overlay recording')
    native = {}
    if args.native_reference:
        saved = json.loads(args.native_reference.read_text())
        if saved.get('platform') != 'native' or saved['recording_sha256'] != hashlib.sha256(args.recording_report.read_bytes()).hexdigest():
            parser.error('native reference belongs to a different recording report')
        native = {result['scene']: result for result in saved['results']}
        if any(scene not in native or not native[scene]['passed'] for scene in selected):
            parser.error('each requested scene needs a passing native report')
    folder = Path(tempfile.mkdtemp(prefix='scene-checks-', dir='work/astal')).resolve()
    print(f'Evidence: {folder}', flush=True)
    inputs = folder / 'inputs'
    inputs.mkdir()
    for scene in selected:
        source = Path(choices[scene]['movie'])
        if hashlib.sha256(source.read_bytes()).hexdigest() != choices[scene]['movie_sha256']:
            parser.error(f'scene {scene} movie changed since recording')
        shutil.copyfile(source, inputs / f'r{scene}.txt')

    def check(scene):
        output = folder / f'r{scene}'
        output.mkdir()
        command = [sys.executable, str(Path(__file__).with_name('check_coverage.py').resolve()),
                   '--disc', str(args.disc.resolve()), '--movie', str(inputs / f'r{scene}.txt'),
                   '--frames', str(recording['frames']), '--timeout', str(args.timeout), '--out', str(output),
                   '--expect-mode', str(choices[scene]['end_state'][0])]
        for write in recording['test_writes']:
            command += ['--test-write', write]
        if args.wine:
            command += ['--wine', str(args.wine.resolve()), '--wine-prefix', str(args.wine_prefix.resolve()),
                        '--wine-reference', native[scene]['report']]
        try:
            with (output / 'check.log').open('w') as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True,
                               timeout=args.timeout * (1 if args.wine else 5) + 60)
            reports = list(output.glob('coverage-*/report.json'))
            if len(reports) != 1 or not json.loads(reports[0].read_text()).get('passed'):
                raise RuntimeError('completed coverage report missing')
            print(f'R{scene}: PASS', flush=True)
            return {'scene': scene, 'passed': True, 'report': str(reports[0])}
        except (OSError, subprocess.SubprocessError, RuntimeError) as error:
            print(f'R{scene}: FAILED; see {output / "check.log"}', flush=True)
            return {'scene': scene, 'passed': False, 'error': str(error), 'log': str(output / 'check.log')}

    # Wine uses one established prefix serially; native replays have independent settings and backups.
    with ThreadPoolExecutor(max_workers=1 if args.wine else args.jobs) as pool:
        results = list(pool.map(check, selected))
    report = {'platform': 'wine' if args.wine else 'native',
              'recording_sha256': hashlib.sha256(args.recording_report.read_bytes()).hexdigest(),
              'recording_report': str(args.recording_report.resolve()), 'results': results,
              'passed': all(result['passed'] for result in results),
              'scope': 'Translation/platform parity for recorded scene-entry paths; not full scene or reference correctness.'}
    (folder / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Report: {folder / "report.json"}', flush=True)
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
