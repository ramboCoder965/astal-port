"""Tests for release package game-data hygiene scanner."""
from pathlib import Path
import tempfile
import unittest

from package_check import main, scan_target


class PackageCheckTests(unittest.TestCase):
    def test_clean_directory_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'README.md').write_text('Astal port')
            (Path(folder) / 'astal').write_bytes(b'\x7fELF')
            res = scan_target(folder)
            self.assertTrue(res['clean'])
            self.assertEqual(res['scanned_files'], 2)
            self.assertEqual(main([folder]), 0)

    def test_forbidden_files_and_disc_hashes_fail(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as disc:
            disc_bin = Path(disc) / 'R11.BIN'
            disc_bin.write_bytes(b'secret-disc-code')

            pkg = Path(folder)
            (pkg / 'copied.bin').write_bytes(b'secret-disc-code')
            (pkg / 'game.cue').write_text('FILE "x.bin" BINARY')
            (pkg / 'shot.bmp').write_bytes(b'BM')
            (pkg / 'blocks_001.cpp').write_text('// gen')
            (pkg / 'ip.bin').write_bytes(b'SEGA SEGASATURN ' + b'\x00' * 16)

            res = scan_target(pkg, disc_dir=disc)
            self.assertFalse(res['clean'])
            paths = {item['path'] for item in res['findings']}
            self.assertEqual(paths, {'copied.bin', 'game.cue', 'shot.bmp', 'blocks_001.cpp', 'ip.bin'})
            self.assertEqual(main([str(pkg), '--disc-dir', disc]), 1)


if __name__ == '__main__':
    unittest.main()
