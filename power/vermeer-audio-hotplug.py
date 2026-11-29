#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Release stale ALSA handles after a sound-device removal, in the user session."""
import logging
import os
from pathlib import Path
import re
import subprocess


def main():
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    compatible = Path('/proc/device-tree/compatible').read_bytes().split(b'\0')
    if b'xiaomi,vermeer' not in compatible:
        return
    restart = []
    for unit, comm in [('wireplumber.service', 'wireplumber'),
                       ('pipewire.service', 'pipewire')]:
        result = subprocess.run(['systemctl', '--user', 'show', unit,
                                 '--property=MainPID', '--value'],
                                capture_output=True, text=True, timeout=4, check=True)
        pid = int(result.stdout.strip() or '0')
        if not pid:
            continue
        proc = Path('/proc') / str(pid)
        try:
            if proc.stat().st_uid != os.getuid() or (proc / 'comm').read_text().strip() != comm:
                continue
            stale = []
            for fd in (proc / 'fd').iterdir():
                try:
                    target = os.readlink(fd)
                except OSError:
                    continue
                if re.fullmatch(r'/dev/snd/(?:controlC\d+|pcmC\d+D\d+[pc]) \(deleted\)', target):
                    stale.append(target)
            if stale:
                logging.info('ALSA removal: %s retains %s', unit, ', '.join(sorted(set(stale))))
                restart.append(unit)
        except FileNotFoundError:
            continue
    if restart:
        # Do not wait inside a path-triggered service for other user jobs.
        # Restart only processes proven to retain a removed ALSA device.
        subprocess.run(['systemctl', '--user', '--no-block', 'try-restart', *restart],
                       check=True, timeout=4)


if __name__ == '__main__':
    main()
