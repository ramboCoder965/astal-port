"""Synthetic checks: no proprietary media required."""
import tempfile
import unittest
from pathlib import Path
from survey_discs import Disc, SYNC, dual, record_fields


class SurveyTests(unittest.TestCase):
    def test_payload_across_raw_sectors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'disc.bin'
            path.write_bytes(b''.join(SYNC + bytes((0, 2, n, 1)) + bytes((n,)) * 2048 + b'\0' * 288 for n in (0, 1)))
            disc = Disc(path)
            try:
                self.assertEqual(disc.read(0, 2050), b'\0' * 2048 + b'\1' * 2)
                self.assertEqual(disc.read(1, 2048), b'\1' * 2048)
                for lba, size in [(-1, 1), (0, -1), (2, 1), (1, 2049)]:
                    with self.assertRaises(ValueError):
                        disc.read(lba, size)
            finally:
                disc.close()

    def test_reject_bad_raw_sector(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.bin'
            path.write_bytes(b'\0' * 2352)
            disc = Disc(path)
            try:
                with self.assertRaises(ValueError):
                    disc.read(0, 1)
            finally:
                disc.close()
            path.write_bytes(b'\0')
            with self.assertRaises(ValueError):
                Disc(path)

    def test_endian_mismatch(self):
        self.assertEqual(dual(b'\x01\x00\x00\x01', 0, 2), 1)
        with self.assertRaises(ValueError):
            dual(b'\x01\x00\x00\x02', 0, 2)

    def test_reject_truncated_record(self):
        with self.assertRaises(ValueError):
            record_fields(b'\x22' + b'\0' * 20)
        record = bytearray(34)
        record[0] = 34
        record[32] = 2
        with self.assertRaises(ValueError):
            record_fields(record)


if __name__ == '__main__':
    unittest.main()
