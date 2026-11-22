"""Tests for Astal (USA) (3S) disc image verification."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from verify_disc import main, parse_cue_tracks, verify_cue


class VerifyDiscTests(unittest.TestCase):
    def _make_cue(self, folder, t1_bytes, t2_bytes, write_t2=True):
        t1 = Path(folder) / 'track1.bin'
        t2 = Path(folder) / 'track2.bin'
        t1.write_bytes(t1_bytes)
        if write_t2:
            t2.write_bytes(t2_bytes)
        cue = Path(folder) / 'Astal (USA) (3S).cue'
        cue.write_text(
            'FILE "track1.bin" BINARY\n'
            '  TRACK 01 MODE1/2352\n'
            'FILE "track2.bin" BINARY\n'
            '  TRACK 02 AUDIO\n'
        )
        return cue

    def test_valid_3s_and_pressing_distinction(self):
        with tempfile.TemporaryDirectory() as folder:
            t1 = b'astal-track-1'
            t2 = b'astal-track-2-3s'
            expected = (hashlib.sha256(t1).hexdigest(), hashlib.sha256(t2).hexdigest())
            cue = self._make_cue(folder, t1, t2)
            self.assertEqual(len(parse_cue_tracks(cue)), 2)

            ok = verify_cue(cue, expected_tracks=expected)
            self.assertTrue(ok['ok'])

            # Same Track 1, different Track 2 (simulating 1S/2S)
            (Path(folder) / 'track2.bin').write_bytes(b'astal-track-2-1s')
            bad_t2 = verify_cue(cue, expected_tracks=expected)
            self.assertFalse(bad_t2['ok'])
            self.assertIn('Track 2', bad_t2['reason'])

            # Wrong Track 1
            (Path(folder) / 'track1.bin').write_bytes(b'other-game')
            bad_t1 = verify_cue(cue, expected_tracks=expected)
            self.assertFalse(bad_t1['ok'])
            self.assertEqual(main([str(cue)]), 1)

    def test_missing_track_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            cue = self._make_cue(folder, b't1', b't2', write_t2=False)
            res = verify_cue(cue, expected_tracks=('a', 'b'))
            self.assertFalse(res['ok'])
            self.assertIn('Missing Track 2', res['reason'])


if __name__ == '__main__':
    unittest.main()
