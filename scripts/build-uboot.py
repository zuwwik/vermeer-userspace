#!/usr/bin/env python3
"""Build the pinned, tested Linux-only U-Boot profile without flashing."""
import argparse
import json
from pathlib import Path
import subprocess
from build import Build, ROOT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, default=ROOT / 'config.json')
    p.add_argument('--mkbootimg', type=Path, help='Defaults to the pinned AOSP tool')
    a = p.parse_args()
    b = Build(json.loads(a.config.read_text()))
    b.work.mkdir(parents=True, exist_ok=True)
    source = b.source('u-boot')
    # The packager records its Git revision and dirtiness. Restore the pinned
    # Git index in this dedicated exported tree, never in a user's checkout.
    if not (source / '.git').exists():
        subprocess.run(['git', '-C', str(source), 'init', '-q'], check=True)
        subprocess.run(['git', '-C', str(source), 'fetch', '-q', '--depth=1',
                        str(b.sources / 'u-boot'), b.lock['u-boot']['revision']], check=True)
        # git archive honors export-ignore and tar's data filter normalizes
        # symlinks. Check out this generated tree exactly before provenance checks.
        subprocess.run(['git', '-C', str(source), 'reset', '--hard', '-q', 'FETCH_HEAD'], check=True)
    revision = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != b.lock['u-boot']['revision']:
        raise ValueError('U-Boot source revision differs from sources.lock')
    if subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'], text=True).strip():
        raise ValueError('Commit source changes and update sources.lock before packaging U-Boot')
    mkbootimg = a.mkbootimg.resolve() if a.mkbootimg else b.source('mkbootimg') / 'mkbootimg.py'
    dist = b.output / 'u-boot'
    if (dist / 'manifest.json').exists():
        manifest = json.loads((dist / 'manifest.json').read_text())
        if manifest.get('source_commit') == revision and not manifest.get('source_dirty'):
            subprocess.run(['sha256sum', '--check', '--status', 'SHA256SUMS'], cwd=dist, check=True)
            print('Verified existing U-Boot package:', dist)
            return
        raise ValueError('Preserve the previous U-Boot output before building a different revision')
    subprocess.run(['python3', str(source / 'tools/vermeer/build.py'),
                    '--mkbootimg', str(mkbootimg), '--cross-compile', b.prefix,
                    '--jobs', b.jobs, '--output', str(b.work / 'u-boot'),
                    '--dist', str(dist)], check=True)


if __name__ == '__main__':
    main()
