#!/usr/bin/env python3
"""Compare two lossless PNG frames pixel-by-pixel and optionally emit a PNG diff."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image


def compare_images(reference_path, candidate_path, diff_out=None):
    """Compare two PNG files in RGBA space and return summary metrics."""
    with Image.open(reference_path) as ref_img, Image.open(candidate_path) as cand_img:
        ref = ref_img.convert('RGBA')
        cand = cand_img.convert('RGBA')

    ref_bytes = ref.tobytes()
    cand_bytes = cand.tobytes()
    ref_sha = hashlib.sha256(ref_bytes).hexdigest()
    cand_sha = hashlib.sha256(cand_bytes).hexdigest()

    if ref.size != cand.size:
        return {
            'exact_match': False,
            'size_mismatch': True,
            'reference_size': list(ref.size),
            'candidate_size': list(cand.size),
            'reference_sha256': ref_sha,
            'candidate_sha256': cand_sha,
        }

    width, height = ref.size
    total_pixels = width * height
    if ref_bytes == cand_bytes:
        if diff_out is not None:
            diff_path = Path(diff_out)
            if diff_path.suffix.lower() != '.png':
                raise ValueError('diff output must be a .png file')
            diff_path.parent.mkdir(parents=True, exist_ok=True)
            dim = Image.new('RGBA', (width, height), (0, 0, 0, 255))
            dim.save(diff_path, format='PNG')
        return {
            'exact_match': True,
            'size_mismatch': False,
            'size': [width, height],
            'total_pixels': total_pixels,
            'diff_pixels': 0,
            'diff_percent': 0.0,
            'max_channel_delta': 0,
            'mean_abs_delta': 0.0,
            'bbox': None,
            'reference_sha256': ref_sha,
            'candidate_sha256': cand_sha,
        }

    diff_pixels = 0
    max_delta = 0
    sum_delta = 0
    min_x, min_y = width, height
    max_x, max_y = -1, -1
    diff_buf = bytearray(len(ref_bytes)) if diff_out is not None else None

    for idx in range(total_pixels):
        off = idx * 4
        r0, g0, b0, a0 = ref_bytes[off:off + 4]
        r1, g1, b1, a1 = cand_bytes[off:off + 4]
        dr = abs(r0 - r1)
        dg = abs(g0 - g1)
        db = abs(b0 - b1)
        da = abs(a0 - a1)
        px_max = max(dr, dg, db, da)
        if px_max:
            diff_pixels += 1
            if px_max > max_delta:
                max_delta = px_max
            sum_delta += dr + dg + db + da
            x = idx % width
            y = idx // width
            if x < min_x:
                min_x = x
            if x > max_x:
                max_x = x
            if y < min_y:
                min_y = y
            if y > max_y:
                max_y = y
            if diff_buf is not None:
                hi = min(255, 128 + px_max // 2)
                diff_buf[off] = hi
                diff_buf[off + 1] = 0
                diff_buf[off + 2] = hi
                diff_buf[off + 3] = 255
        elif diff_buf is not None:
            gray = (r0 + g0 + b0) // 12
            diff_buf[off] = gray
            diff_buf[off + 1] = gray
            diff_buf[off + 2] = gray
            diff_buf[off + 3] = 255

    if diff_out is not None:
        diff_path = Path(diff_out)
        if diff_path.suffix.lower() != '.png':
            raise ValueError('diff output must be a .png file')
        diff_path.parent.mkdir(parents=True, exist_ok=True)
        Image.frombytes('RGBA', (width, height), bytes(diff_buf)).save(diff_path, format='PNG')

    return {
        'exact_match': False,
        'size_mismatch': False,
        'size': [width, height],
        'total_pixels': total_pixels,
        'diff_pixels': diff_pixels,
        'diff_percent': round(100.0 * diff_pixels / total_pixels, 6) if total_pixels else 0.0,
        'max_channel_delta': max_delta,
        'mean_abs_delta': round(sum_delta / (4.0 * total_pixels), 6) if total_pixels else 0.0,
        'bbox': [min_x, min_y, max_x, max_y],
        'reference_sha256': ref_sha,
        'candidate_sha256': cand_sha,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--diff-out', type=Path, help='optional lossless .png diff visualization')
    parser.add_argument('--json', dest='json_out', help='write JSON report to path (or "-" for stdout)')
    args = parser.parse_args(argv)

    result = compare_images(args.reference, args.candidate, diff_out=args.diff_out)
    if args.json_out == '-':
        print(json.dumps(result, indent=2))
    else:
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(result, indent=2) + '\n')
        if result['exact_match']:
            print(f"MATCH {result['size'][0]}x{result['size'][1]} ({result['reference_sha256'][:12]})")
        elif result['size_mismatch']:
            print(f"SIZE MISMATCH ref={result['reference_size']} cand={result['candidate_size']}")
        else:
            print(f"DIFF {result['diff_pixels']}/{result['total_pixels']} px ({result['diff_percent']}%), "
                  f"max_delta={result['max_channel_delta']}, bbox={result['bbox']}")
    return 0 if result['exact_match'] else 1


if __name__ == '__main__':
    sys.exit(main())
