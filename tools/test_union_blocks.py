"""Verify block database unioning preserves distinct byte versions and rejects malformed records."""
from pathlib import Path
import tempfile
import unittest

from union_blocks import load_records, union_databases


class UnionBlocksTests(unittest.TestCase):
    def test_preserves_distinct_versions_and_deduplicates_exact_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = root / 'base.txt'
            extra = root / 'extra.txt'
            out = root / 'out.txt'
            base.write_text('# header\n06002000 0009000b\n06002004 e001\n')
            extra.write_text('# header\n06002000 0009000B\n06002000 0009e002\n06002008 000b\n')
            stats = union_databases(base, [extra], out)
            self.assertEqual(stats, {
                'base_records': 2,
                'total_records': 4,
                'added_records': 2,
                'unique_addresses': 3,
                'multi_version_addresses': 1,
            })
            lines = out.read_text().splitlines()
            self.assertEqual(lines, [
                '# satrecomp block database: address, code bytes',
                '06002000 0009000B',
                '06002000 0009E002',
                '06002004 E001',
                '06002008 000B',
            ])

    def test_rejects_malformed_or_odd_length_records(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / 'bad.txt'
            for content in ('06002000 123\n', 'notanaddr 0009\n', '06002000\n'):
                bad.write_text(content)
                with self.subTest(content=content), self.assertRaises(ValueError):
                    load_records([bad])


if __name__ == '__main__':
    unittest.main()
