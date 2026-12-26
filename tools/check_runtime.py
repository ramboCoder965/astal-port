#!/usr/bin/env python3
"""Link synthetic tests against the built toolkit core, excluding all game/host objects."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess


def build_and_run(root, build, link, core, flags, output_index, source_name, exe_stem,
                  wine=None, wine_prefix=None, video_driver='dummy', extra_args=()):
    destination = build / (f'{exe_stem}.exe' if wine else exe_stem)
    sdl_includes = [str(p) for p in (root / 'work/deps/SDL/include', root / 'work/deps/SDL-macos/include',
                                     Path('/opt/homebrew/include'), Path('/usr/local/include')) if p.is_dir()]
    command = [link[0], *flags, '-std=c++20', '-DSATRECOMP_OWN_MACHINE',
               '-I' + str(root / 'third_party/eval/satrecomp/runtime'),
               '-I' + str(root / 'third_party/eval/satrecomp/port'),
               *('-I' + inc for inc in sdl_includes),
               str(root / 'tests' / source_name), str(root / 'third_party/eval/satrecomp/runtime/no_blocks.cpp'),
               str(root / 'third_party/eval/satrecomp/runtime/no_game.cpp'),
               *core, '-o', str(destination), *link[output_index + 2:]]
    subprocess.run(command, cwd=build, check=True)
    environment = {key: value for key, value in os.environ.items() if not key.startswith('SATRECOMP_')}
    for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
        environment.pop(key, None)
    environment.update(SDL_AUDIO_DRIVER='dummy', SDL_VIDEO_DRIVER=video_driver)
    if wine:
        environment.update(WINEDEBUG='-all', WINEPREFIX=str(wine_prefix.resolve()),
                           WINEDLLOVERRIDES='winemenubuilder.exe=d;winedbg.exe=d')
        subprocess.run([str(wine.resolve()), str(destination), *extra_args], cwd=build, env=environment,
                       timeout=60, check=True)
    else:
        subprocess.run([str(destination), *extra_args], env=environment, timeout=60, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=Path('build/astal-dev'))
    parser.add_argument('--test', choices=('all', 'cd', 'video', 'input', 'disc'), default='all')
    parser.add_argument('--allow-no-gpu', action='store_true')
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
            and '/runtime/no_game.cpp.' not in item and '/runtime/no_blocks.cpp.' not in item]
    if not core or any('/gen/' in item or '/port/' in item for item in core):
        raise RuntimeError('Unexpected runtime object selection')
    flags = [item for item in link[1:output] if item not in objects and not item.startswith('-Wl,--dependency-file=')]
    if args.test in ('all', 'cd'):
        build_and_run(root, build, link, core, flags, output, 'runtime_cd.cpp', 'runtime_cd',
                      wine=args.wine, wine_prefix=args.wine_prefix, video_driver='dummy')
    if args.test in ('all', 'video'):
        extra = ('--allow-no-gpu',) if args.allow_no_gpu else ()
        build_and_run(root, build, link, core, flags, output, 'runtime_video.cpp', 'runtime_video',
                      wine=args.wine, wine_prefix=args.wine_prefix, video_driver='offscreen', extra_args=extra)
    if args.test in ('all', 'input'):
        build_and_run(root, build, link, core, flags, output, 'runtime_input.cpp', 'runtime_input',
                      wine=args.wine, wine_prefix=args.wine_prefix, video_driver='dummy')
    if args.test in ('all', 'disc'):
        reader = [item for item in objects if any(f'/port/{part}.cpp.' in item for part in
                                                  ('data_dir', 'disc_files', 'disc_image', 'installer'))]
        build_and_run(root, build, link, core + reader, flags, output, 'runtime_disc.cpp', 'runtime_disc',
                      wine=args.wine, wine_prefix=args.wine_prefix, video_driver='dummy')


if __name__ == '__main__':
    main()
