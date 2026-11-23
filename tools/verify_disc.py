#!/usr/bin/env python3
"""Verify that a Saturn .cue or .zip disc image matches a supported Astal (USA) pressing (1S, 2S, or 3S)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile


ASTAL_USA_TRACK1_SHA256 = '7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0'

SUPPORTED_USA_PRESSINGS = {
    '1S': (ASTAL_USA_TRACK1_SHA256, 'acc51add11ebb6c00c5e301b328171de12a3b22419dc6e03320cc4c72cee5130'),
    '2S': (ASTAL_USA_TRACK1_SHA256, '78ce7735aa40496b25f107b0fd8ff4bb894c109f06625e7cdad0a949ee0666bf'),
    '3S': (ASTAL_USA_TRACK1_SHA256, 'f183038bcb718d53055a2345ab6b169ce963d8fc3f3f39c8904c6cd8afa84e81'),
}

# Backwards-compatible alias
CANONICAL_3S_TRACKS = SUPPORTED_USA_PRESSINGS['3S']


def parse_cue_track_names(cue_text):
    tracks = []
    for line in cue_text.splitlines():
        match = re.match(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+', line, re.IGNORECASE)
        if match:
            tracks.append(match.group(1) or match.group(2))
    return tracks


def parse_cue_tracks(cue_path):
    """Extract ordered FILE paths from a .cue sheet relative to its directory."""
    cue = Path(cue_path)
    return [cue.parent / name for name in parse_cue_track_names(cue.read_text(encoding='utf-8', errors='replace'))]


def sha256_stream(handle):
    digest = hashlib.sha256()
    while chunk := handle.read(1024 * 1024):
        digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path):
    with Path(path).open('rb') as handle:
        return sha256_stream(handle)


def _match_hashes(hashes, pressings):
    t1_sha = hashes[0]['sha256']
    t2_sha = hashes[1]['sha256']
    any_t1 = False
    for name, (exp_t1, exp_t2) in pressings.items():
        if t1_sha == exp_t1:
            any_t1 = True
            if t2_sha == exp_t2:
                return {
                    'ok': True,
                    'pressing': name,
                    'reason': f'Astal (USA) ({name}) verified (Track 1 and Track 2 SHA-256 match).',
                    'tracks': hashes,
                }
    if any_t1:
        return {
            'ok': False,
            'pressing': None,
            'reason': 'Track 1 matches Astal (USA), but Track 2 does not match a known Astal (USA) pressing (1S, 2S, or 3S).',
            'tracks': hashes,
        }
    return {
        'ok': False,
        'pressing': None,
        'reason': 'Disc Track 1 does not match Astal (USA) (1S, 2S, or 3S).',
        'tracks': hashes,
    }


def verify_zip(zip_path, pressings=None):
    """Verify a .zip archive containing a 2-track Astal (USA) (1S/2S/3S) BIN/CUE image."""
    zp = Path(zip_path)
    if not zp.is_file():
        return {'ok': False, 'pressing': None, 'reason': f'Missing .zip file: {zp}', 'tracks': []}
    pressings = pressings or SUPPORTED_USA_PRESSINGS
    with zipfile.ZipFile(zp) as zf:
        names = zf.namelist()
        cues = [n for n in names if n.lower().endswith('.cue')]
        if not cues:
            return {'ok': False, 'pressing': None, 'reason': f'ZIP archive has no .cue sheet: {zp.name}', 'tracks': []}
        cue_name = cues[0]
        cue_text = zf.read(cue_name).decode('utf-8', errors='replace')
        track_names = parse_cue_track_names(cue_text)
        if len(track_names) != 2:
            return {
                'ok': False,
                'pressing': None,
                'reason': f'Expected 2 tracks in {cue_name}, found {len(track_names)}.',
                'tracks': [],
            }
        hashes = []
        by_basename = {Path(n).name: n for n in names}
        for idx, tname in enumerate(track_names, 1):
            member = tname if tname in names else by_basename.get(Path(tname).name)
            if not member:
                return {'ok': False, 'pressing': None, 'reason': f'Missing Track {idx} ({tname}) in ZIP.', 'tracks': hashes}
            with zf.open(member) as handle:
                hashes.append({'track': idx, 'file': Path(member).name, 'sha256': sha256_stream(handle)})
    return _match_hashes(hashes, pressings)


def verify_cue(cue_path, expected_tracks=None, pressings=None):
    """Verify a .cue (or .zip) against supported Astal (USA) pressings (1S, 2S, 3S)."""
    target = Path(cue_path)
    if expected_tracks is not None:
        pressings = {'3S': expected_tracks}
    elif pressings is None:
        pressings = SUPPORTED_USA_PRESSINGS

    if target.suffix.lower() == '.zip':
        return verify_zip(target, pressings=pressings)

    if not target.is_file():
        return {'ok': False, 'pressing': None, 'reason': f'Missing .cue file: {target}', 'tracks': []}

    tracks = parse_cue_tracks(target)
    if len(tracks) != 2:
        return {
            'ok': False,
            'pressing': None,
            'reason': f'Expected 2 tracks in {target.name}, found {len(tracks)}. Supported pressings: Astal (USA) (1S, 2S, 3S).',
            'tracks': [],
        }

    hashes = []
    for idx, track_path in enumerate(tracks, 1):
        if not track_path.is_file():
            return {
                'ok': False,
                'pressing': None,
                'reason': f'Missing Track {idx} file: {track_path}',
                'tracks': hashes,
            }
        hashes.append({'track': idx, 'file': track_path.name, 'sha256': sha256_file(track_path)})

    return _match_hashes(hashes, pressings)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('disc', type=Path, help='.cue or .zip disc image')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    result = verify_cue(args.disc)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        prefix = 'OK' if result['ok'] else 'ERROR'
        print(f"{prefix}: {result['reason']}")
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
