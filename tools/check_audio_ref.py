#!/usr/bin/env python3
"""Milestone 3 audio reference check: astal SATRECOMP_AUDIO_DUMP vs Mednafen audio.wav, per scene.

For every scene in tools/check_ref_parity.py CASES this runs astal headless and muted with an audio dump,
locates the scene's audio inside the Mednafen capture (which also holds the real BIOS boot), and reports:

  lag         sample-accurate audio lag, checked against the lag implied by the frame-locked video checkpoints
  components  per-0.5 s best lag over +-0.6 s: parts of the mix (e.g. streamed music) that sit at another
              offset from the picture than the rest
  sample      normalised sample correlation at the lag; per-250 ms windows that match sample-for-sample at the
              global lag, and within one frame of local lag (sub-frame event timing differs between emulators)
  envelope    50 ms RMS envelope correlation (20 ms too); 100 ms level differences (median, 95th percentile)
  level       RMS ratio in dB against the constant mixer offset, least-squares gain, residual SNR
  spectrum    octave-band balance with the overall gain removed
  clipping    full-scale samples in each; dropouts / extra sound in 20 ms windows; exact-zero gaps
  stereo      left/right balance; DC

Two different emulators are compared, so equality is not required. A scene passes when the audio is in the
same place relative to the picture, at the same level (within a tolerance of the constant output-stage gain
difference measured between the two SCSP models), with the same spectral and stereo balance, the same
envelope, no new clipping and no dropouts. Sample-level agreement is reported, and held to optional per-scene
floors. Investigated, explained differences are listed in KNOWN_DEVIATIONS and reported, not failed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_coverage import collect_warnings, parse_test_writes
from check_ref_parity import CASES, select_cases  # noqa: F401 - CASES re-exported for tests

RATE = 44100
# Constant output-stage gain of satrecomp relative to Mednafen 1.32.1 (boot.pcm, r=0.999999): +1.48 dB.
DEFAULT_MIXER_DB = 1.48
OCTAVE_CENTRES = (63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)


@dataclass(frozen=True)
class Criteria:
    min_envelope_corr: float = 0.90
    level_tolerance_db: float = 1.0
    max_band_dev_db: float = 3.0
    max_lag_error_s: float = 0.05
    max_component_offset_s: float = 0.05
    max_short_term_p95_db: float = 3.0
    max_dropout_fraction: float = 0.01
    max_clip_fraction: float = 1e-4
    min_active_seconds: float = 3.0
    min_local_match_fraction: float = 0.0


# Per-scene floors for local_match_fraction: the investigated baseline (build/astal-m3-baseline, 2026-12-02) less
# 0.15, so a real change in the sound shows while sub-frame event timing jitter does not. Scenes whose windows
# mostly mix voices started a few ms apart, or use noise, sit near 0 and have no floor.
LOCAL_MATCH_FLOORS: dict[str, float] = {
    'apt': 0.85, 'bpt': 0.85, 'r11': 0.68, 'r14': 0.85, 'r23': 0.24, 'r33': 0.67, 'r41': 0.64, 'r42': 0.61,
    'r43': 0.14, 'r51': 0.68, 'r64': 0.65, 'r21': 0.04,
}

# Investigated, explained differences: the checks named here are reported as known deviations, not failures.
# Root cause (work/astal/m3-final/audio-report.md): satrecomp's CD drive model (machine/cd.cpp, commands
# 0x10/0x11) has no seek latency. Astal streams its stage music from the data track; after a long seek the
# stream, and so the music, starts 0.19-0.39 s earlier relative to the game's frames than in Mednafen, which
# models seek time. Sound effects tied to the frames stay aligned with the picture.
SEEK_OFFSET_CHECKS = frozenset({'lag', 'component_offset', 'envelope', 'short_term', 'dropout', 'extra', 'zero_gap'})
KNOWN_DEVIATIONS: dict[str, tuple[frozenset, str]] = {
    name: (SEEK_OFFSET_CHECKS, reason) for name, reason in (
        ('r14', 'music stream after a ~63k-sector seek starts 0.19 s early (no CD seek latency)'),
        ('r24', 'music stream after a ~80k-sector seek starts 0.20 s early (no CD seek latency)'),
        ('r31', 'music stream after a >=111k-sector seek starts 0.38 s early (no CD seek latency)'),
        ('r33', 'music stream after a ~103k-sector seek starts 0.38 s early (no CD seek latency)'),
        ('r53', 'pre-stage music vs stage frames differ by 0.08 s across a later seek (no CD seek latency)'),
        ('r64', 'music stream after a ~138k-sector seek starts 0.39 s early (no CD seek latency)'),
    )
}


def load_wav(path):
    with wave.open(str(path), 'rb') as wf:
        if wf.getsampwidth() != 2:
            raise ValueError(f'{path}: expected 16-bit PCM')
        ch = wf.getnchannels()
        rate = wf.getframerate()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype='<i2')
    return data.reshape(-1, ch).astype(np.float64) / 32768.0, rate


def load_pcm(path, channels=2):
    data = np.fromfile(str(path), dtype='<i2')
    data = data[:len(data) // channels * channels]
    return data.reshape(-1, channels).astype(np.float64) / 32768.0


def _db(x, floor=1e-12):
    return 10.0 * math.log10(max(float(x), floor))


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def _corr(a, b):
    den = math.sqrt(float(np.dot(a, a)) * float(np.dot(b, b)))
    return float(np.dot(a, b)) / den if den > 1e-18 else 0.0


def _xcorr(ref, cand):
    """c[k] = sum_n ref[n + k] * cand[n] for k in [-(len(cand)-1), len(ref)-1]; returns (c, offset of k=0)."""
    n = 1 << int(math.ceil(math.log2(len(ref) + len(cand))))
    full = np.fft.irfft(np.fft.rfft(ref, n) * np.conj(np.fft.rfft(cand, n)), n)
    neg = full[n - (len(cand) - 1):] if len(cand) > 1 else np.zeros(0)
    return np.concatenate([neg, full[:len(ref)]]), len(cand) - 1


def find_lag(ref, cand, lo=None, hi=None, min_overlap=2 * RATE):
    """Sample lag k (ref[n + k] ~ cand[n]) maximising the normalised cross-correlation within [lo, hi]."""
    xc, off = _xcorr(ref, cand)
    lags = np.arange(-off, len(ref))
    r2 = np.concatenate([[0.0], np.cumsum(ref * ref)])
    c2 = np.concatenate([[0.0], np.cumsum(cand * cand)])
    c_lo = np.clip(-lags, 0, len(cand))
    c_hi = np.clip(len(ref) - lags, 0, len(cand))
    r_lo = np.clip(c_lo + lags, 0, len(ref))
    r_hi = np.clip(c_hi + lags, 0, len(ref))
    den = np.sqrt((r2[r_hi] - r2[r_lo]) * (c2[c_hi] - c2[c_lo]))
    valid = (c_hi - c_lo) >= min(min_overlap, len(ref), len(cand))
    if lo is not None:
        valid &= lags >= lo
    if hi is not None:
        valid &= lags <= hi
    safe = np.where(den > 1e-12, den, 1.0)
    norm = np.where(valid & (den > 1e-12), xc / safe, -np.inf)
    if not np.isfinite(norm).any():
        return 0, 0.0
    best = int(np.argmax(norm))
    return int(lags[best]), float(norm[best])


def _window_best(ref_m, cw, centre, radius):
    """Best normalised match of window cw in ref_m with start in [centre - radius, centre + radius]."""
    rs = max(0, centre - radius)
    re_ = min(len(ref_m), centre + radius + len(cw))
    if re_ - rs < len(cw):
        return None, 0.0
    seg = ref_m[rs:re_]
    xc, off = _xcorr(seg, cw)
    n_pos = len(seg) - len(cw) + 1
    raw = xc[off:off + n_pos]
    r2 = np.concatenate([[0.0], np.cumsum(seg * seg)])
    den = np.sqrt((r2[len(cw):len(cw) + n_pos] - r2[:n_pos]) * float(np.dot(cw, cw)))
    norm = np.where(den > 1e-12, raw / np.where(den > 1e-12, den, 1.0), -1.0)
    j = int(np.argmax(norm))
    return rs + j - centre, float(norm[j])


def _envelope(mono, win):
    n = len(mono) // win
    return np.sqrt(np.mean(np.square(mono[:n * win].reshape(n, win)), axis=1))


def band_levels(mono, rate=RATE, seg=4096):
    if len(mono) < seg:
        seg = max(256, 1 << int(math.log2(max(len(mono), 256))))
    hop = seg // 2
    win = np.hanning(seg)
    acc = np.zeros(seg // 2 + 1)
    count = 0
    for start in range(0, len(mono) - seg + 1, hop):
        acc += np.abs(np.fft.rfft(mono[start:start + seg] * win)) ** 2
        count += 1
    if count == 0:
        return {}
    acc /= count
    freqs = np.fft.rfftfreq(seg, 1.0 / rate)
    out = {}
    for fc in OCTAVE_CENTRES:
        sel = (freqs >= fc / math.sqrt(2)) & (freqs < min(fc * math.sqrt(2), rate / 2))
        out[fc] = float(acc[sel].sum()) if sel.any() else 0.0
    return out


def _spans(flags, times, win_s):
    spans, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        if (not f or i == len(flags) - 1) and start is not None:
            end = i if f else i - 1
            spans.append((times[start], times[end] + win_s))
            start = None
    return spans


def _frame(t, rate, spf):
    return int(t * rate / spf) if spf else None


def analyze(ref, cand, rate=RATE, expected_lag_s=None, search_s=2.0, samples_per_frame=None,
            window_s=0.25, mixer_db=DEFAULT_MIXER_DB, criteria=Criteria()):
    """Compare stereo float arrays (frames x 2). Returns metrics with 'failures' [(check, message)]."""
    ref_m, cand_m = ref.mean(axis=1), cand.mean(axis=1)
    lo = hi = None
    if expected_lag_s is not None:
        lo = int(round((expected_lag_s - search_s) * rate))
        hi = int(round((expected_lag_s + search_s) * rate))
    lag, peak = find_lag(ref_m, cand_m, lo, hi)

    c0, c1 = max(0, -lag), min(len(cand), len(ref) - lag)
    if c1 - c0 <= 0:
        return {'lag_frames': lag, 'failures': [('overlap', 'no overlap between reference and candidate')]}
    ewin = int(rate * 0.02)
    renv = _envelope(ref_m[c0 + lag:c1 + lag], ewin)
    cenv = _envelope(cand_m[c0:c1], ewin)
    thr = 10 ** (-60 / 20)
    act = np.flatnonzero((renv > thr) | (cenv > thr))
    if len(act) == 0:
        return {'lag_frames': lag, 'failures': [('overlap', 'both sides silent over the overlap')]}
    a0, a1 = c0 + int(act[0]) * ewin, c0 + (int(act[-1]) + 1) * ewin   # candidate indices
    r, c = ref[a0 + lag:a1 + lag], cand[a0:a1]
    rm, cm = r.mean(axis=1), c.mean(axis=1)
    renv, cenv = renv[act[0]:act[-1] + 1], cenv[act[0]:act[-1] + 1]
    active_s = len(rm) / rate
    failures = []

    ref_rms, cand_rms = _rms(rm), _rms(cm)
    rms_ratio_db = 20 * math.log10(cand_rms / ref_rms) if ref_rms > 0 and cand_rms > 0 else None
    gls = float(np.dot(rm, cm) / np.dot(rm, rm)) if np.dot(rm, rm) > 0 else 0.0
    resid = cm - gls * rm
    snr_db = _db(np.dot(cm, cm) / max(np.dot(resid, resid), 1e-18)) if cand_rms > 0 else None
    env20 = _corr(renv - renv.mean(), cenv - cenv.mean())
    # Envelope correlation over 50 ms (3 frames): events may start up to a frame apart in two emulators
    r50, c50 = _envelope(rm, int(rate * 0.05)), _envelope(cm, int(rate * 0.05))
    env_corr = _corr(r50 - r50.mean(), c50 - c50.mean())

    # Short-term (100 ms) level differences where either side is audible, the mixer offset removed
    swin = int(rate * 0.1)
    rs_env, cs_env = _envelope(rm, swin), _envelope(cm, swin)
    aud = (rs_env > 10 ** (-50 / 20)) | (cs_env > 10 ** (-50 / 20))
    st_diff = np.abs(20 * np.log10(np.maximum(cs_env[aud], 1e-5) / np.maximum(rs_env[aud], 1e-5)) - mixer_db)
    st_p50 = float(np.percentile(st_diff, 50)) if len(st_diff) else 0.0
    st_p95 = float(np.percentile(st_diff, 95)) if len(st_diff) else 0.0

    # Per-window sample agreement at the global lag and within one frame of local lag
    win = int(rate * window_s)
    frame_s = (samples_per_frame or rate / 60.0) / rate
    windows = []
    for k in range(len(cm) // win):
        s, e = k * win, (k + 1) * win
        cw, rw = cm[s:e], rm[s:e]
        active = max(_rms(cw), _rms(rw)) > 10 ** (-50 / 20)
        g_corr = _corr(rw, cw)
        l_lag, l_corr = (0, g_corr)
        if active:
            l_lag, l_corr = _window_best(ref_m, cw, a0 + s + lag, int(rate * frame_s))
            if l_lag is None:
                l_lag, l_corr = 0, g_corr
        t_c = (a0 + s) / rate
        cr, rr = _rms(cw), _rms(rw)
        windows.append({
            'cand_s': round(t_c, 3), 'ref_s': round(t_c + lag / rate, 3),
            'astal_frame': _frame(t_c, rate, samples_per_frame), 'active': bool(active),
            'corr': round(g_corr, 4), 'local_lag_ms': round(l_lag * 1000.0 / rate, 2),
            'local_corr': round(l_corr, 4),
            'level_db': round(20 * math.log10(cr / rr), 2) if cr > 0 and rr > 0 else None,
        })
    active_w = [w for w in windows if w['active']]
    match_frac = sum(w['corr'] >= 0.99 for w in active_w) / len(active_w) if active_w else 0.0
    local_frac = sum(w['local_corr'] >= 0.99 for w in active_w) / len(active_w) if active_w else 0.0
    local_lags = [abs(w['local_lag_ms']) for w in active_w if w['local_corr'] >= 0.99]
    bad = [w['active'] and w['local_corr'] < 0.99 for w in windows]
    mismatch_spans = []
    for s_t, e_t in _spans(bad, [w['cand_s'] for w in windows], window_s):
        inside = [w for w in windows if s_t <= w['cand_s'] < e_t]
        mismatch_spans.append({
            'cand_s': [round(s_t, 3), round(e_t, 3)],
            'astal_frames': [_frame(s_t, rate, samples_per_frame), _frame(e_t, rate, samples_per_frame)],
            'min_local_corr': min(w['local_corr'] for w in inside),
            'level_db': [w['level_db'] for w in inside],
        })

    # Components at another offset from the picture: 0.5 s windows, best lag within +-0.6 s of the video lag
    components = []
    if expected_lag_s is not None:
        exp = int(round(expected_lag_s * rate))
        cwin = int(rate * 0.5)
        for s in range(a0, a1 - cwin + 1, cwin):
            cw = cand_m[s:s + cwin]
            if _rms(cw) < 10 ** (-40 / 20):
                continue
            off, corr = _window_best(ref_m, cw, s + exp, int(rate * 0.6))
            _, corr_v = _window_best(ref_m, cw, s + exp, int(rate * criteria.max_component_offset_s))
            if off is None:
                continue
            offset_s = off / rate
            if corr >= 0.95 and abs(offset_s) > criteria.max_component_offset_s and corr - corr_v >= 0.1:
                components.append({'cand_s': round(s / rate, 2), 'astal_frame': _frame(s / rate, rate, samples_per_frame),
                                   'offset_s': round(offset_s, 4), 'corr': round(corr, 3),
                                   'corr_at_video_lag': round(corr_v, 3)})

    # Spectrum (octave bands, overall gain removed)
    rb, cb = band_levels(rm, rate), band_levels(cm, rate)
    total_r, total_c = (sum(rb.values()) or 1e-30), (sum(cb.values()) or 1e-30)
    bands, max_dev = [], 0.0
    for fc in OCTAVE_CENTRES:
        rel_r, rel_c = rb.get(fc, 0.0) / total_r, cb.get(fc, 0.0) / total_c
        significant = rel_r >= 1e-4
        dev = _db(rel_c, 1e-30) - _db(rel_r, 1e-30) if rel_r > 0 and rel_c > 0 else None
        if significant:
            max_dev = max(max_dev, abs(dev)) if dev is not None else float('inf')
        bands.append({'hz': fc, 'ref_rel_db': round(_db(rel_r, 1e-30), 2), 'cand_rel_db': round(_db(rel_c, 1e-30), 2),
                      'dev_db': round(dev, 2) if dev is not None else None, 'significant': significant})

    clip_thr = 32767 / 32768.0
    ref_clip = int(np.count_nonzero(np.abs(r) >= clip_thr))
    cand_clip = int(np.count_nonzero(np.abs(c) >= clip_thr))

    def balance(x):
        lr, rr_ = _rms(x[:, 0]), _rms(x[:, 1])
        return round(20 * math.log10(lr / rr_), 3) if lr > 0 and rr_ > 0 else None

    # Dropouts: reference loud (> -45 dBFS) while the candidate is 20 dB under it (mixer gain included)
    g_lin = 10 ** (mixer_db / 20)
    loud = 10 ** (-45 / 20)
    cand_drop = (renv * g_lin > loud) & (cenv < renv * g_lin * 0.1)
    cand_extra = (cenv > loud) & (renv * g_lin < cenv * 0.1)
    n_act = max(1, int(np.count_nonzero((renv > thr) | (cenv > thr))))
    # Exact-zero gaps >= 10 ms in the candidate where the reference is sounding (underrun signature)
    zc = (np.abs(c).max(axis=1) == 0).astype(np.int8)
    zero_runs = 0
    if zc.any():
        edges = np.diff(np.concatenate([[0], zc, [0]]))
        for st, en in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
            if en - st >= int(rate * 0.01) and _rms(rm[st:en]) > 10 ** (-50 / 20):
                zero_runs += 1

    res = {
        'lag_frames': lag,
        'lag_seconds': round(lag / rate, 5),
        'expected_lag_seconds': round(expected_lag_s, 4) if expected_lag_s is not None else None,
        'lag_error_seconds': round(lag / rate - expected_lag_s, 4) if expected_lag_s is not None else None,
        'samples_per_frame': round(samples_per_frame, 3) if samples_per_frame else None,
        'active_cand_s': [round(a0 / rate, 3), round(a1 / rate, 3)],
        'active_astal_frames': [_frame(a0 / rate, rate, samples_per_frame), _frame(a1 / rate, rate, samples_per_frame)],
        'active_seconds': round(active_s, 3),
        'peak_xcorr': round(peak, 6),
        'sample_corr': round(_corr(rm, cm), 6),
        'sample_corr_left': round(_corr(r[:, 0], c[:, 0]), 6),
        'sample_corr_right': round(_corr(r[:, 1], c[:, 1]), 6),
        'sample_match_fraction': round(match_frac, 4),
        'local_match_fraction': round(local_frac, 4),
        'local_lag_ms_max': round(max(local_lags), 2) if local_lags else None,
        'active_windows': len(active_w),
        'envelope_corr': round(env_corr, 4),
        'envelope_corr_20ms': round(env20, 4),
        'short_term_db_p50': round(st_p50, 2),
        'short_term_db_p95': round(st_p95, 2),
        'ref_rms': round(ref_rms, 6),
        'cand_rms': round(cand_rms, 6),
        'rms_ratio_db': round(rms_ratio_db, 3) if rms_ratio_db is not None else None,
        'level_error_db': round(rms_ratio_db - mixer_db, 3) if rms_ratio_db is not None else None,
        'ls_gain_db': round(20 * math.log10(gls), 3) if gls > 0 else None,
        'residual_snr_db': round(snr_db, 2) if snr_db is not None else None,
        'ref_peak': round(float(np.abs(r).max()), 6),
        'cand_peak': round(float(np.abs(c).max()), 6),
        'ref_clipped_samples': ref_clip,
        'cand_clipped_samples': cand_clip,
        'ref_dc': [round(float(r[:, i].mean()), 6) for i in range(2)],
        'cand_dc': [round(float(c[:, i].mean()), 6) for i in range(2)],
        'ref_balance_db': balance(r),
        'cand_balance_db': balance(c),
        'dropout_fraction': round(int(np.count_nonzero(cand_drop)) / n_act, 4),
        'extra_fraction': round(int(np.count_nonzero(cand_extra)) / n_act, 4),
        'cand_zero_runs_10ms': zero_runs,
        'max_band_dev_db': round(max_dev, 2) if math.isfinite(max_dev) else None,
        'offset_components': components,
        'bands': bands,
        'mismatch_spans': mismatch_spans,
        'windows': windows,
    }

    crit = criteria
    if res['lag_error_seconds'] is not None and abs(res['lag_error_seconds']) > crit.max_lag_error_s:
        failures.append(('lag', f"audio lag {res['lag_seconds']}s vs video-derived {expected_lag_s:.3f}s "
                                f"(> {crit.max_lag_error_s}s)"))
    if components:
        offs = sorted({cpt['offset_s'] for cpt in components})
        failures.append(('component_offset', f'{len(components)} x 0.5 s windows sit at another offset from the '
                                             f'picture ({offs[0]:+.3f}..{offs[-1]:+.3f}s)'))
    if active_s < crit.min_active_seconds:
        failures.append(('active', f'only {active_s:.2f}s of active overlapping audio (< {crit.min_active_seconds}s)'))
    if env_corr < crit.min_envelope_corr:
        failures.append(('envelope', f'envelope_corr {env_corr:.4f} < {crit.min_envelope_corr}'))
    if st_p95 > crit.max_short_term_p95_db:
        failures.append(('short_term', f'100 ms level difference p95 {st_p95:.2f} dB > {crit.max_short_term_p95_db} dB'))
    if res['level_error_db'] is None or abs(res['level_error_db']) > crit.level_tolerance_db:
        failures.append(('level', f"level {res['rms_ratio_db']} dB not within {crit.level_tolerance_db} dB of the "
                                  f"{mixer_db} dB mixer offset"))
    if res['max_band_dev_db'] is None or res['max_band_dev_db'] > crit.max_band_dev_db:
        failures.append(('spectrum', f"octave band deviation {res['max_band_dev_db']} dB > {crit.max_band_dev_db} dB"))
    if cand_clip / c.size > crit.max_clip_fraction and cand_clip > ref_clip:
        failures.append(('clipping', f'candidate clips {cand_clip} samples (reference {ref_clip})'))
    if res['dropout_fraction'] > crit.max_dropout_fraction:
        failures.append(('dropout', f"dropouts in {res['dropout_fraction'] * 100:.2f}% of active 20 ms windows"))
    if res['extra_fraction'] > crit.max_dropout_fraction:
        failures.append(('extra', f"sound where the reference is silent in {res['extra_fraction'] * 100:.2f}% of windows"))
    if zero_runs:
        failures.append(('zero_gap', f'{zero_runs} exact-zero gaps >= 10 ms while the reference sounds'))
    if local_frac < crit.min_local_match_fraction:
        failures.append(('sample_floor', f'local_match_fraction {local_frac:.4f} < floor {crit.min_local_match_fraction}'))
    res['failures'] = failures
    return res


def apply_known(name, failures, known=None):
    """Split failures into (errors, known_deviations) using KNOWN_DEVIATIONS."""
    known = KNOWN_DEVIATIONS if known is None else known
    checks, reason = known.get(name, (frozenset(), ''))
    errors = [msg for key, msg in failures if key not in checks]
    excused = [f'{msg} [known: {reason}]' for key, msg in failures if key in checks]
    return errors, excused


def video_lag_seconds(case, samples_per_frame, rate=RATE):
    """Median over checkpoints: Mednafen 1-fps PNG sec-S shows emulated time ~(S - 0.5) s, astal frame N starts at
    N * samples_per_frame / rate. The median ignores a checkpoint on a held picture (bpt's 25 -> 776)."""
    return statistics.median((cp.mednafen_sec - 0.5) - cp.astal_frame * samples_per_frame / rate
                             for cp in case.checkpoints)


def run_astal(exe, disc, case, out_dir, frames, timeout):
    out_dir.mkdir(parents=True, exist_ok=True)
    pcm = out_dir / 'audio.pcm'
    pcm.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('SATRECOMP_')}
    for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(key, None)
    env.update(SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='dummy', SATRECOMP_AUDIO_DUMP=str(pcm),
               SATRECOMP_LOG_MUSIC='1')
    if case.test_writes:
        env['SATRECOMP_TEST_WRITES'] = ','.join(parse_test_writes(case.test_writes, frames))
    cmd = [str(exe), '--disc', str(disc), '--movie', str(case.movie), '--headless', '--mute',
           '--frames', str(frames), '--video', 'software',
           '--settings', str(out_dir / 'settings.ini'), '--backup', str(out_dir / 'backup.bin')]
    proc = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          timeout=timeout)
    (out_dir / 'run.log').write_text(proc.stdout or '')
    if proc.returncode != 0:
        raise RuntimeError(f'{case.name}: astal exited with code {proc.returncode}')
    return proc.stdout or '', pcm


def parse_music_log(log_text):
    """CD-DA requests logged by SATRECOMP_LOG_MUSIC: [(first, last, mode)]."""
    return re.findall(r'^music: track (\d+)-(\d+) mode ([0-9A-F]{2})', log_text, re.MULTILINE)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def run_case(args, case, root):
    case_dir = root / case.name
    result = {'name': case.name, 'ref_dir': case.ref_dir, 'frames': args.frames}
    try:
        log_text, pcm = run_astal(args.exe, args.disc, case, case_dir, args.frames, args.timeout)
    except Exception as exc:  # noqa: BLE001 - reported per case
        result.update(passed=False, errors=[str(exc)], known_deviations=[])
        return result
    ref_dir = Path(args.ref_override.get(case.name, case.ref_dir))
    result['ref_dir'] = str(ref_dir)
    ref_wav = ref_dir / 'audio.wav'
    ref, ref_rate = load_wav(ref_wav)
    cand = load_pcm(pcm)
    if ref_rate != RATE or len(cand) == 0:
        result.update(passed=False, errors=[f'reference rate {ref_rate} or empty candidate'], known_deviations=[])
        return result
    spf = len(cand) / args.frames
    # (floors belong to the catalogued capture; another capture of the scene has other content)
    floor = 0.0 if args.no_floors or case.name in args.ref_override else LOCAL_MATCH_FLOORS.get(case.name, 0.0)
    crit = Criteria(min_local_match_fraction=floor, level_tolerance_db=args.level_tolerance_db,
                    min_envelope_corr=args.min_envelope_corr, max_band_dev_db=args.max_band_dev_db,
                    max_lag_error_s=args.max_lag_error_s)
    metrics = analyze(ref, cand, RATE, expected_lag_s=video_lag_seconds(case, spf), samples_per_frame=spf,
                      mixer_db=args.mixer_db, criteria=crit)
    failures = metrics.pop('failures')
    warns = collect_warnings(log_text)
    if warns:
        failures.append(('warnings', f'runtime warnings: {warns[:3]}'))
    errors, excused = apply_known(case.name, failures, {} if args.no_known else None)
    if not args.keep_windows:
        metrics.pop('windows', None)
    result.update(metrics)
    result['music_requests'] = [{'tracks': f'{a}-{b}', 'mode': m} for a, b, m in parse_music_log(log_text)]
    result['cand_sha256'] = sha256_file(pcm)
    result['ref_sha256'] = sha256_file(ref_wav)
    result['errors'] = errors
    result['known_deviations'] = excused
    result['passed'] = not errors
    if not args.keep_pcm:
        pcm.unlink(missing_ok=True)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--exe', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--suite', choices=('core', 'extended'), default='extended')
    parser.add_argument('--case', action='append', default=[], dest='cases')
    parser.add_argument('--frames', type=int, default=1080,
                        help='astal frames to run; must reach past the end of the Mednafen capture')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--out', type=Path, default=Path('work/astal'))
    parser.add_argument('--mixer-db', type=float, default=DEFAULT_MIXER_DB)
    parser.add_argument('--level-tolerance-db', type=float, default=Criteria.level_tolerance_db)
    parser.add_argument('--min-envelope-corr', type=float, default=Criteria.min_envelope_corr)
    parser.add_argument('--max-band-dev-db', type=float, default=Criteria.max_band_dev_db)
    parser.add_argument('--max-lag-error-s', type=float, default=Criteria.max_lag_error_s)
    parser.add_argument('--no-floors', action='store_true', help='ignore per-scene sample-match floors')
    parser.add_argument('--no-known', action='store_true', help='fail known deviations too')
    parser.add_argument('--ref', action='append', default=[], metavar='NAME=DIR',
                        help='use another Mednafen capture of a scene (same capture_mednafen.py jump, e.g. longer)')
    parser.add_argument('--keep-pcm', action='store_true')
    parser.add_argument('--keep-windows', action='store_true', help='include per-window metrics in the report')
    args = parser.parse_args(argv)

    args.ref_override = dict(item.split('=', 1) for item in args.ref)
    cases = select_cases(args.suite, args.cases)
    args.out.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='audio-ref-', dir=args.out))
    with ThreadPoolExecutor(max_workers=max(1, min(args.jobs, len(cases)))) as pool:
        results = list(pool.map(lambda c: run_case(args, c, root), cases))
    passed = all(r['passed'] for r in results)
    report = {'passed': passed, 'exe': str(args.exe), 'frames': args.frames, 'mixer_db': args.mixer_db,
              'cases': results}
    (root / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    for r in results:
        status = ('PASS*' if r.get('known_deviations') else 'PASS') if r['passed'] else 'FAIL'
        if 'sample_corr' in r:
            print(f"{status} {r['name']}: lag={r['lag_seconds']}s (video {r['expected_lag_seconds']}s) "
                  f"active={r['active_seconds']}s r={r['sample_corr']:.3f} match={r['sample_match_fraction']:.2f}/"
                  f"{r['local_match_fraction']:.2f} env={r['envelope_corr']:.3f} st95={r['short_term_db_p95']}dB "
                  f"level={r['rms_ratio_db']}dB band={r['max_band_dev_db']}dB clip={r['cand_clipped_samples']}/"
                  f"{r['ref_clipped_samples']} drop={r['dropout_fraction']} comps={len(r['offset_components'])}"
                  + (f" | errors={r['errors']}" if r['errors'] else '')
                  + (f" | known={len(r['known_deviations'])}" if r['known_deviations'] else ''))
        else:
            print(f"{status} {r['name']}: {r['errors']}")
    print(f'Report: {root / "report.json"}')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
