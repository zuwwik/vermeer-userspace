#!/usr/bin/env python3
"""Read-only device checks. Presence is not a functional hardware test."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--json', action='store_true')
    p.add_argument('--journal-hours', type=int, default=9)
    p.add_argument('--interactive', choices=['fingerprint', 'audio', 'sensors', 'haptics'])
    a = p.parse_args()
    results = []
    def result(name, state, detail):
        results.append({'check': name, 'status': state, 'detail': detail})
    def command(name, argv):
        if not shutil.which(argv[0]):
            result(name, 'NOT_TESTED', 'Missing command: ' + argv[0]); return
        try:
            r = subprocess.run(argv, text=True, capture_output=True, timeout=12)
            state = 'PASS' if r.returncode == 0 else 'WARNING'
            detail = (r.stdout + r.stderr).strip()
            if name == 'failed-units' and r.stdout.strip():
                state = 'FAIL'
            if name == 'kernel-errors' and detail and detail != '-- No entries --':
                state = 'WARNING'
                fatal = [line for line in detail.splitlines() if re.search(
                    r'Kernel panic|BUG:|watchdog timeout|Synchronous Abort|Fatal error|remoteproc.*crash|GMU.*fault', line, re.I)]
                if fatal:
                    state = 'FAIL'
                    detail = '\n'.join(fatal)[-4000:] + '\nRecent warnings:\n' + detail[-1500:]
            if name == 'sleep-inhibitors' and any(line.rstrip().endswith('block') and
                    (' sleep ' in line or ' sleep:' in line) for line in detail.splitlines()):
                state = 'WARNING'
            if name == 'usb-enumeration' and not detail:
                state = 'NOT_TESTED'
                detail = 'No enumerated USB devices; test with the intended cable/role/device'
            result(name, state, detail[-6000:])
        except subprocess.TimeoutExpired:
            result(name, 'WARNING', 'Timed out')
    compatible = Path('/proc/device-tree/compatible')
    if not compatible.exists() or b'xiaomi,vermeer' not in compatible.read_bytes().split(b'\0'):
        result('device', 'NOT_SUPPORTED', 'Not running on Vermeer; no hardware checks performed')
    else:
        result('device', 'PASS', 'xiaomi,vermeer')
        command('kernel', ['uname', '-a'])
        for name, path in [('gpu', '/dev/dri/renderD128'), ('iris-decode', '/dev/video0'),
                           ('iris-encode', '/dev/video1'), ('ssc', '/dev/fastrpc-adsp'),
                           ('qtee', '/dev/tee0'), ('fingerprint', '/dev/goodix_fp'),
                           ('camera-loopback', '/dev/video42')]:
            result(name, 'NOT_TESTED' if Path(path).exists() else 'WARNING',
                   path + (' present; requires functional test' if Path(path).exists() else ' absent'))
        command('failed-units', ['systemctl', '--failed', '--no-pager', '--plain', '--no-legend'])
        command('sleep-inhibitors', ['systemd-inhibit', '--list', '--no-pager'])
        command('kernel-errors', ['journalctl', '-k', '-p', 'warning', '--since',
                                 str(max(1, a.journal_hours)) + ' hours ago', '--no-pager'])
        command('remoteproc', ['sh', '-c', 'for d in /sys/class/remoteproc/*; do cat "$d/name" "$d/state"; done'])
        stats = Path('/sys/kernel/debug/suspend_stats')
        result('suspend', 'NOT_TESTED', stats.read_text() if stats.exists() else 'debugfs suspend_stats unavailable')
        for name, argv in (
            ('network-configuration', ['nmcli', 'device', 'status']),
            ('routes', ['ip', 'route']),
            ('bluetooth-controller', ['bluetoothctl', 'show']),
            ('alsa-cards', ['aplay', '-l']),
            ('pipewire-user', ['wpctl', 'status']),
            ('vulkan-enumeration', ['vulkaninfo', '--summary']),
            ('usb-enumeration', ['lsusb', '-t'])):
            if name == 'pipewire-user' and os.geteuid() == 0:
                result(name, 'NOT_TESTED', 'Run wpctl status as the desktop user; root has another runtime/session')
                continue
            command(name, argv)
        for name in ('iio-sensor-proxy', 'hexagonrpcd-adsp-rootpd',
                     'hexagonrpcd-adsp-sensorspd', 'waydroid-container'):
            command('service-' + name, ['systemctl', 'is-active', name])
        power = {p.parent.name: p.read_text() for p in Path('/sys/class/power_supply').glob('*/uevent')}
        result('battery-charging', 'NOT_TESTED', json.dumps(power) if power else 'No power_supply data')
        for name in ('qcom/sm8550/a740_zap.mbn', 'qcom/vpu/vpu30_4v.mbn', 'qcom/sm8550/aw882xx_acf.bin'):
            base = Path('/sys/module/firmware_class/parameters/path')
            extra = base.read_text().strip() if base.exists() else ''
            found = next((str(p / name) for p in [Path('/lib/firmware'), Path('/usr/lib/firmware'),
                          *([Path(extra)] if extra else [])] if (p / name).is_file()), None)
            result('firmware-' + name, 'PASS' if found else 'WARNING', found or 'Not found in static/active firmware paths')
        result('functional-tests', 'NOT_TESTED',
               'Enumeration/service success does not prove sound, camera frames, sensors, fingerprint, charge rate or video decoding.')
        if a.interactive:
            print('Active test:', a.interactive, '(no enrollment or persistent configuration changes)')
            if input('Type yes to start: ').strip() == 'yes':
                tests = {'fingerprint': ['fprintd-verify'], 'audio': ['speaker-test', '-c', '2', '-t', 'wav', '-l', '1'],
                         'sensors': ['timeout', '8', 'monitor-sensor'],
                         'haptics': ['vermeer-haptics', 'rumble', '80', '30']}
                command('interactive-' + a.interactive, tests[a.interactive])
            else:
                result('interactive-' + a.interactive, 'DISABLED', 'User skipped the active test')
    if a.json:
        print(json.dumps(results, indent=2))
    else:
        for item in results:
            print(item['status'], item['check'] + ':', item['detail'])
    return 1 if any(x['status'] == 'FAIL' for x in results) else 0


if __name__ == '__main__':
    raise SystemExit(main())
