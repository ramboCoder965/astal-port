#!/usr/bin/env python3
"""Find the astal frame that best matches each sampled Mednafen reference second.

Reads a Mednafen capture folder (frames/sec-NNN.png from tools/capture_mednafen.py) and a folder of
astal PNGs written with --shot-every 1 (PREFIX f-NNNNNN.png). For every requested reference second it
searches a window of astal frames around a predicted frame and reports the best candidate together
with a localized difference summary (exact-pixel %, MAD, max delta, difference bounding box). The
prediction follows the earlier matches (about 59.83 astal frames per Mednafen second), so drift in
CD timing between the two emulators is tracked rather than assumed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

FRAMES_PER_SECOND = 59.83


def load_rgb(path):
    return np.asarray(Image.open(path).convert('RGB'), dtype=np.int16)


def rgba_sha256(path):
    return hashlib.sha256(np.asarray(Image.open(path).convert('RGBA'), dtype=np.uint8).tobytes()).hexdigest()


def diff_summary(ref, cand):
    """Pixel-exact comparison summary with a bounding box of differing pixels."""
    delta = np.abs(cand - ref)
    per_px = delta.max(axis=2)
    differing = per_px > 0
    total = int(per_px.size)
    count = int(differing.sum())
    summary = {
        'exact_pixels': total - count,
        'total_pixels': total,
        'pct_exact': round((total - count) * 100.0 / total, 4),
        'diff_pixels': count,
        'mad': round(float(delta.mean()), 4),
        'max_delta': int(delta.max()),
        'pct_within_8': round(float((per_px <= 8).mean() * 100.0), 3),
        'bbox': None,
        'rows_with_diffs': 0,
    }
    if count:
        ys, xs = np.nonzero(differing)
        summary['bbox'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        summary['rows_with_diffs'] = int(np.unique(ys).size)
    return summary


def frame_index(path):
    return int(path.stem.split('-')[-1])


def align(ref_dir, cand_dir, seconds, first_guess, window, first_window=None):
    """Return per-second best matches; first_guess is the predicted astal frame of seconds[0]."""
    cands = {frame_index(p): p for p in Path(cand_dir).glob('f-*.png')}
    if not cands:
        raise ValueError(f'no f-*.png candidates in {cand_dir}')
    results = []
    anchor = None
    for i, sec in enumerate(seconds):
        ref_png = Path(ref_dir) / 'frames' / f'sec-{sec:03d}.png'
        if not ref_png.exists():
            results.append({'mednafen_sec': sec, 'error': f'missing {ref_png}'})
            continue
        if anchor is None:
            predicted = first_guess
            win = first_window if first_window is not None else window
        else:
            predicted = int(round(anchor[1] + (sec - anchor[0]) * FRAMES_PER_SECOND))
            win = window
        ref = load_rgb(ref_png)
        best = None
        for frame in range(predicted - win, predicted + win + 1):
            path = cands.get(frame)
            if path is None:
                continue
            cand = load_rgb(path)
            if cand.shape != ref.shape:
                continue
            mad = float(np.abs(cand - ref).mean())
            if best is None or mad < best[0]:
                best = (mad, frame, cand)
                if mad == 0.0:
                    break
        if best is None:
            results.append({'mednafen_sec': sec, 'predicted': predicted, 'error': 'no candidates in window'})
            continue
        summary = diff_summary(ref, best[2])
        summary.update({
            'mednafen_sec': sec,
            'astal_frame': best[1],
            'predicted': predicted,
            'ref_rgba_sha256': rgba_sha256(ref_png),
            'ref_mean_level': round(float(ref.mean()), 2),
        })
        results.append(summary)
        # Flat (for example black) frames match many candidates, so they never anchor the prediction.
        flat = int(ref.max()) == int(ref.min())
        if not flat and (summary['pct_exact'] >= 99.0 or anchor is None):
            anchor = (sec, best[1])
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref', type=Path, required=True, help='Mednafen capture folder')
    parser.add_argument('--cand', type=Path, required=True, help='astal --shot-every 1 folder (f-NNNNNN.png)')
    parser.add_argument('--seconds', required=True, help='comma-separated Mednafen seconds')
    parser.add_argument('--first-guess', type=int, required=True)
    parser.add_argument('--first-window', type=int, default=120)
    parser.add_argument('--window', type=int, default=45)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    seconds = [int(s) for s in args.seconds.split(',') if s]
    results = align(args.ref, args.cand, seconds, args.first_guess, args.window, args.first_window)
    text = json.dumps(results, indent=2) + '\n'
    if args.out:
        args.out.write_text(text)
    for r in results:
        if 'error' in r:
            print(f"sec-{r['mednafen_sec']:03d}: {r['error']}")
        else:
            print(f"sec-{r['mednafen_sec']:03d} -> f{r['astal_frame']} (pred {r['predicted']}): "
                  f"exact={r['pct_exact']:.4f}% mad={r['mad']:.4f} max={r['max_delta']} "
                  f"bbox={r['bbox']} level={r['ref_mean_level']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
