"""Tests for safeguarded Mednafen capture helper."""
from pathlib import Path
import tempfile
import unittest

from capture_mednafen import build_command, check_disk_space, should_stop


class CaptureMednafenTests(unittest.TestCase):
    def test_build_command_rejects_raw_and_sets_safe_flags(self):
        with self.assertRaises(ValueError):
            build_command('mednafen', 'game.cue', 'bios.bin', 'out', codec='raw')

        cmd = build_command('mednafen', 'game.cue', 'bios.bin', 'out', codec='cscd')
        self.assertIn('cscd', cmd)
        self.assertIn('softfb', cmd)
        self.assertIn('44100', cmd)
        idx = cmd.index('-sound.volume')
        self.assertEqual(cmd[idx + 1], '0')

    def test_check_disk_space_enforces_floor(self):
        with tempfile.TemporaryDirectory() as folder:
            free = check_disk_space(folder, 1)
            self.assertGreater(free, 0)
            with self.assertRaises(RuntimeError):
                check_disk_space(folder, 10**12)

    def test_should_stop_triggers_on_all_safeguards(self):
        self.assertIsNone(should_stop(5.0, 1024, 5000, 20.0, 10000, 2000))
        self.assertEqual(should_stop(20.0, 1024, 5000, 20.0, 10000, 2000), 'timeout')
        self.assertEqual(should_stop(5.0, 10000, 5000, 20.0, 10000, 2000), 'size_cap')
        self.assertEqual(should_stop(5.0, 1024, 1999, 20.0, 10000, 2000), 'disk_floor')


if __name__ == '__main__':
    unittest.main()
