#!/usr/bin/env python3
"""Link synthetic tests against the built toolkit core, excluding all game/host objects."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=Path('build/astal-dev'))
    parser.add_argument('--wine', type=Path)
    parser.add_argument('--wine-prefix', type=Path)
    args = parser.parse_args()
    if args.wine and not args.wine_prefix:
        parser.error('--wine-prefix is required with --wine')
    root = Path(__file__).resolve().parent.parent
    build = args.build.resolve()
    subprocess.run(['cmake', '--build', str(build), '--parallel', '4'], check=True)
    lines = subprocess.check_output(['ninja', '-C', str(build), '-t', 'commands', 'astal'], text=True).splitlines()
    link = shlex.split(lines[-1])
    if link[:2] != [':', '&&'] or link[-2:] != ['&&', ':']:
        raise RuntimeError('Unexpected Ninja link rule')
    link = link[2:-2]
    output = link.index('-o')
    objects = [item for item in link[1:output] if item.endswith(('.o', '.obj'))]
    prefix = 'CMakeFiles/astal.dir/'
    core = [item for item in objects if item.startswith(tuple(prefix + part + '/' for part in
                                                            ('machine', 'sound', 'video', 'runtime', 'recomp-common')))
            and '/runtime/no_game.cpp.' not in item]
    if not core or any('/gen/' in item or '/port/' in item for item in core):
        raise RuntimeError('Unexpected runtime object selection')
    flags = [item for item in link[1:output] if item not in objects and not item.startswith('-Wl,--dependency-file=')]
    destination = build / ('runtime_cd.exe' if args.wine else 'runtime_cd')
    command = [link[0], *flags, '-std=c++20', '-DSATRECOMP_OWN_MACHINE',
               '-I' + str(root / 'third_party/eval/satrecomp/runtime'),
               str(root / 'tests/runtime_cd.cpp'), str(root / 'third_party/eval/satrecomp/runtime/no_blocks.cpp'),
               str(root / 'third_party/eval/satrecomp/runtime/no_game.cpp'),
               *core, '-o', str(destination), *link[output + 2:]]
    subprocess.run(command, cwd=build, check=True)
    environment = {key: value for key, value in os.environ.items() if not key.startswith('SATRECOMP_')}
    for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
        environment.pop(key, None)
    environment.update(SDL_AUDIO_DRIVER='dummy', SDL_VIDEO_DRIVER='dummy')
    if args.wine:
        environment.update(WINEDEBUG='-all', WINEPREFIX=str(args.wine_prefix.resolve()),
                           WINEDLLOVERRIDES='winemenubuilder.exe=d;winedbg.exe=d')
        subprocess.run([str(args.wine.resolve()), str(destination)], cwd=build, env=environment,
                       timeout=60, check=True)
    else:
        subprocess.run([str(destination)], env=environment, timeout=60, check=True)


if __name__ == '__main__':
    main()
