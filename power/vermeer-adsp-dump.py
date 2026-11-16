#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Save an ADSP devcoredump and nearby kernel log, without restarting hardware."""
import datetime
import os
from pathlib import Path
import re
import subprocess
import sys

LIMIT = 128 * 1024 * 1024


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r'devcd[0-9]+', sys.argv[1]):
        raise SystemExit('Expected a devcoredump device name')
    device = Path('/sys/class/devcoredump') / sys.argv[1]
    failed = (device / 'failing_device').resolve(strict=True)
    if not (failed / 'name').is_file() or (failed / 'name').read_text().strip() != 'adsp':
        return
    destination = Path('/var/lib/vermeer-diagnostics/adsp')
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.umask(0o077)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    prefix = destination / ('adsp-' + stamp)
    temporary = prefix.with_suffix('.partial')
    total = 0
    with (device / 'data').open('rb', buffering=0) as source, temporary.open('xb') as target:
        while block := source.read(1024 * 1024):
            total += len(block)
            if total > LIMIT:
                raise RuntimeError('ADSP dump exceeds the 128 MiB diagnostic limit')
            target.write(block)
        target.flush()
        os.fsync(target.fileno())
    temporary.rename(prefix.with_suffix('.elf'))
    with prefix.with_suffix('.kernel.txt').open('xb') as log:
        subprocess.run(['journalctl', '-k', '-b', '--since=-5min', '--no-pager',
                        '-o', 'short-monotonic'], stdout=log, check=True, timeout=15)
    (device / 'data').write_text('1')
    # Keep a bounded number of this tool's completed captures.
    for old in sorted(destination.glob('adsp-*.elf'))[:-2]:
        old.with_suffix('.kernel.txt').unlink(missing_ok=True)
        old.with_suffix('.smem.json').unlink(missing_ok=True)
        old.unlink()
    print(f'Saved ADSP dump: {prefix.with_suffix(".elf")} ({total} bytes)')


if __name__ == '__main__':
    main()
