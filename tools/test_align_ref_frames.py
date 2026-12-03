#!/usr/bin/env python3
"""Unit tests for tools/align_ref_frames.py and tools/identify_overlays.py."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import align_ref_frames as arf
import identify_overlays as ido


def _frame(seed, shape=(224, 320, 3)):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 255, size=shape, dtype=np.uint8)


class AlignRefFramesTests(unittest.TestCase):
    def test_diff_summary_reports_bbox_and_exact_percent(self):
        ref = np.zeros((224, 320, 3), dtype=np.int16)
        cand = ref.copy()
        cand[10, 20] = [4, 0, 0]
        cand[12, 30] = [0, 9, 0]
        s = arf.diff_summary(ref, cand)
        self.assertEqual(s['diff_pixels'], 2)
        self.assertEqual(s['bbox'], [20, 10, 30, 12])
        self.assertEqual(s['max_delta'], 9)
        self.assertEqual(s['rows_with_diffs'], 2)
        self.assertLess(s['pct_exact'], 100.0)

    def test_align_tracks_drift_and_skips_flat_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref_dir = Path(tmp) / 'ref'
            cand_dir = Path(tmp) / 'cand'
            (ref_dir / 'frames').mkdir(parents=True)
            cand_dir.mkdir()
            # Black reference at sec 20 (flat: must not anchor), real frames at sec 22 and 24.
            Image.fromarray(np.zeros((224, 320, 3), dtype=np.uint8)).save(ref_dir / 'frames' / 'sec-020.png')
            targets = {22: 650, 24: 770}
            for sec, frame in targets.items():
                Image.fromarray(_frame(sec)).save(ref_dir / 'frames' / f'sec-{sec:03d}.png')
            for f in range(400, 820):
                if f in targets.values():
                    sec = [s for s, fr in targets.items() if fr == f][0]
                    img = _frame(sec)
                elif f < 450:
                    img = np.zeros((224, 320, 3), dtype=np.uint8)
                else:
                    img = _frame(1000 + f)
                Image.fromarray(img).save(cand_dir / f'f-{f:06d}.png')
            # The flat black second matches black frames near 440; it must not become the anchor,
            # otherwise sec 22 would be predicted near 560 and missed with a 30-frame window.
            res = arf.align(ref_dir, cand_dir, [20, 22, 24], first_guess=440, window=30, first_window=20)
            self.assertEqual(res[0]['pct_exact'], 100.0)
            self.assertIn('error', arf.align(ref_dir, cand_dir, [22], first_guess=900, window=30, first_window=5)[0])
            res = arf.align(ref_dir, cand_dir, [22, 24], first_guess=640, window=30, first_window=20)
            self.assertEqual(res[0]['astal_frame'], 650)
            self.assertEqual(res[1]['astal_frame'], 770)
            self.assertEqual(res[1]['pct_exact'], 100.0)


class IdentifyOverlaysTests(unittest.TestCase):
    def test_unique_spans_and_identify(self):
        rng = np.random.default_rng(7)
        shared = rng.integers(0, 255, 256, dtype=np.uint8).tobytes()
        a = shared + rng.integers(0, 255, 512, dtype=np.uint8).tobytes()
        b = shared + rng.integers(0, 255, 512, dtype=np.uint8).tobytes()
        programs = {'A': a, 'B': b}
        spans = ido.unique_spans(programs)
        self.assertEqual(len(spans['A']), 3)
        self.assertTrue(all(off >= 256 for off in spans['A']))
        snap = bytearray(ido.RAM)
        snap[ido.LOAD:ido.LOAD + len(b)] = b
        self.assertEqual(ido.identify(bytes(snap), programs, spans), ['B'])


if __name__ == '__main__':
    unittest.main()
