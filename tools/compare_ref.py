#!/usr/bin/env python3
"""Frame-locked image and lag-aligned audio reference comparison for Milestone 3."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from audiodiff import load_audio


def load_rgb(path):
    return np.asarray(Image.open(path).convert('RGB'), dtype=np.int16)


def compare_rgb_arrays(ref, cand):
    if ref.shape != cand.shape:
        raise ValueError(f'Shape mismatch: {ref.shape} vs {cand.shape}')
    diff = cand - ref
    abs_diff = np.abs(diff)
    per_px_max = abs_diff.max(axis=2)
    return {
        'width': int(ref.shape[1]),
        'height': int(ref.shape[0]),
        'mad': round(float(abs_diff.mean()), 4),
        'rmse': round(float(np.sqrt((diff.astype(np.float64) ** 2).mean())), 4),
        'max_delta': int(abs_diff.max()),
        'mean_bias_rgb': [round(float(diff[:, :, c].mean()), 3) for c in range(3)],
        'pct_within_8': round(float((per_px_max <= 8).mean() * 100.0), 3),
        'pct_within_16': round(float((per_px_max <= 16).mean() * 100.0), 3),
        'pct_within_32': round(float((per_px_max <= 32).mean() * 100.0), 3),
    }


def align_image(ref_path, candidate_paths, diff_out=None):
    ref = load_rgb(ref_path)
    best = None
    best_arr = None
    for path in candidate_paths:
        cand = load_rgb(path)
        metrics = compare_rgb_arrays(ref, cand)
        metrics['candidate'] = str(path)
        if best is None or metrics['mad'] < best['mad']:
            best = metrics
            best_arr = cand
    if best is None:
        raise ValueError('No candidate images provided')
    if diff_out is not None:
        vis = np.clip(np.abs(best_arr - ref) * 4, 0, 255).astype(np.uint8)
        Image.fromarray(vis, mode='RGB').save(diff_out)
    best['ref'] = str(ref_path)
    best['candidates_checked'] = len(candidate_paths)
    return best


def _rms_envelope(samples, sample_rate, window_ms=20):
    win = max(1, int(round(sample_rate * window_ms / 1000.0)))
    mono = np.asarray(samples, dtype=np.float64).mean(axis=1) / 32768.0
    n_win = len(mono) // win
    if n_win == 0:
        return np.array([float(np.sqrt((mono ** 2).mean()))]) if len(mono) else np.zeros(1), win
    trimmed = mono[:n_win * win].reshape(n_win, win)
    return np.sqrt((trimmed ** 2).mean(axis=1)), win


def align_audio(ref_path, cand_path, cand_rate=44100, window_ms=20):
    ref_raw, ref_rate, ref_ch = load_audio(ref_path, raw_rate=cand_rate)
    cand_raw, c_rate, cand_ch = load_audio(cand_path, raw_rate=cand_rate)
    ref_arr = np.asarray(ref_raw, dtype=np.float64).reshape(-1, ref_ch)
    cand_arr = np.asarray(cand_raw, dtype=np.float64).reshape(-1, cand_ch)

    ref_env, win = _rms_envelope(ref_arr, ref_rate, window_ms)
    cand_env, _ = _rms_envelope(cand_arr, c_rate, window_ms)

    # Trim leading/trailing near-silence from candidate envelope for cleaner lag lock
    nz = np.flatnonzero(cand_env > 1e-4)
    c_start = int(nz[0]) if len(nz) else 0
    c_end = int(nz[-1]) + 1 if len(nz) else len(cand_env)
    sub = cand_env[c_start:c_end]

    best_lag_win = 0
    best_corr = 0.0
    if len(sub) >= 2 and len(ref_env) >= 2:
        # Slide sub across ref_env, allowing partial-tail overlap when ref is shorter than sub at the tail
        min_overlap = max(2, min(len(sub), len(ref_env), int(round(1000.0 / window_ms))))
        max_shift = max(1, len(ref_env) - min_overlap + 1)
        sub_norm = sub - sub.mean()
        sub_den = np.sqrt((sub_norm ** 2).sum())
        if sub_den > 1e-12:
            for shift in range(max_shift):
                k = min(len(sub), len(ref_env) - shift)
                if k < 2:
                    continue
                r_seg = ref_env[shift:shift + k]
                c_seg = sub[:k]
                rn = r_seg - r_seg.mean()
                cn = c_seg - c_seg.mean()
                den = np.sqrt((rn ** 2).sum()) * np.sqrt((cn ** 2).sum())
                corr = float((rn * cn).sum() / den) if den > 1e-12 else 0.0
                if corr > best_corr:
                    best_corr = corr
                    best_lag_win = shift - c_start

    lag_frames = best_lag_win * win
    ref_start = max(0, lag_frames)
    cand_start = max(0, -lag_frames)
    overlap = max(0, min(len(ref_arr) - ref_start, len(cand_arr) - cand_start))

    r_ov = ref_arr[ref_start:ref_start + overlap] / 32768.0
    c_ov = cand_arr[cand_start:cand_start + overlap] / 32768.0
    ref_rms = float(np.sqrt((r_ov ** 2).mean())) if overlap else 0.0
    cand_rms = float(np.sqrt((c_ov ** 2).mean())) if overlap else 0.0
    ref_peak = float(np.abs(r_ov).max()) if overlap else 0.0
    cand_peak = float(np.abs(c_ov).max()) if overlap else 0.0

    return {
        'ref': str(ref_path),
        'cand': str(cand_path),
        'ref_rate': ref_rate,
        'cand_rate': c_rate,
        'window_ms': window_ms,
        'lag_frames': int(lag_frames),
        'lag_seconds': round(lag_frames / float(ref_rate), 4),
        'overlap_frames': int(overlap),
        'overlap_seconds': round(overlap / float(ref_rate), 4),
        'envelope_corr': round(best_corr, 4),
        'ref_rms': round(ref_rms, 6),
        'cand_rms': round(cand_rms, 6),
        'rms_ratio': round(cand_rms / ref_rms, 4) if ref_rms > 1e-9 else None,
        'ref_peak': round(ref_peak, 6),
        'cand_peak': round(cand_peak, 6),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_img = sub.add_parser('image', help='Find best-matching candidate PNG and report metrics')
    p_img.add_argument('ref', type=Path)
    p_img.add_argument('candidates', nargs='+', type=Path)
    p_img.add_argument('--diff-out', type=Path)

    p_aud = sub.add_parser('audio', help='Align audio envelopes and report RMS/correlation metrics')
    p_aud.add_argument('ref', type=Path)
    p_aud.add_argument('cand', type=Path)
    p_aud.add_argument('--rate', type=int, default=44100)
    p_aud.add_argument('--window-ms', type=int, default=20)

    args = parser.parse_args(argv)
    if args.cmd == 'image':
        res = align_image(args.ref, args.candidates, diff_out=args.diff_out)
    else:
        res = align_audio(args.ref, args.cand, cand_rate=args.rate, window_ms=args.window_ms)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
