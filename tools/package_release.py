#!/usr/bin/env python3
"""Build portable Linux (.tar.gz), Windows (.zip) and macOS (.zip) release archives and scan them for game data."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from package_check import scan_target


LINUX_LAUNCHER_SCRIPT = """#!/bin/sh
set -eu
DIR=$(dirname -- "$(readlink -f -- "$0")")
export LD_LIBRARY_PATH="$DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$DIR/bin/astal" "$@"
"""

LINUX_INSTALL_SCRIPT = """#!/bin/sh
# Install Astal for the current user (~/.local/opt/astal, ~/.local/bin/astal, desktop entry)
# and launch the first-run disc installer.
set -eu
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/astal-port"
BIN_DIR="$HOME/.local/bin"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

mkdir -p "$DEST" "$BIN_DIR" "$APP_DIR"
cp -a "$SRC/." "$DEST/"
chmod +x "$DEST/astal" "$DEST/bin/astal" "$DEST/install.sh"
ln -sf "$DEST/astal" "$BIN_DIR/astal"

cat > "$APP_DIR/astal.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Astal
Comment=Astal (Sega Saturn) Native Port
Exec=$DEST/astal
Terminal=false
Categories=Game;
EOF

echo "Installed Astal to: $DEST"
echo "Launcher symlink:   $BIN_DIR/astal"
echo "Desktop entry:      $APP_DIR/astal.desktop"
echo ""
echo "Starting Astal (choose your Astal USA disc image when asked)..."
exec "$DEST/astal" "$@"
"""

WINDOWS_INSTALL_SCRIPT = """@echo off
setlocal
set "SRC=%~dp0"
set "DEST=%LOCALAPPDATA%\\Astal"

echo Installing Astal to %DEST% ...
if not exist "%DEST%" mkdir "%DEST%"
robocopy "%SRC%." "%DEST%" /E /NFL /NDL /NJH /NJS /NC /NS >nul
if errorlevel 8 (
    echo ERROR: Failed to copy files to %DEST%.
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "foreach ($dir in @([Environment]::GetFolderPath('Desktop'), (Join-Path ([Environment]::GetFolderPath('Programs')) 'Astal'))) { " ^
  "  New-Item -ItemType Directory -Force -Path $dir | Out-Null; " ^
  "  $s = $ws.CreateShortcut((Join-Path $dir 'Astal.lnk')); " ^
  "  $s.TargetPath = Join-Path $env:LOCALAPPDATA 'Astal\\astal.exe'; " ^
  "  $s.WorkingDirectory = Join-Path $env:LOCALAPPDATA 'Astal'; " ^
  "  $s.Description = 'Astal (Sega Saturn) Native Port'; " ^
  "  $s.Save(); " ^
  "}"

echo.
echo Installed Astal to: %DEST%
echo Created Desktop and Start Menu shortcuts.
echo Starting Astal (choose your Astal USA disc image when asked)...
start "" "%DEST%\\astal.exe"
endlocal
"""

WINDOWS_REQUIRED_DLLS = (
    'libgcc_s_seh-1.dll',
    'libstdc++-6.dll',
    'libwinpthread-1.dll',
)

COMMON_DOCS = (
    ('README.md', 'README.md'),
    ('LICENSE', 'LICENSE'),
    ('THIRD_PARTY_NOTICES.md', 'THIRD_PARTY_NOTICES.md'),
    ('docs/CONTROLS.md', 'docs/CONTROLS.md'),
)

LINUX_LICENSES = (
    'licenses/LLVM-Apache-2.0-with-exceptions.txt',
    'licenses/SDL3-zlib.txt',
    'licenses/zlib.txt',
    'licenses/libchdr-BSD-3-Clause.txt',
)

WINDOWS_LICENSES = (
    'licenses/SDL3-zlib.txt',
    'licenses/zlib.txt',
    'licenses/libchdr-BSD-3-Clause.txt',
    'licenses/GCC-Runtime-Library-Exception-3.1.txt',
)


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def copy_common_files(root, stage_dir, license_paths):
    for src_rel, dst_rel in COMMON_DOCS:
        src = root / src_rel
        if not src.is_file():
            raise FileNotFoundError(f'Missing required release doc: {src}')
        dst = stage_dir / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    for lic_rel in license_paths:
        src = root / lic_rel
        if not src.is_file():
            raise FileNotFoundError(f'Missing required license text: {src}')
        dst = stage_dir / lic_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def maybe_strip(binary_path, strip_tool):
    if not strip_tool:
        return False
    resolved = shutil.which(str(strip_tool)) or (str(strip_tool) if Path(strip_tool).is_file() else None)
    if not resolved:
        return False
    subprocess.run([resolved, '--strip-unneeded', str(binary_path)], check=True)
    return True


def find_sdl3_so(sdl_lib_dir):
    sdl_dir = Path(sdl_lib_dir)
    for candidate in (sdl_dir / 'libSDL3.so.0', sdl_dir / 'libSDL3.so'):
        if candidate.exists():
            return candidate.resolve()
    matches = sorted(sdl_dir.glob('libSDL3.so.0.*'))
    if matches:
        return matches[-1].resolve()
    raise FileNotFoundError(f'Could not find libSDL3.so.0 in {sdl_dir}')


def package_linux(root, linux_build, sdl_lib_dir, out_dir, archive_stem='astal-linux-x86_64',
                  strip_tool='strip', disc_dir=None):
    binary = Path(linux_build) / 'astal'
    if not binary.is_file():
        raise FileNotFoundError(f'Missing Linux binary: {binary}')
    sdl_so = find_sdl3_so(sdl_lib_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f'{archive_stem}.tar.gz'

    with tempfile.TemporaryDirectory(prefix='stage-linux-') as tmp:
        stage_root = Path(tmp) / archive_stem
        (stage_root / 'bin').mkdir(parents=True)
        (stage_root / 'lib').mkdir(parents=True)

        dst_bin = stage_root / 'bin' / 'astal'
        shutil.copy2(binary, dst_bin)
        maybe_strip(dst_bin, strip_tool)
        dst_bin.chmod(0o755)

        dst_sdl = stage_root / 'lib' / 'libSDL3.so.0'
        shutil.copy2(sdl_so, dst_sdl)
        maybe_strip(dst_sdl, strip_tool)
        dst_sdl.chmod(0o755)

        launcher = stage_root / 'astal'
        launcher.write_text(LINUX_LAUNCHER_SCRIPT, encoding='utf-8')
        launcher.chmod(0o755)

        installer = stage_root / 'install.sh'
        installer.write_text(LINUX_INSTALL_SCRIPT, encoding='utf-8')
        installer.chmod(0o755)

        copy_common_files(root, stage_root, LINUX_LICENSES)

        with tarfile.open(archive_path, 'w:gz', compresslevel=6) as tf:
            for item in sorted(stage_root.rglob('*')):
                arcname = item.relative_to(Path(tmp)).as_posix()
                tf.add(item, arcname=arcname, recursive=False)

    report = scan_target(archive_path, disc_dir=disc_dir)
    if not report['clean']:
        archive_path.unlink(missing_ok=True)
        raise RuntimeError(f'Linux archive failed hygiene scan: {report["findings"]}')
    return archive_path, report


def package_windows(root, windows_build, out_dir, archive_stem='astal-windows-x86_64',
                    strip_tool=None, disc_dir=None):
    win_dir = Path(windows_build)
    binary = win_dir / 'astal.exe'
    if not binary.is_file():
        raise FileNotFoundError(f'Missing Windows binary: {binary}')
    if strip_tool is None:
        local_strip = root / 'work/deps/mingw/usr/bin/x86_64-w64-mingw32-strip'
        strip_tool = str(local_strip) if local_strip.is_file() else 'x86_64-w64-mingw32-strip'

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f'{archive_stem}.zip'

    with tempfile.TemporaryDirectory(prefix='stage-windows-') as tmp:
        stage_root = Path(tmp) / archive_stem
        stage_root.mkdir(parents=True)

        dst_bin = stage_root / 'astal.exe'
        shutil.copy2(binary, dst_bin)
        maybe_strip(dst_bin, strip_tool)

        for dll_name in WINDOWS_REQUIRED_DLLS:
            dll_src = win_dir / dll_name
            if not dll_src.is_file():
                raise FileNotFoundError(f'Missing required Windows runtime DLL: {dll_src}')
            shutil.copy2(dll_src, stage_root / dll_name)

        (stage_root / 'install.bat').write_text(WINDOWS_INSTALL_SCRIPT.replace('\n', '\r\n'), encoding='utf-8')

        copy_common_files(root, stage_root, WINDOWS_LICENSES)

        with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for item in sorted(stage_root.rglob('*')):
                if item.is_file():
                    arcname = item.relative_to(Path(tmp)).as_posix()
                    zf.write(item, arcname=arcname)

    report = scan_target(archive_path, disc_dir=disc_dir)
    if not report['clean']:
        archive_path.unlink(missing_ok=True)
        raise RuntimeError(f'Windows archive failed hygiene scan: {report["findings"]}')
    return archive_path, report


MACOS_PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>Astal</string>
    <key>CFBundleDisplayName</key><string>Astal</string>
    <key>CFBundleIdentifier</key><string>com.astal.port</string>
    <key>CFBundleExecutable</key><string>astal</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>VERSION</string>
    <key>CFBundleVersion</key><string>VERSION</string>
    <key>LSMinimumSystemVersion</key><string>13.0</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>LSApplicationCategoryType</key><string>public.app-category.games</string>
</dict>
</plist>
"""


def package_macos(root, binaries, sdl_framework, out_dir, rcodesign, version, archive_stem='astal-macos-universal', disc_dir=None):
    """Astal.app from the Macs' two binaries, made on any system: joined into one and signed ad hoc by rcodesign."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f'{archive_stem}.zip'
    with tempfile.TemporaryDirectory(prefix='stage-macos-') as tmp:
        app = Path(tmp) / 'Astal.app'
        contents = app / 'Contents'
        (contents / 'MacOS').mkdir(parents=True)
        (contents / 'Frameworks').mkdir()
        binary = contents / 'MacOS' / 'astal'
        subprocess.run([str(rcodesign), 'macho-universal-create', '--output', str(binary), *map(str, binaries)], check=True)
        binary.chmod(0o755)
        shutil.copytree(sdl_framework, contents / 'Frameworks' / 'SDL3.framework', symlinks=True,
                        ignore=shutil.ignore_patterns('Headers', 'INSTALL.md', 'README.md', 'CMake'))
        (contents / 'Info.plist').write_text(MACOS_PLIST.replace('VERSION', version), encoding='utf-8')
        copy_common_files(root, contents / 'Resources', LINUX_LICENSES)
        subprocess.run([str(rcodesign), 'sign', str(app)], check=True)
        with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for item in sorted(app.rglob('*')):
                name = item.relative_to(tmp).as_posix()
                if item.is_symlink():
                    info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = (stat.S_IFLNK | 0o755) << 16
                    zf.writestr(info, os.readlink(item))
                elif item.is_file():
                    zf.write(item, arcname=name)
    report = scan_target(archive_path, disc_dir=disc_dir)
    if not report['clean']:
        archive_path.unlink(missing_ok=True)
        raise RuntimeError(f'macOS archive failed hygiene scan: {report["findings"]}')
    return archive_path, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=('all', 'linux', 'windows', 'macos'), default='all',
                        help='all: Linux and Windows (macOS needs --macos-build)')
    parser.add_argument('--linux-build', type=Path, default=Path('build/astal-dev'))
    parser.add_argument('--sdl-lib-dir', type=Path, default=Path('work/deps/SDL/lib'))
    parser.add_argument('--windows-build', type=Path, default=Path('build/astal-windows'))
    parser.add_argument('--macos-build', type=Path, action='append', default=[],
                        help='a folder with a macOS astal (once for each kind of Mac: tools/build_portable.sh)')
    parser.add_argument('--macos-sdl', type=Path,
                        default=Path('work/deps/SDL-dmg/SDL3/SDL3.xcframework/macos-arm64_x86_64/SDL3.framework'))
    parser.add_argument('--rcodesign', type=Path, help='rcodesign, which signs the app (default: the one in work/deps)')
    parser.add_argument('--version', default='1.0')
    parser.add_argument('--out-dir', type=Path, default=Path('work/release'))
    parser.add_argument('--verify-disc-dir', type=Path, help='extracted disc directory for hash hygiene scan')
    parser.add_argument('--no-strip', action='store_true', help='do not strip release binaries')
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    produced = []

    if args.platform in ('all', 'linux'):
        archive, report = package_linux(
            root=root,
            linux_build=args.linux_build,
            sdl_lib_dir=args.sdl_lib_dir,
            out_dir=args.out_dir,
            strip_tool=None if args.no_strip else 'strip',
            disc_dir=args.verify_disc_dir,
        )
        produced.append((archive, report))
        print(f'PACKAGED {archive} ({archive.stat().st_size:,} bytes, clean={report["clean"]}, files={report["scanned_files"]})')

    if args.platform in ('all', 'windows'):
        archive, report = package_windows(
            root=root,
            windows_build=args.windows_build,
            out_dir=args.out_dir,
            strip_tool='' if args.no_strip else None,
            disc_dir=args.verify_disc_dir,
        )
        produced.append((archive, report))
        print(f'PACKAGED {archive} ({archive.stat().st_size:,} bytes, clean={report["clean"]}, files={report["scanned_files"]})')

    if args.macos_build:
        rcodesign = args.rcodesign or next(iter(sorted(Path('work/deps/rcodesign').glob('**/rcodesign'))), None)
        if not rcodesign or not Path(rcodesign).is_file():
            parser.error('--rcodesign is needed for macOS')
        archive, report = package_macos(root, [folder / 'astal' for folder in args.macos_build], args.macos_sdl, args.out_dir,
                                        rcodesign, args.version, disc_dir=args.verify_disc_dir)
        produced.append((archive, report))
        print(f'PACKAGED {archive} ({archive.stat().st_size:,} bytes, clean={report["clean"]}, files={report["scanned_files"]})')

    sums_path = args.out_dir / 'SHA256SUMS.txt'
    lines = [f'{sha256_file(path)}  {path.name}' for path, _ in produced]
    sums_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'WROTE {sums_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
