#!/usr/bin/env python3
"""Write build options without evaluating shell configuration."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT / 'config.json')
    p.add_argument('--libc', choices=['glibc', 'musl'])
    p.add_argument('--sysroot')
    p.add_argument('--cross-compile')
    p.add_argument('--interactive', action='store_true')
    a = p.parse_args()
    c = json.loads((ROOT / 'config.example.json').read_text())
    if a.interactive:
        for key in ('libc', 'init', 'cross_compile', 'sysroot', 'libdir', 'jobs'):
            value = input(f'{key} [{c[key]}]: ').strip()
            if value:
                c[key] = int(value) if key == 'jobs' else value
    for key in ('libc', 'sysroot', 'cross_compile'):
        if getattr(a, key):
            c[key] = getattr(a, key)
    if c['libc'] not in ('glibc', 'musl') or c['init'] not in ('systemd', 'openrc', 'runit', 'none'):
        p.error('Unsupported libc/init')
    c['build_dir'] = f"build/{c['libc']}-{c['init']}"
    c['output'] = f"output/{c['libc']}-{c['init']}"
    a.output.write_text(json.dumps(c, indent=2) + '\n')
    print(a.output)


if __name__ == '__main__':
    main()
