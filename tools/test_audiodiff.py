"""Tests for 16-bit PCM audio comparison tool."""
import array
from pathlib import Path
import tempfile
import unittest
import wave

from audiodiff import compare_audio, main


def write_wav(path, samples, rate=44100, channels=2):
    arr = array.array('h', samples)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(arr.tobytes())


class AudioDiffTests(unittest.TestCase):
    def test_exact_wav_and_raw_pcm_match(self):
        with tempfile.TemporaryDirectory() as folder:
            w = Path(folder) / 'ref.wav'
            p = Path(folder) / 'cand.pcm'
            samples = [0, 0, 1000, -1000, 2000, -2000]
            write_wav(w, samples)
            p.write_bytes(array.array('h', samples).tobytes())
            res = compare_audio(w, p)
            self.assertTrue(res['exact_match'])
            self.assertEqual(res['max_sample_delta'], 0)
            self.assertEqual(res['correlation'], 1.0)
            self.assertEqual(res['reference']['first_nonzero_frame'], 1)
            self.assertEqual(main([str(w), str(p)]), 0)

    def test_diff_and_silence(self):
        with tempfile.TemporaryDirectory() as folder:
            w1 = Path(folder) / 'a.wav'
            w2 = Path(folder) / 'b.wav'
            write_wav(w1, [0, 0, 0, 0])
            write_wav(w2, [0, 0, 500, -500])
            res = compare_audio(w1, w2)
            self.assertFalse(res['exact_match'])
            self.assertEqual(res['max_sample_delta'], 500)
            self.assertIsNone(res['correlation'])
            self.assertEqual(main([str(w1), str(w2)]), 1)
            self.assertEqual(main(['--stats-only', str(w1), str(w2)]), 0)


if __name__ == '__main__':
    unittest.main()
