#!/usr/bin/env python3
"""Verify that a Saturn .cue disc image matches the sole supported Astal (USA) (3S) pressing."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


CANONICAL_3S_TRACKS = (
    '7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0',
    'f183038bcb718d53055a2345ab6b169ce963d8fc3f3f39c8904c6cd8afa84e81',
)


def parse_cue_tracks(cue_path):
    """Extract ordered FILE paths from a .cue sheet relative to its directory."""
    cue = Path(cue_path)
    tracks = []
    for line in cue.read_text(encoding='utf-8', errors='replace').splitlines():
        match = re.match(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+', line, re.IGNORECASE)
        if match:
            filename = match.group(1) or match.group(2)
            tracks.append(cue.parent / filename)
    return tracks


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def verify_cue(cue_path, expected_tracks=CANONICAL_3S_TRACKS):
    """Verify a .cue sheet against expected Track 1 and Track 2 SHA-256 hashes."""
    cue = Path(cue_path)
    if not cue.is_file():
        return {'ok': False, 'reason': f'Missing .cue file: {cue}', 'tracks': []}

    tracks = parse_cue_tracks(cue)
    if len(tracks) != len(expected_tracks):
        return {
            'ok': False,
            'reason': f'Expected {len(expected_tracks)} tracks in {cue.name}, found {len(tracks)}. Only Astal (USA) (3S) is supported.',
            'tracks': [],
        }

    hashes = []
    for idx, track_path in enumerate(tracks, 1):
        if not track_path.is_file():
            return {
                'ok': False,
                'reason': f'Missing Track {idx} file: {track_path}',
                'tracks': hashes,
            }
        hashes.append({'track': idx, 'file': track_path.name, 'sha256': sha256_file(track_path)})

    t1_ok = hashes[0]['sha256'] == expected_tracks[0]
    t2_ok = hashes[1]['sha256'] == expected_tracks[1]
    if t1_ok and t2_ok:
        return {'ok': True, 'reason': 'Astal (USA) (3S) verified (Track 1 and Track 2 SHA-256 match).', 'tracks': hashes}
    if t1_ok and not t2_ok:
        return {
            'ok': False,
            'reason': 'Track 1 matches Astal (USA), but Track 2 does not match canonical Astal (USA) (3S) (likely 1S or 2S). Only 3S is supported.',
            'tracks': hashes,
        }
    return {
        'ok': False,
        'reason': 'Disc Track 1 does not match Astal (USA) (3S). Only Astal (USA) (3S) is supported.',
        'tracks': hashes,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cue', type=Path)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    result = verify_cue(args.cue)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        prefix = 'OK' if result['ok'] else 'ERROR'
        print(f"{prefix}: {result['reason']}")
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
