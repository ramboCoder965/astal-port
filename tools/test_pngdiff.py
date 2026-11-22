"""Tests for pixel-exact PNG comparison tool."""
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from pngdiff import compare_images, main


class PngDiffTests(unittest.TestCase):
    def test_exact_match(self):
        with tempfile.TemporaryDirectory() as folder:
            p1 = Path(folder) / 'a.png'
            p2 = Path(folder) / 'b.png'
            img = Image.new('RGBA', (8, 6), (10, 20, 30, 255))
            img.save(p1)
            img.save(p2)
            res = compare_images(p1, p2)
            self.assertTrue(res['exact_match'])
            self.assertFalse(res['size_mismatch'])
            self.assertEqual(res['diff_pixels'], 0)
            self.assertEqual(res['max_channel_delta'], 0)
            self.assertIsNone(res['bbox'])
            self.assertEqual(main([str(p1), str(p2)]), 0)

    def test_pixel_diff_and_visualization(self):
        with tempfile.TemporaryDirectory() as folder:
            p1 = Path(folder) / 'a.png'
            p2 = Path(folder) / 'b.png'
            diff_out = Path(folder) / 'diff.png'
            img1 = Image.new('RGBA', (8, 6), (10, 20, 30, 255))
            img2 = img1.copy()
            img2.putpixel((2, 1), (10, 25, 30, 255))
            img2.putpixel((5, 4), (110, 20, 30, 255))
            img1.save(p1)
            img2.save(p2)

            res = compare_images(p1, p2, diff_out=diff_out)
            self.assertFalse(res['exact_match'])
            self.assertFalse(res['size_mismatch'])
            self.assertEqual(res['diff_pixels'], 2)
            self.assertEqual(res['max_channel_delta'], 100)
            self.assertEqual(res['bbox'], [2, 1, 5, 4])
            self.assertTrue(diff_out.exists())
            with Image.open(diff_out) as d_img:
                self.assertEqual(d_img.size, (8, 6))
            self.assertEqual(main([str(p1), str(p2)]), 1)

    def test_size_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            p1 = Path(folder) / 'a.png'
            p2 = Path(folder) / 'b.png'
            Image.new('RGBA', (8, 6), (0, 0, 0, 255)).save(p1)
            Image.new('RGBA', (16, 6), (0, 0, 0, 255)).save(p2)
            res = compare_images(p1, p2)
            self.assertFalse(res['exact_match'])
            self.assertTrue(res['size_mismatch'])
            self.assertEqual(res['reference_size'], [8, 6])
            self.assertEqual(res['candidate_size'], [16, 6])
            self.assertEqual(main([str(p1), str(p2)]), 1)


if __name__ == '__main__':
    unittest.main()
