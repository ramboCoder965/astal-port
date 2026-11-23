"""Tests for CI movie suite discovery and configuration."""
from pathlib import Path
import unittest

from ci_check import CORE_MOVIES, FULL_EXTRA_MOVIES, discover_movies


class CiCheckTests(unittest.TestCase):
    def test_discover_core_movies_exist(self):
        root = Path(__file__).resolve().parent.parent
        movies = discover_movies(root, 'core')
        self.assertEqual(len(movies), len(CORE_MOVIES))
        for path, frames, test_writes in movies:
            self.assertTrue(path.is_file(), f'Missing movie: {path}')
            self.assertGreater(frames, 0)
            self.assertIsInstance(test_writes, tuple)

    def test_discover_full_movies_include_scenes_play(self):
        root = Path(__file__).resolve().parent.parent
        movies = discover_movies(root, 'full')
        self.assertGreaterEqual(len(movies), len(CORE_MOVIES) + len(FULL_EXTRA_MOVIES) + 15)
        stems = {path.stem for path, _, _ in movies}
        self.assertIn('r12', stems)
        self.assertIn('r64', stems)
        for path, frames, test_writes in movies:
            self.assertTrue(path.is_file(), f'Missing movie: {path}')
            self.assertGreater(frames, 0)
            self.assertIsInstance(test_writes, tuple)


if __name__ == '__main__':
    unittest.main()
