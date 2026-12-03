#!/usr/bin/env python3
"""Identify which disc overlay program is resident at 06002000 in high-work-RAM snapshots.

For each candidate *.BIN overlay (extracted from the player's disc) three nontrivial, mutually
disjoint 64-byte spans that occur in no other candidate are chosen; a snapshot "contains" a program
when all three spans are found at their load offsets. Snapshots come from SATRECOMP_RAM_TRACE
(concatenated 1 MiB images) or --dump-ram high.bin. Only offsets and names are reported, no bytes.
"""
import argparse
import json
from pathlib import Path
import sys

RAM = 0x100000
LOAD = 0x2000  # 06002000 - 06000000
SPAN = 64
DEFAULT_NAMES = ('LOG', 'APT', 'BPT', 'CPT', 'TIT') + tuple(
    f'R{n}' for n in ('11 12 13 14 19 21 22 23 24 29 31 33 39 41 42 43 49 51 53 64 91 94 95 96 97').split())


def unique_spans(programs, count=3):
    spans = {}
    for name, data in programs.items():
        others = [d for n, d in programs.items() if n != name]
        chosen = []
        for off in range(0, len(data) - SPAN, SPAN):
            chunk = data[off:off + SPAN]
            if len(set(chunk)) < 16:
                continue
            if any(len(o) > off and o[off:off + SPAN] == chunk for o in others):
                continue
            if any(chunk in o for o in others):
                continue
            chosen.append(off)
            if len(chosen) == count:
                break
        spans[name] = chosen
    return spans


def identify(snapshot, programs, spans):
    found = []
    for name, offs in spans.items():
        data = programs[name]
        if offs and all(snapshot[LOAD + o:LOAD + o + SPAN] == data[o:o + SPAN] for o in offs):
            found.append(name)
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extracted', type=Path, default=Path('work/disc/3S'))
    parser.add_argument('--trace', type=Path, required=True, help='RAM trace or high.bin')
    parser.add_argument('--from-frame', type=int, default=0)
    parser.add_argument('--every', type=int, default=1)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    programs = {n: (args.extracted / f'{n}.BIN').read_bytes() for n in DEFAULT_NAMES}
    spans = unique_spans(programs)
    raw = args.trace.read_bytes()
    rows = []
    for i in range(len(raw) // RAM):
        snap = raw[i * RAM:(i + 1) * RAM]
        rows.append({
            'frame': args.from_frame + i * args.every,
            'mode': int.from_bytes(snap[0xdbb82:0xdbb84], 'big'),
            'state': int.from_bytes(snap[0xdbb84:0xdbb86], 'big'),
            'ordinal': int.from_bytes(snap[0xdbd28:0xdbd2c], 'big'),
            'programs': identify(snap, programs, spans),
        })
    result = {'span_offsets': spans, 'snapshots': rows}
    if args.out:
        args.out.write_text(json.dumps(result, indent=1) + '\n')
    last = None
    for r in rows:
        key = (r['mode'], r['state'], tuple(r['programs']))
        if key != last:
            print(f"f{r['frame']}: mode {r['mode']:02X} state {r['state']:02X} ord {r['ordinal']} -> {','.join(r['programs']) or '-'}")
            last = key
    return 0


if __name__ == '__main__':
    sys.exit(main())
