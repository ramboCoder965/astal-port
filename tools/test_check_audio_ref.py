#!/usr/bin/env python3
"""Unit tests for tools/check_audio_ref.py (synthetic signals; no disc, emulator or game data)."""
from pathlib import Path
import sys
import tempfile
import unittest
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_audio_ref as car
from check_ref_parity import RefCheckpoint, RefStageCase

RATE = car.RATE
GAIN = 10 ** (car.DEFAULT_MIXER_DB / 20)


def _music(seconds, seed):
    """Non-periodic 'music': filtered noise under a slow random envelope, stereo, about -20 dBFS."""
    rng = np.random.default_rng(seed)
    n = int(seconds * RATE)
    x = rng.standard_normal(n)
    y = np.convolve(x, np.ones(8) / 8, mode='same')
    env = np.interp(np.arange(n), np.linspace(0, n, int(seconds * 4) + 2), rng.uniform(0.3, 1.0, int(seconds * 4) + 2))
    mono = 0.12 * y * env
    return np.stack([mono, 0.9 * mono], axis=1)


def _sfx(seconds, seed, every=1.5, burst=0.05):
    rng = np.random.default_rng(seed)
    n = int(seconds * RATE)
    out = np.zeros((n, 2))
    for start in np.arange(0.3, seconds - burst, every):
        s = int(start * RATE)
        b = rng.standard_normal(int(burst * RATE)) * 0.2
        out[s:s + len(b), 0] += b
        out[s:s + len(b), 1] += b
    return out


def _place(total_s, signal, at_s):
    out = np.zeros((int(total_s * RATE), 2))
    s = int(round(at_s * RATE))
    out[s:s + len(signal)] = signal[:len(out) - s]
    return out


class AnalyzeTests(unittest.TestCase):
    def setUp(self):
        self.scene = _music(6.0, 1)
        bios = _music(3.0, 2) * 0.5
        # Reference: BIOS, then the scene starting at 4.0 s; candidate: 1 s of silence, then the scene (louder)
        self.ref = _place(12.0, bios, 0.0) + _place(12.0, self.scene, 4.0)
        self.cand = _place(8.0, self.scene * GAIN, 1.0)
        self.lag = 3.0

    def test_identical_scene_with_mixer_gain_passes_at_exact_lag(self):
        res = car.analyze(self.ref, self.cand, expected_lag_s=self.lag + 0.02, samples_per_frame=737.8)
        self.assertEqual(res['failures'], [])
        self.assertEqual(res['lag_frames'], int(self.lag * RATE))
        self.assertGreater(res['sample_corr'], 0.9999)
        self.assertAlmostEqual(res['rms_ratio_db'], car.DEFAULT_MIXER_DB, places=2)
        self.assertEqual(res['local_match_fraction'], 1.0)
        self.assertLess(res['short_term_db_p95'], 0.01)
        self.assertEqual(res['cand_clipped_samples'], 0)
        self.assertAlmostEqual(res['cand_balance_db'], res['ref_balance_db'], places=3)
        self.assertEqual(res['offset_components'], [])

    def test_lag_far_from_video_and_level_errors_are_reported(self):
        res = car.analyze(self.ref, self.cand / GAIN * 10 ** (-3 / 20), expected_lag_s=self.lag - 0.2,
                          search_s=0.5)
        keys = {k for k, _ in res['failures']}
        self.assertIn('lag', keys)
        self.assertIn('level', keys)
        self.assertAlmostEqual(res['lag_seconds'], self.lag, places=4)

    def test_dropout_and_zero_gap_detected(self):
        cand = self.cand.copy()
        cand[int(3.0 * RATE):int(3.4 * RATE)] = 0.0
        res = car.analyze(self.ref, cand, expected_lag_s=self.lag)
        keys = {k for k, _ in res['failures']}
        self.assertIn('dropout', keys)
        self.assertIn('zero_gap', keys)
        self.assertGreater(res['dropout_fraction'], 0.05)

    def test_spectral_tilt_detected(self):
        cand = self.cand.copy()
        kernel = np.ones(16) / 16  # strong low-pass
        for ch in range(2):
            cand[:, ch] = np.convolve(cand[:, ch], kernel, mode='same')
        cand *= car._rms(self.cand) / car._rms(cand)
        res = car.analyze(self.ref, cand, expected_lag_s=self.lag)
        self.assertIn('spectrum', {k for k, _ in res['failures']})
        self.assertGreater(res['max_band_dev_db'], 3.0)

    def test_clipping_detected(self):
        cand = np.clip(self.cand * 8, -1.0, 32767 / 32768.0)
        res = car.analyze(self.ref, cand, expected_lag_s=self.lag)
        self.assertGreater(res['cand_clipped_samples'], 0)
        self.assertIn('clipping', {k for k, _ in res['failures']})

    def test_music_offset_from_picture_is_found_as_component(self):
        music, sfx = _music(6.0, 3), _sfx(6.0, 4)
        # Reference: effects at the picture's lag (3.0 s), music 0.3 s later; candidate: both together
        ref = _place(12.0, sfx, 4.0) + _place(12.0, music, 4.3)
        cand = _place(8.0, (sfx + music) * GAIN, 1.0)
        res = car.analyze(ref, cand, expected_lag_s=self.lag, samples_per_frame=737.8)
        keys = {k for k, _ in res['failures']}
        # Whichever part the global lag locks to, the other sits 0.3 s away from the picture
        self.assertIn('component_offset', keys)
        offsets = {round(c['offset_s'], 2) for c in res['offset_components']}
        self.assertEqual(offsets, {0.3})


class HelperTests(unittest.TestCase):
    def test_find_lag_respects_window(self):
        x = _music(3.0, 5)[:, 0]
        ref = np.concatenate([np.zeros(1000), x, np.zeros(500)])
        lag, peak = car.find_lag(ref, x, lo=900, hi=1100, min_overlap=RATE)
        self.assertEqual(lag, 1000)
        self.assertGreater(peak, 0.9999)

    def test_video_lag_is_median_of_checkpoints(self):
        case = RefStageCase(name='x', ref_dir='', movie='', frames=900, test_writes=(),
                            checkpoints=(RefCheckpoint(22, 637, ''), RefCheckpoint(23, 696, ''),
                                         RefCheckpoint(24, 756, ''), RefCheckpoint(25, 776, '')),
                            max_mad=0.0, min_pct_exact=100.0, min_pct_within_8=100.0)
        spf = 735.0
        expected = np.median([(s - 0.5) - f * spf / RATE for s, f in ((22, 637), (23, 696), (24, 756), (25, 776))])
        self.assertAlmostEqual(car.video_lag_seconds(case, spf), expected, places=9)
        # The held picture (25 -> 776) does not pull the estimate
        self.assertLess(abs(car.video_lag_seconds(case, spf) - (21.5 - 637 * spf / RATE)), 0.02)

    def test_apply_known_splits_failures(self):
        failures = [('lag', 'lag off'), ('level', 'too quiet')]
        known = {'s': (frozenset({'lag'}), 'seek')}
        errors, excused = car.apply_known('s', failures, known)
        self.assertEqual(errors, ['too quiet'])
        self.assertEqual(excused, ['lag off [known: seek]'])
        errors, excused = car.apply_known('other', failures, known)
        self.assertEqual(len(errors), 2)
        self.assertEqual(excused, [])

    def test_known_deviations_never_hide_level_spectrum_or_clipping(self):
        for checks, _ in car.KNOWN_DEVIATIONS.values():
            self.assertFalse(checks & {'level', 'spectrum', 'clipping', 'warnings', 'sample_floor'})

    def test_tables_name_real_cases(self):
        names = {c.name for c in car.CASES}
        self.assertTrue(set(car.KNOWN_DEVIATIONS) <= names)
        self.assertTrue(set(car.LOCAL_MATCH_FLOORS) <= names)

    def test_parse_music_log(self):
        log = 'video: 10 frames\nmusic: track 2-2 mode 0F (asked from 06012345)\n'
        self.assertEqual(car.parse_music_log(log), [('2', '2', '0F')])

    def test_load_wav_and_pcm(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            data = np.array([[100, -100], [200, -200]], dtype='<i2')
            (d / 'a.pcm').write_bytes(data.tobytes())
            with wave.open(str(d / 'a.wav'), 'wb') as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(RATE)
                wf.writeframes(data.tobytes())
            pcm = car.load_pcm(d / 'a.pcm')
            wav, rate = car.load_wav(d / 'a.wav')
            self.assertEqual(rate, RATE)
            np.testing.assert_array_equal(pcm, wav)
            self.assertAlmostEqual(pcm[1, 1], -200 / 32768.0)


if __name__ == '__main__':
    unittest.main()
