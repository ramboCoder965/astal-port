"""Prevent incomplete runs or silent interpreter fallback from passing coverage checks."""
from pathlib import Path
import tempfile
import unittest

from check_coverage import (check_test_writes, collect_warnings, compare, infer_shot_every,
                            parse_test_writes, read_hashes, read_stats)


def statistics(recompiled=100, interpreted=0, single=0, lifted=0):
    return (f'block runs: recompiled {recompiled} (100.00%), interpreted {interpreted} (0.00%), '
            f'single-stepped {single}, lifted routines run {lifted} times\n(audit: none went unnoticed)\n')


class CoverageChecks(unittest.TestCase):
    def test_writes_are_bounded_ordered_and_canonical(self):
        self.assertEqual(parse_test_writes(['637:060dbb82:4', '0:06000000:abcd'], 1800),
                         ['0:06000000:ABCD', '637:060DBB82:0004'])
        for entry in ('-1:06000000:0', '1800:06000000:0', '0:06000001:0', '0:06100000:0',
                      '0:05ffffff:0', '0:06000000:10000', '0:06000000:0:extra', '0:606000000:0'):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                parse_test_writes([entry], 1800)

    def test_requested_writes_must_have_executed(self):
        expected = ['637:060DBB82:0004']
        check_test_writes('test write 637 060DBB82 0004\n', expected)
        check_test_writes('', [])
        for log in ('', 'test write 638 060DBB82 0004\n', 'test write 637 060DBB82 0005\n',
                    'test write 637 060DBB82 0004\ntest write 637 060DBB82 0004\n'):
            with self.subTest(log=log), self.assertRaises(RuntimeError):
                check_test_writes(log, expected)

    def test_fallback_and_empty_execution_fail(self):
        for log in (statistics(interpreted=1), statistics(recompiled=0), statistics(single=1),
                    statistics(lifted=1), ''):
            with self.subTest(log=log), self.assertRaises(RuntimeError):
                read_stats(log, translated=True)

    def test_interpreter_control_is_checked(self):
        self.assertEqual(read_stats(statistics(0, 100), translated=False)['interpreted'], 100)
        with self.assertRaises(RuntimeError):
            read_stats(statistics(), translated=False)

    def test_runtime_exceptions_and_stale_code_fail(self):
        for message in ('stopped by an exception', 'BIOS service at', "doesn't match this runtime",
                        'AUDIT: changes went unnoticed'):
            with self.subTest(message=message), self.assertRaises(RuntimeError):
                read_stats(statistics() + message, translated=True)

    def test_missing_code_audit_fails(self):
        with self.assertRaises(RuntimeError):
            read_stats(statistics().replace('(audit: none went unnoticed)', ''), translated=True)

    def test_hashes_require_complete_ordered_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'hashes.txt'
            path.write_bytes(b'1 0123456789abcdef\r\n2 fedcba9876543210\r\n')
            self.assertEqual(len(read_hashes(path, 2)), 2)
            for text in ('1 0123456789abcdef\n', '1 0123456789abcdef\n1 0123456789abcdef\n',
                         '1 not-a-hash\n2 fedcba9876543210\n'):
                path.write_text(text)
                with self.subTest(text=text), self.assertRaises(RuntimeError):
                    read_hashes(path, 2)

    def test_state_or_pixel_mismatch_fails(self):
        baseline = {'hashes': ['1 0123456789abcdef'], 'pictures': {'frame.png': [320, 224, 'aaa']}}
        compare(baseline, dict(baseline, name='same'))
        for change in ({'hashes': ['1 fedcba9876543210']}, {'pictures': {'frame.png': [320, 224, 'bbb']}}):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                compare(baseline, dict(baseline, name='changed', **change))

    def test_collect_warnings_captures_runtime_and_cpu_messages(self):
        log = '\n'.join([
            'video: 3600 frames, the VDP1 drew 3318 times',
            'CD drive: unknown command 0x99',
            'video: composition (colour calculation): 10 lines drawn without something they ask for',
            'video: RBG0: 5 lines drawn without something they ask for',
            'video: NBG0: 3 lines drawn without something they ask for',
            'sound CPU: instruction 4E75 is not one this interpreter runs',
            'master CPU: illegal instruction 0000 at 060B0000',
            'satrecomp: the CD drive did not get ready',
        ])
        self.assertEqual(len(collect_warnings(log)), 7)

    def test_infer_shot_every_reads_first_frame_number(self):
        self.assertEqual(infer_shot_every({'frame-001200.png': [], 'frame-000600.png': []}), 600)
        self.assertEqual(infer_shot_every({'frame-000400.png': []}), 400)
        self.assertIsNone(infer_shot_every({}))


if __name__ == '__main__':
    unittest.main()
