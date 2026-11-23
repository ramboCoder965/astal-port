#!/usr/bin/env python3
"""Unit tests for tools/check_gpu_parity.py."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_gpu_parity as gp


class CheckGpuParityTests(unittest.TestCase):
    def test_select_cases_core_and_named(self):
        core = gp.select_cases('core', [])
        self.assertEqual([c.name for c in core], ['r31', 'r64', 'r12', 'r22'])
        extended = gp.select_cases('extended', [])
        self.assertGreater(len(extended), len(core))
        picked = gp.select_cases('core', ['r64', 'boot'])
        self.assertEqual([c.name for c in picked], ['r64', 'boot'])
        with self.assertRaises(ValueError):
            gp.select_cases('core', ['does-not-exist'])

    def test_evaluate_logs_rejects_gpu_fallback_and_warnings(self):
        clean_sw = 'test write 637 060DBB82 0004\nvideo: 2400 frames\n'
        clean_gpu = 'test write 637 060DBB82 0004\nvideo: 2400 frames\n'
        self.assertEqual(gp.evaluate_logs(clean_sw, clean_gpu, ['637:060DBB82:0004']), [])

        fallback_gpu = 'No GPU renderer (none): drawing in software\n' + clean_gpu
        errs = gp.evaluate_logs(clean_sw, fallback_gpu, ['637:060DBB82:0004'])
        self.assertTrue(any('fell back' in e for e in errs))

        warn_sw = 'video: composition (colour calculation): 152544 lines\n' + clean_sw
        errs = gp.evaluate_logs(warn_sw, clean_gpu, ['637:060DBB82:0004'])
        self.assertTrue(any('runtime warnings' in e for e in errs))

        errs = gp.evaluate_logs(clean_sw, clean_gpu, ['637:060DBB82:0004', '700:060DBB82:0005'])
        self.assertTrue(any('Test writes' in e for e in errs))

    def test_evaluate_checkpoints_thresholds_and_sha_guards(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            sw_dir = d / 'sw'
            gpu_dir = d / 'gpu'
            sw_dir.mkdir()
            gpu_dir.mkdir()

            sw_arr = np.full((224, 320, 3), 80, dtype=np.uint8)
            gpu_ok = np.full((224, 320, 3), 81, dtype=np.uint8)
            gpu_bad = np.full((224, 320, 3), 130, dtype=np.uint8)

            Image.fromarray(sw_arr, 'RGB').save(sw_dir / 'frame-002400.png')
            Image.fromarray(gpu_ok, 'RGB').save(gpu_dir / 'frame-002400.png')
            sw_sha = gp.png_rgba_sha256(sw_dir / 'frame-002400.png')

            case_ok = gp.ParityCase(
                name='ok', movie='m.txt', frames=2400, checkpoints=(2400,),
                max_mad=1.5, min_pct_within_8=95.0,
                expected_sw_sha256={2400: sw_sha},
            )
            res, errs = gp.evaluate_checkpoints(case_ok, sw_dir, gpu_dir)
            self.assertEqual(errs, [])
            self.assertEqual(len(res), 1)
            self.assertEqual(res[0]['mad'], 1.0)

            # Threshold failure (MAD=50.0 > 1.5)
            Image.fromarray(gpu_bad, 'RGB').save(gpu_dir / 'frame-002400.png')
            _, errs_bad = gp.evaluate_checkpoints(case_ok, sw_dir, gpu_dir, diff_dir=d / 'diff')
            self.assertTrue(any('MAD' in e for e in errs_bad))
            self.assertTrue((d / 'diff' / 'diff-002400.png').exists())

            # Forbidden SW SHA-256 failure
            Image.fromarray(gpu_ok, 'RGB').save(gpu_dir / 'frame-002400.png')
            case_forbid = gp.ParityCase(
                name='forbid', movie='m.txt', frames=2400, checkpoints=(2400,),
                max_mad=1.5, min_pct_within_8=95.0,
                forbidden_sw_sha256={2400: sw_sha},
            )
            _, errs_forbid = gp.evaluate_checkpoints(case_forbid, sw_dir, gpu_dir)
            self.assertTrue(any('forbidden' in e for e in errs_forbid))


if __name__ == '__main__':
    unittest.main()
