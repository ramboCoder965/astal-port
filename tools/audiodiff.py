#!/usr/bin/env python3
"""Compare two 16-bit PCM audio files (.wav or raw signed LE stereo .pcm)."""
import argparse
import array
import json
import math
from pathlib import Path
import sys
import wave


def load_audio(path, raw_rate=44100, raw_channels=2):
    """Load a .wav or raw s16le .pcm file and return (samples_array, rate, channels)."""
    p = Path(path)
    if p.suffix.lower() == '.wav':
        with wave.open(str(p), 'rb') as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            rate = wf.getframerate()
            nframes = wf.getnframes()
            if sampwidth != 2:
                raise ValueError(f'{p}: expected 16-bit PCM, got {sampwidth * 8}-bit')
            raw = wf.readframes(nframes)
    else:
        channels = raw_channels
        rate = raw_rate
        raw = p.read_bytes()
        frame_bytes = 2 * channels
        usable = (len(raw) // frame_bytes) * frame_bytes
        raw = raw[:usable]

    samples = array.array('h')
    samples.frombytes(raw)
    if sys.byteorder != 'little':
        samples.byteswap()
    return samples, rate, channels


def audio_stats(samples, rate, channels):
    total_samples = len(samples)
    frames = total_samples // channels if channels else 0
    if total_samples == 0:
        return {
            'frames': 0,
            'channels': channels,
            'sample_rate': rate,
            'duration_s': 0.0,
            'rms': 0.0,
            'peak': 0.0,
            'nonzero_frames': 0,
            'first_nonzero_frame': None,
        }

    sum_sq = 0
    peak = 0
    nonzero_frames = 0
    first_nz = None
    for f in range(frames):
        base = f * channels
        frame_nz = False
        for c in range(channels):
            v = samples[base + c]
            av = -v if v < 0 else v
            if av:
                frame_nz = True
            if av > peak:
                peak = av
            sum_sq += v * v
        if frame_nz:
            nonzero_frames += 1
            if first_nz is None:
                first_nz = f

    rms = math.sqrt(sum_sq / total_samples) / 32768.0
    return {
        'frames': frames,
        'channels': channels,
        'sample_rate': rate,
        'duration_s': round(frames / rate, 4) if rate else 0.0,
        'rms': round(rms, 6),
        'peak': round(peak / 32768.0, 6),
        'nonzero_frames': nonzero_frames,
        'first_nonzero_frame': first_nz,
    }


def compare_audio(ref_path, cand_path, raw_rate=44100, raw_channels=2):
    ref_s, ref_rate, ref_ch = load_audio(ref_path, raw_rate, raw_channels)
    cand_s, cand_rate, cand_ch = load_audio(cand_path, raw_rate, raw_channels)
    ref_st = audio_stats(ref_s, ref_rate, ref_ch)
    cand_st = audio_stats(cand_s, cand_rate, cand_ch)

    if ref_ch != cand_ch or ref_rate != cand_rate:
        return {
            'exact_match': False,
            'format_mismatch': True,
            'reference': ref_st,
            'candidate': cand_st,
        }

    overlap = min(len(ref_s), len(cand_s))
    exact_len = len(ref_s) == len(cand_s)
    if overlap == 0:
        return {
            'exact_match': exact_len,
            'format_mismatch': False,
            'overlap_frames': 0,
            'max_sample_delta': 0,
            'mean_abs_delta': 0.0,
            'rms_diff': 0.0,
            'correlation': None,
            'reference': ref_st,
            'candidate': cand_st,
        }

    max_delta = 0
    sum_abs = 0
    sum_diff_sq = 0
    dot = 0
    ref_sq = 0
    cand_sq = 0
    for i in range(overlap):
        a = ref_s[i]
        b = cand_s[i]
        d = abs(a - b)
        if d > max_delta:
            max_delta = d
        sum_abs += d
        sum_diff_sq += d * d
        dot += a * b
        ref_sq += a * a
        cand_sq += b * b

    denom = math.sqrt(ref_sq * cand_sq)
    corr = round(dot / denom, 6) if denom > 0 else None
    return {
        'exact_match': exact_len and max_delta == 0,
        'format_mismatch': False,
        'overlap_frames': overlap // ref_ch,
        'max_sample_delta': max_delta,
        'mean_abs_delta': round(sum_abs / overlap, 4),
        'rms_diff': round(math.sqrt(sum_diff_sq / overlap) / 32768.0, 6),
        'correlation': corr,
        'reference': ref_st,
        'candidate': cand_st,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--raw-rate', type=int, default=44100)
    parser.add_argument('--raw-channels', type=int, default=2)
    parser.add_argument('--stats-only', action='store_true', help='exit 0 after printing stats/comparison')
    parser.add_argument('--json', dest='json_out', help='write JSON report to path (or "-" for stdout)')
    args = parser.parse_args(argv)

    result = compare_audio(args.reference, args.candidate, args.raw_rate, args.raw_channels)
    if args.json_out == '-':
        print(json.dumps(result, indent=2))
    else:
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(result, indent=2) + '\n')
        r, c = result['reference'], result['candidate']
        print(f"REF : {r['frames']} frames ({r['duration_s']}s) rms={r['rms']} peak={r['peak']} first_nz={r['first_nonzero_frame']}")
        print(f"CAND: {c['frames']} frames ({c['duration_s']}s) rms={c['rms']} peak={c['peak']} first_nz={c['first_nonzero_frame']}")
        if not result.get('format_mismatch'):
            print(f"DIFF: exact={result['exact_match']} overlap={result['overlap_frames']} max_delta={result['max_sample_delta']} rms_diff={result['rms_diff']} corr={result['correlation']}")
    return 0 if (args.stats_only or result['exact_match']) else 1


if __name__ == '__main__':
    sys.exit(main())
