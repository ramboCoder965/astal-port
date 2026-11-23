"""Tests for Direct3D 11 parity suite case definitions."""
from pathlib import Path
import unittest

from check_d3d11_parity import D3D11_CASES


class CheckD3D11ParityTests(unittest.TestCase):
    def test_all_d3d11_cases_reference_existing_movies(self):
        root = Path(__file__).resolve().parent.parent
        names = set()
        for name, movie_rel, frames, test_writes, shot_every, out_size, scale, wide in D3D11_CASES:
            self.assertNotIn(name, names)
            names.add(name)
            self.assertTrue((root / movie_rel).is_file(), f'Missing movie: {movie_rel}')
            self.assertGreater(frames, 0)
            self.assertGreater(shot_every, 0)
            self.assertEqual(frames % shot_every, 0)
            self.assertIn('x', out_size)
            self.assertGreaterEqual(scale, 1)
            self.assertIsInstance(test_writes, tuple)
            self.assertIsInstance(wide, bool)


if __name__ == '__main__':
    unittest.main()
