#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One-shot desktop controls; no polling service or sensor subscription."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

LED = Path('/sys/class/leds/white:flash-0')


def output():
    config = json.loads(subprocess.check_output(['kscreen-doctor', '-j'], text=True))
    return next(x for x in config['outputs']
                if x['connected'] and x['enabled'] and x['name'].startswith('DSI-'))


def status():
    screen = output()
    return {'torch': int((LED / 'brightness').read_text()) > 0,
            'rotation': screen.get('autoRotatePolicy', 0) != 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['status', 'torch', 'rotation'])
    args = parser.parse_args()
    try:
        if args.action == 'torch':
            current = int((LED / 'brightness').read_text())
            maximum = int((LED / 'max_brightness').read_text())
            (LED / 'brightness').write_text(str(0 if current else max(1, maximum * 40 // 100)))
        elif args.action == 'rotation':
            screen = output()
            policy = 'never' if screen.get('autoRotatePolicy', 0) else 'always'
            subprocess.run(['kscreen-doctor',
                            f'output.{screen["name"]}.autoRotatePolicy.{policy}'],
                           check=True, stdout=subprocess.DEVNULL)
        print(json.dumps(status()))
    except (OSError, ValueError, StopIteration, subprocess.SubprocessError) as error:
        print(json.dumps({'error': str(error)}))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
