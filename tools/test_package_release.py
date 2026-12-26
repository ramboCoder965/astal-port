"""Tests for Linux and Windows release packaging."""
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
import zipfile

from package_release import LINUX_LAUNCHER_SCRIPT, WINDOWS_REQUIRED_DLLS, package_linux, package_windows


class PackageReleaseTests(unittest.TestCase):
    def _make_fake_repo(self, root: Path):
        (root / 'README.md').write_text('# Astal\n', encoding='utf-8')
        (root / 'LICENSE').write_text('GPL-3.0\n', encoding='utf-8')
        (root / 'THIRD_PARTY_NOTICES.md').write_text('# Notices\n', encoding='utf-8')
        (root / 'docs').mkdir(parents=True)
        (root / 'docs' / 'CONTROLS.md').write_text('# Controls\n', encoding='utf-8')
        (root / 'licenses').mkdir(parents=True)
        for name in (
            'SDL3-zlib.txt',
            'zlib.txt',
            'libchdr-BSD-3-Clause.txt',
            'LLVM-Apache-2.0-with-exceptions.txt',
            'GCC-Runtime-Library-Exception-3.1.txt',
        ):
            (root / 'licenses' / name).write_text(f'License {name}\n', encoding='utf-8')

    def test_package_linux_tarball_layout_and_hygiene(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'repo'
            root.mkdir()
            self._make_fake_repo(root)

            build = Path(tmp) / 'build-linux'
            build.mkdir()
            (build / 'astal').write_bytes(b'\x7fELFfake-linux-bin')

            sdl_lib = Path(tmp) / 'sdl-lib'
            sdl_lib.mkdir()
            (sdl_lib / 'libSDL3.so.0.4.20').write_bytes(b'\x7fELFfake-sdl3')
            (sdl_lib / 'libSDL3.so.0').symlink_to('libSDL3.so.0.4.20')

            out_dir = Path(tmp) / 'release'
            archive, report = package_linux(
                root=root,
                linux_build=build,
                sdl_lib_dir=sdl_lib,
                out_dir=out_dir,
                strip_tool=None,
            )
            self.assertTrue(archive.is_file())
            self.assertTrue(report['clean'])
            with tarfile.open(archive, 'r:gz') as tf:
                names = set(tf.getnames())
            self.assertIn('astal-linux-x86_64/astal', names)
            self.assertIn('astal-linux-x86_64/install.sh', names)
            self.assertIn('astal-linux-x86_64/bin/astal', names)
            self.assertIn('astal-linux-x86_64/lib/libSDL3.so.0', names)
            self.assertIn('astal-linux-x86_64/README.md', names)
            self.assertIn('astal-linux-x86_64/LICENSE', names)
            self.assertIn('astal-linux-x86_64/THIRD_PARTY_NOTICES.md', names)
            self.assertIn('astal-linux-x86_64/licenses/SDL3-zlib.txt', names)

    def test_linux_launcher_works_through_a_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'some where'
            (folder / 'bin').mkdir(parents=True)
            (folder / 'astal').write_text(LINUX_LAUNCHER_SCRIPT, encoding='utf-8')
            (folder / 'bin' / 'astal').write_text('#!/bin/sh\necho "$1 $LD_LIBRARY_PATH"\n', encoding='utf-8')
            for file in ('astal', 'bin/astal'):
                (folder / file).chmod(0o755)
            link = Path(tmp) / 'link'
            link.symlink_to(folder / 'astal')
            output = subprocess.check_output([str(link), 'word'], text=True, env={'PATH': os.environ['PATH']})
            self.assertEqual(output.strip(), f'word {folder.resolve()}/lib')

    def test_package_windows_zip_layout_and_hygiene(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'repo'
            root.mkdir()
            self._make_fake_repo(root)

            build = Path(tmp) / 'build-win'
            build.mkdir()
            (build / 'astal.exe').write_bytes(b'MZfake-win-exe')
            for dll in WINDOWS_REQUIRED_DLLS:
                (build / dll).write_bytes(b'MZfake-dll-' + dll.encode('ascii'))

            out_dir = Path(tmp) / 'release'
            archive, report = package_windows(
                root=root,
                windows_build=build,
                out_dir=out_dir,
                strip_tool='',
            )
            self.assertTrue(archive.is_file())
            self.assertTrue(report['clean'])
            with zipfile.ZipFile(archive) as zf:
                names = set(zf.namelist())
            self.assertIn('astal-windows-x86_64/astal.exe', names)
            self.assertIn('astal-windows-x86_64/install.bat', names)
            for dll in WINDOWS_REQUIRED_DLLS:
                self.assertIn(f'astal-windows-x86_64/{dll}', names)
            self.assertIn('astal-windows-x86_64/README.md', names)
            self.assertIn('astal-windows-x86_64/LICENSE', names)
            self.assertIn('astal-windows-x86_64/licenses/GCC-Runtime-Library-Exception-3.1.txt', names)

    def test_package_windows_missing_dll_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'repo'
            root.mkdir()
            self._make_fake_repo(root)

            build = Path(tmp) / 'build-win'
            build.mkdir()
            (build / 'astal.exe').write_bytes(b'MZfake-win-exe')

            with self.assertRaises(FileNotFoundError):
                package_windows(root=root, windows_build=build, out_dir=Path(tmp) / 'out', strip_tool='')

    def test_patch_series_matches_patch_directory(self):
        patch_dir = Path(__file__).resolve().parent / 'patches'
        series_lines = [
            line.strip()
            for line in (patch_dir / 'series').read_text(encoding='utf-8').splitlines()
            if line.strip() and not line.strip().startswith('#')
        ]
        disk_patches = sorted(p.name for p in patch_dir.glob('*.patch'))
        self.assertEqual(sorted(series_lines), disk_patches)
        self.assertEqual(len(series_lines), len(set(series_lines)))


if __name__ == '__main__':
    unittest.main()
