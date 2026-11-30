#!/usr/bin/env python3
"""Build Gentoo packages natively in a separate ARM64 rootfs directory."""
import argparse
import fcntl
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

PROJECT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=PROJECT / 'config.gentoo-image.local.json')
    args = parser.parse_args()
    if platform.machine() != 'aarch64':
        raise SystemExit('Run this worker on the ARM64 build device')
    config = json.loads(args.config.read_text())
    work = (PROJECT / config['work_dir']).resolve()
    if work == PROJECT or not work.is_relative_to(PROJECT):
        raise ValueError('Invalid native work directory')
    with (work / 'build.lock').open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        for phase in ('packages', 'flatpak'):
            state = json.loads((work / 'state.json').read_text())
            if phase in state['completed']:
                continue
            logs = work / 'logs'
            logs.mkdir(exist_ok=True)
            log = logs / (time.strftime('%Y%m%d-%H%M%S') + '-native-' + phase + '.log')
            print('Native phase:', phase, 'Log:', log, flush=True)
            command = ['unshare', '--mount', '--pid', '--uts', '--ipc', '--fork', '--kill-child',
                       '--propagation', 'private', sys.executable, str(PROJECT / 'scripts/gentoo-rootfs.py'),
                       phase, '--config', str(args.config.resolve()), '--inside-namespace']
            with log.open('wb') as output:
                subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, check=True)
        result = work / 'native-result.json'
        temporary = result.with_suffix('.new')
        temporary.write_text(json.dumps({'completed': ['packages', 'flatpak'], 'architecture': platform.machine(),
                                         'emulated': False, 'finished': time.time()}, indent=2) + '\n')
        temporary.replace(result)
        print('Native package phases completed; assembly continues on the build PC.', flush=True)


if __name__ == '__main__':
    main()
