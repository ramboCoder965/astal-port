#!/usr/bin/env python3
"""Union satrecomp block databases by (address, exact code bytes)."""
import argparse
from pathlib import Path
import re
import sys

HEADER = '# satrecomp block database: address, code bytes'
RECORD_RE = re.compile(r'^([0-9a-fA-F]{8})\s+([0-9a-fA-F]+)$')


def load_records(paths):
    records = {}
    for path in paths:
        for line_no, raw in enumerate(Path(path).read_text().splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            match = RECORD_RE.fullmatch(line)
            if not match or len(match[2]) % 2 != 0:
                raise ValueError(f'{path}:{line_no}: invalid block record: {raw!r}')
            addr = match[1].upper()
            code = match[2].upper()
            records.setdefault(addr, set()).add(code)
    return records


def union_databases(base_path, extra_paths, output_path):
    base = load_records([base_path])
    base_count = sum(len(v) for v in base.values())
    merged = {addr: set(codes) for addr, codes in base.items()}
    for path in extra_paths:
        for addr, codes in load_records([path]).items():
            merged.setdefault(addr, set()).update(codes)
    lines = [HEADER]
    for addr in sorted(merged):
        for code in sorted(merged[addr]):
            lines.append(f'{addr} {code}')
    Path(output_path).write_text('\n'.join(lines) + '\n')
    total = sum(len(v) for v in merged.values())
    multi = sum(1 for v in merged.values() if len(v) > 1)
    return {
        'base_records': base_count,
        'total_records': total,
        'added_records': total - base_count,
        'unique_addresses': len(merged),
        'multi_version_addresses': multi,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('extra', nargs='+', type=Path)
    args = parser.parse_args(argv)
    stats = union_databases(args.base, args.extra, args.output)
    print(
        f"Union complete: {stats['total_records']} records "
        f"(+{stats['added_records']} new) at {stats['unique_addresses']} addresses "
        f"({stats['multi_version_addresses']} with multiple versions)"
    )


if __name__ == '__main__':
    main()
