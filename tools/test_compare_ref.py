#!/usr/bin/env python3
"""Unit tests for tools/compare_ref.py."""
import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

import numpy as np
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_ref


class CompareRefTests(unittest.TestCase):
    def test_align_image_selects_best_and_computes_bias(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            ref = np.full((16, 16, 3), 100, dtype=np.uint8)
            c_far = np.full((16, 16, 3), 160, dtype=np.uint8)
            c_near = np.full((16, 16, 3), 104, dtype=np.uint8)
            Image.fromarray(ref, 'RGB').save(d / 'ref.png')
            Image.fromarray(c_far, 'RGB').save(d / 'far.png')
            Image.fromarray(c_near, 'RGB').save(d / 'near.png')

            res = compare_ref.align_image(
                d / 'ref.png', [d / 'far.png', d / 'near.png'], diff_out=d / 'diff.png'
            )
            self.assertEqual(res['candidate'], str(d / 'near.png'))
            self.assertEqual(res['mad'], 4.0)
            self.assertEqual(res['max_delta'], 4)
            self.assertEqual(res['mean_bias_rgb'], [4.0, 4.0, 4.0])
            self.assertEqual(res['pct_within_8'], 100.0)
            self.assertTrue((d / 'diff.png').exists())

    def test_align_audio_finds_lag_and_envelope_correlation(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            rate = 1000
            # Candidate: 0.2s silence, then 0.8s burst
            cand = []
            for i in range(1000):
                amp = int(8000 * math.sin(2 * math.pi * 50 * i / rate) * (0.2 + 0.8 * (i / 1000.0))) if i >= 200 else 0
                cand.extend((amp, amp))
            # Reference: 1.0s silence, then same 0.8s burst (lag = +0.8s = +800 frames)
            ref = [0] * (1000 * 2) + cand[200 * 2:] + [0] * (200 * 2)

            cand_pcm = d / 'cand.pcm'
            cand_pcm.write_bytes(struct.pack(f'<{len(cand)}h', *cand))

            ref_wav = d / 'ref.wav'
            with wave.open(str(ref_wav), 'wb') as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(rate)
                wf.writeframes(struct.pack(f'<{len(ref)}h', *ref))

            res = compare_ref.align_audio(ref_wav, cand_pcm, cand_rate=rate, window_ms=20)
            self.assertGreater(res['envelope_corr'], 0.99)
            self.assertAlmostEqual(res['lag_seconds'], 0.8, delta=0.05)
            self.assertAlmostEqual(res['rms_ratio'], 1.0, delta=0.02)

    def test_align_audio_handles_partial_tail_overlap(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            rate = 1000
            # Candidate: 0.2s silence, then 3.0s modulated signal
            cand = []
            for i in range(3200):
                if i < 200:
                    amp = 0
                else:
                    t = (i - 200) / rate
                    amp = int(9000 * math.sin(2 * math.pi * 60 * t) * (0.3 + 0.7 * (t / 3.0)))
                cand.extend((amp, amp))
            # Reference: 2.0s silence, then only the first 1.5s of candidate's active signal (lag = +1.8s)
            ref = [0] * (2000 * 2) + cand[200 * 2:1700 * 2]

            cand_pcm = d / 'cand.pcm'
            cand_pcm.write_bytes(struct.pack(f'<{len(cand)}h', *cand))

            ref_wav = d / 'ref.wav'
            with wave.open(str(ref_wav), 'wb') as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(rate)
                wf.writeframes(struct.pack(f'<{len(ref)}h', *ref))

            res = compare_ref.align_audio(ref_wav, cand_pcm, cand_rate=rate, window_ms=20)
            self.assertGreater(res['envelope_corr'], 0.99)
            self.assertAlmostEqual(res['lag_seconds'], 1.8, delta=0.05)


if __name__ == '__main__':
    unittest.main()
