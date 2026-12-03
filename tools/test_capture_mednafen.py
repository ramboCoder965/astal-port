"""Tests for safeguarded Mednafen capture helper."""
from pathlib import Path
import tempfile
import unittest

from capture_mednafen import (
    build_command,
    build_crop_scale_filter,
    build_jump_cheats,
    check_disk_space,
    should_stop,
)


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
        slstart_idx = cmd.index('-ss.slstart')
        self.assertEqual(cmd[slstart_idx + 1], '8')
        slend_idx = cmd.index('-ss.slend')
        self.assertEqual(cmd[slend_idx + 1], '231')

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


    def test_build_crop_scale_filter(self):
        self.assertIsNone(build_crop_scale_filter(320, 224))
        self.assertEqual(build_crop_scale_filter(682, 448), 'crop=640:448:22:0,scale=320:224:flags=neighbor')
        self.assertEqual(build_crop_scale_filter(704, 448), 'crop=640:448:32:0,scale=320:224:flags=neighbor')
        self.assertEqual(build_crop_scale_filter(640, 480), 'scale=320:224:flags=neighbor')

    def test_build_jump_cheats_generates_big_endian_two_line_entries(self):
        self.assertIsNone(build_jump_cheats())
        cht = build_jump_cheats(round_num=3, stage_num=1)
        lines = cht.splitlines()
        self.assertEqual(lines[0], '[5244769a766dc6904d11d897c87cf049]')
        # 5 cheats -> 1 header + 5 * 2 lines = 11 lines, each cheat followed by an empty condition line
        self.assertEqual(len(lines), 11)
        self.assertIn('R A 2 B 0 060b028a 0009', lines[1])
        self.assertEqual(lines[2], '')
        self.assertIn('R A 2 B 0 060b028e 0009', lines[3])
        self.assertEqual(lines[4], '')
        self.assertIn('R A 2 B 0 060b02a8 e206', lines[5])
        self.assertIn('R A 2 B 0 060dbb8a 0003', lines[7])
        self.assertIn('R A 2 B 0 060dbb8c 0001', lines[9])
        with self.assertRaises(ValueError):
            build_jump_cheats(mode=12)

    def test_build_jump_cheats_appends_validated_pokes(self):
        cht = build_jump_cheats(mode=5, pokes=('060DBCBA:0001', '060dbcbe:10'))
        lines = cht.splitlines()
        self.assertEqual(len(lines), 11)
        self.assertIn('R A 2 B 0 060b02a8 e205', lines[5])
        self.assertIn('R A 2 B 0 060dbcba 0001', lines[7])
        self.assertIn('R A 2 B 0 060dbcbe 0010', lines[9])
        only = build_jump_cheats(pokes=('060DBBBE:0001',)).splitlines()
        self.assertEqual(len(only), 3)
        self.assertIn('R A 2 B 0 060dbbbe 0001', only[1])
        for bad in ('060DBBBF:0001', '05000000:0001', '060DBBBE:10000', 'nonsense'):
            with self.assertRaises(ValueError):
                build_jump_cheats(mode=5, pokes=(bad,))


if __name__ == '__main__':
    unittest.main()
