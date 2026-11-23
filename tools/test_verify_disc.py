"""Tests for Astal (USA) (1S / 2S / 3S) disc image verification (.cue and .zip)."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile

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

    def test_valid_1s_2s_3s_and_zip_verification(self):
        with tempfile.TemporaryDirectory() as folder:
            t1 = b'astal-track-1'
            t2_1s = b'astal-track-2-1s'
            t2_2s = b'astal-track-2-2s'
            t2_3s = b'astal-track-2-3s'
            h1 = hashlib.sha256(t1).hexdigest()
            pressings = {
                '1S': (h1, hashlib.sha256(t2_1s).hexdigest()),
                '2S': (h1, hashlib.sha256(t2_2s).hexdigest()),
                '3S': (h1, hashlib.sha256(t2_3s).hexdigest()),
            }

            cue = self._make_cue(folder, t1, t2_3s)
            self.assertEqual(len(parse_cue_tracks(cue)), 2)
            ok3 = verify_cue(cue, pressings=pressings)
            self.assertTrue(ok3['ok'])
            self.assertEqual(ok3['pressing'], '3S')

            (Path(folder) / 'track2.bin').write_bytes(t2_1s)
            ok1 = verify_cue(cue, pressings=pressings)
            self.assertTrue(ok1['ok'])
            self.assertEqual(ok1['pressing'], '1S')

            # ZIP archive for 2S
            zp = Path(folder) / 'Astal (USA) (2S).zip'
            with zipfile.ZipFile(zp, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr('Astal (USA) (2S).cue', 'FILE "t1.bin" BINARY\nFILE "t2.bin" BINARY\n')
                zf.writestr('t1.bin', t1)
                zf.writestr('t2.bin', t2_2s)
            ok2 = verify_cue(zp, pressings=pressings)
            self.assertTrue(ok2['ok'])
            self.assertEqual(ok2['pressing'], '2S')

            # Unknown Track 2 rejected
            (Path(folder) / 'track2.bin').write_bytes(b'unknown-track-2')
            bad_t2 = verify_cue(cue, pressings=pressings)
            self.assertFalse(bad_t2['ok'])
            self.assertIn('Track 2', bad_t2['reason'])

            # Wrong Track 1 rejected
            (Path(folder) / 'track1.bin').write_bytes(b'other-game')
            bad_t1 = verify_cue(cue, pressings=pressings)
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
