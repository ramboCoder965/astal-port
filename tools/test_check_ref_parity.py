#!/usr/bin/env python3
"""Unit tests for tools/check_ref_parity.py."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_ref_parity as rp


class CheckRefParityTests(unittest.TestCase):
    def test_select_cases_and_catalog_counts(self):
        self.assertEqual(len(rp.CASES), 18)
        self.assertEqual(sum(len(c.checkpoints) for c in rp.CASES), 75)
        core = rp.select_cases('core', [])
        self.assertEqual([c.name for c in core], ['apt', 'bpt', 'r11', 'r12', 'r22', 'r31', 'r64'])
        extended = rp.select_cases('extended', [])
        self.assertEqual(len(extended), 18)
        picked = rp.select_cases('core', ['r13', 'r53'])
        self.assertEqual([c.name for c in picked], ['r13', 'r53'])
        with self.assertRaises(ValueError):
            rp.select_cases('core', ['not-a-stage'])

    def test_evaluate_log_rejects_warnings_and_missing_test_writes(self):
        clean_log = (
            'test write 225 060B028A 0009\n'
            'test write 225 060B028E 0009\n'
            'video: 860 frames\n'
        )
        self.assertEqual(
            rp.evaluate_log(clean_log, ['225:060B028A:0009', '225:060B028E:0009']),
            [],
        )
        warn_log = 'video: composition (colour calculation): 224 lines\n' + clean_log
        errs = rp.evaluate_log(warn_log, ['225:060B028A:0009', '225:060B028E:0009'])
        self.assertTrue(any('runtime warnings' in e for e in errs))
        errs_tw = rp.evaluate_log(clean_log, ['225:060B028A:0009', '225:060B02A8:E206'])
        self.assertTrue(any('Test writes' in e for e in errs_tw))

    def test_evaluate_checkpoints_validates_metadata_sha_and_tolerances(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            ref_dir = d / 'ref'
            cand_dir = d / 'cand'
            ref_dir.mkdir()
            cand_dir.mkdir()

            ref_frames = ref_dir / 'frames'
            ref_frames.mkdir()
            ref_arr = np.full((224, 320, 3), 90, dtype=np.uint8)
            Image.fromarray(ref_arr, 'RGB').save(ref_frames / 'sec-024.png')
            Image.fromarray(ref_arr, 'RGB').save(cand_dir / 'f-000708.png')
            ref_sha = rp.png_rgba_sha256(ref_frames / 'sec-024.png')

            (ref_dir / 'capture.json').write_text(json.dumps({
                'codec': 'cscd',
                'video_stream': {'width': 682, 'height': 448},
                'extracted_frames': 29,
                'mov_deleted': True,
            }))

            cp = rp.RefCheckpoint(24, 708, ref_sha)
            case = rp.RefStageCase(
                name='r12',
                ref_dir=str(ref_dir),
                movie='m.txt',
                frames=860,
                test_writes=(),
                checkpoints=(cp,),
                max_mad=0.0,
                min_pct_exact=100.0,
                min_pct_within_8=100.0,
            )
            res, errs = rp.evaluate_checkpoints(case, ref_dir, cand_dir)
            self.assertEqual(errs, [])
            self.assertEqual(len(res), 1)
            self.assertEqual(res[0]['pct_exact'], 100.0)
            self.assertEqual(res[0]['mad'], 0.0)
            self.assertEqual(res[0]['cand_rgba_sha256'], ref_sha)

            # Tolerance failure + diff image emission
            bad_arr = ref_arr.copy()
            bad_arr[0:20, 0:20, :] = 150
            Image.fromarray(bad_arr, 'RGB').save(cand_dir / 'f-000708.png')
            _, errs_bad = rp.evaluate_checkpoints(case, ref_dir, cand_dir, diff_dir=d / 'diff')
            self.assertTrue(any('MAD' in e for e in errs_bad))
            self.assertTrue(any('pct_exact' in e for e in errs_bad))
            self.assertTrue((d / 'diff' / 'diff-sec-024-f-000708.png').exists())

            # SHA-256 mismatch detection
            Image.fromarray(ref_arr, 'RGB').save(cand_dir / 'f-000708.png')
            bad_cp = rp.RefCheckpoint(24, 708, '0' * 64)
            bad_case = rp.RefStageCase(
                name='r12',
                ref_dir=str(ref_dir),
                movie='m.txt',
                frames=860,
                test_writes=(),
                checkpoints=(bad_cp,),
                max_mad=0.0,
                min_pct_exact=100.0,
                min_pct_within_8=100.0,
            )
            _, errs_sha = rp.evaluate_checkpoints(bad_case, ref_dir, cand_dir)
            self.assertTrue(any('SHA-256 mismatch' in e for e in errs_sha))


if __name__ == '__main__':
    unittest.main()
