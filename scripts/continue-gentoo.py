#!/usr/bin/env python3
"""Resume the local build or collect a native ARM64 worker before assembly."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

PROJECT = Path(__file__).resolve().parents[1]
UNIT = 'vermeer-gentoo-build'


def run(argv, **kwargs):
    print('+', shlex.join(str(value) for value in argv), flush=True)
    return subprocess.run([str(value) for value in argv], check=True, **kwargs)


def active(unit):
    return subprocess.run(['systemctl', '--user', 'is-active', '--quiet', unit]).returncode == 0


def start_unit(unit, command, work, log):
    if active(unit):
        print('Already running:', unit)
        return
    loaded = subprocess.run(['systemctl', '--user', 'show', unit, '-p', 'LoadState', '--value'],
                            capture_output=True, text=True).stdout.strip()
    if loaded == 'loaded':
        subprocess.run(['systemctl', '--user', 'reset-failed', unit], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if subprocess.run(['systemctl', '--user', 'start', unit]).returncode == 0:
            return
    run(['systemd-run', '--user', '--unit=' + unit, '--collect', '--property=WorkingDirectory=' + str(PROJECT),
         '--property=StandardOutput=append:' + str(work / log), '--property=StandardError=inherit', *command])


def ssh(worker):
    return ['ssh', '-F', worker['ssh_config'], '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', worker['host'], 'python3 -']


def remote(worker, body):
    return json.loads(subprocess.check_output(ssh(worker), input=body, text=True, timeout=30))


def query(worker):
    return remote(worker, f'''import json,subprocess
from pathlib import Path
p=Path({worker['remote_project']!r})
assert (p/'.vermeer-native-rootfs').is_file()
w=p/'build/gentoo-image'
service=subprocess.run(['systemctl','is-active','--quiet','vermeer-gentoo-native']).returncode==0
state=json.loads((w/'state.json').read_text())
logs=sorted((w/'logs').glob('*native-*.log'))
tail=logs[-1].read_text(errors='replace').splitlines()[-8:] if logs else []
print(json.dumps({{'active':service,'completed':state['completed'],'configuration':state['configuration'],
                  'result':(w/'native-result.json').is_file(),'tail':tail}}))
''')


def start_remote(worker):
    return remote(worker, f'''import json,subprocess,sys,shutil
from pathlib import Path
p=Path({worker['remote_project']!r})
assert (p/'.vermeer-native-rootfs').is_file()
hosts={worker['host_address']!r}+':3633/9 localhost/'+str({int(worker.get('local_slots', 3))})
subprocess.run(['systemd-run','--unit=vermeer-gentoo-native','--collect',
 '--property=WorkingDirectory='+str(p),'--property=StandardOutput=append:'+str(p/'build/gentoo-image/native-pipeline.log'),
 '--property=StandardError=inherit','--property=Nice=5','--property=MemoryHigh=8G',
 '--setenv=VERMEER_DISTCC=1','--setenv=VERMEER_DISTCC_HOSTS='+hosts,
 shutil.which('systemd-inhibit'),'--what=sleep','--mode=block','--who=Gentoo source build',
 '--why=Native ARM64 rootfs compilation',sys.executable,str(p/'scripts/native-gentoo-worker.py')],check=True)
print(json.dumps({{'started':True}}))
''')


def mapped(argv):
    prefix = [] if os.geteuid() == 0 else ['unshare', '--user', '--map-auto', '--map-root-user']
    run([*prefix, *argv])


def collect(worker, work, marker, require_complete=True):
    root = work / 'root-tree/@'
    if root.is_symlink() or not root.resolve().is_relative_to(work.resolve()):
        raise ValueError('Invalid local rootfs directory')
    with (work / 'build.lock').open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        transport = shlex.join(['ssh', '-F', worker['ssh_config'], '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8'])
        origin = worker['host'] + ':' + worker['remote_project'] + '/build/gentoo-image/'
        run(['rsync', '-a', '--protect-args', '--rsh=' + transport,
             origin + 'state.json', work / 'state.json.native'])
        state = json.loads((work / 'state.json.native').read_text())
        old = json.loads((work / 'state.json').read_text())
        if state['configuration'] != old['configuration']:
            raise ValueError('Native checkpoint does not match this rootfs configuration')
        if require_complete and not {'packages', 'flatpak'} <= set(state['completed']):
            raise ValueError('The native package phases have not finished')
        backup = work / 'native-backup' / time.strftime('%Y%m%d-%H%M%S')
        backup.parent.mkdir(exist_ok=True)
        mapped(['cp', '-a', '--reflink=auto', root, backup])
        # Only the dedicated local build tree is reconciled. Keep its previous
        # version outside root-tree so it cannot enter the filesystem image.
        options = '-aHAXz' if require_complete else '-aHAX'
        filters = ['--exclude=/var/tmp/portage/***'] if require_complete else []
        mapped(['rsync', options, '--numeric-ids', '--protect-args', '--delete-delay',
                '--info=progress2', *filters,
                '--rsh=' + transport, origin + 'root-tree/@/', str(root) + '/'])
        run(['rsync', '-az', '--protect-args', '--rsh=' + transport,
             origin + 'logs/', str(work / 'logs') + '/'])
        (work / 'state.json.native').replace(work / 'state.json')
        worker['phase'] = 'collected' if require_complete else 'returned-to-pc'
        worker['collected'] = time.time()
        marker.write_text(json.dumps(worker, indent=2) + '\n')
        marker.replace(work / 'native-worker-last.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=['start', 'status', 'controller', 'pc', 'pc-controller'], default='start')
    local = PROJECT / 'config.gentoo-image.local.json'
    parser.add_argument('--config', type=Path, default=local if local.exists() else PROJECT / 'gentoo-image.example.json')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work = (PROJECT / config['work_dir']).resolve()
    if work == PROJECT or not work.is_relative_to(PROJECT):
        raise ValueError('Invalid build directory')
    marker = work / 'native-worker.json'
    worker = json.loads(marker.read_text()) if marker.exists() else None
    if worker:
        path = Path(worker['remote_project'])
        if not path.is_absolute() or not path.is_relative_to('/var/tmp') or '..' in path.parts or path == Path('/var/tmp'):
            raise ValueError('Native worker must have its own directory under /var/tmp')
    if args.action == 'status':
        if worker:
            print(json.dumps(query(worker), indent=2))
        else:
            print((work / 'state.json').read_text())
        return
    if args.action in ('start', 'pc'):
        if args.action == 'pc' and active(UNIT):
            command_line = subprocess.check_output(['systemctl', '--user', 'show', UNIT,
                '-p', 'ExecStart', '--value'], text=True)
            if not worker or ' pc-controller ' in command_line:
                print('The PC build or return transfer is already running.')
                return
            run(['systemctl', '--user', 'stop', UNIT])
        action = 'pc-controller' if args.action == 'pc' else 'controller'
        command = [sys.executable, str(PROJECT / 'scripts/continue-gentoo.py'), action, '--config', str(args.config.resolve())]
        start_unit(UNIT, command, work, 'pipeline-controller.log')
        return
    if worker and args.action == 'pc-controller':
        stopped = remote(worker, f'''import json,subprocess
from pathlib import Path
p=Path({worker['remote_project']!r})
assert (p/'.vermeer-native-rootfs').is_file()
if subprocess.run(['systemctl','is-active','--quiet','vermeer-gentoo-native']).returncode==0:
    subprocess.run(['systemctl','stop','vermeer-gentoo-native'],check=True)
active=subprocess.run(['systemctl','is-active','--quiet','vermeer-gentoo-native']).returncode==0
assert not active
print(json.dumps({{'stopped':True}}))
''')
        print(json.dumps(stopped), flush=True)
        collect(worker, work, marker, require_complete=False)
        subprocess.run(['systemctl', '--user', 'stop', 'vermeer-gentoo-compiler'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        worker = None
    if worker:
        start_unit('vermeer-gentoo-compiler', [sys.executable, str(PROJECT / 'scripts/run-gentoo-offload.py'),
                   '--server-only', '--listen', worker['host_address'], '--allow', worker['worker_address'],
                   '--config', str(args.config.resolve())], work, 'compiler-controller.log')
        status = query(worker)
        if not status['active'] and not status['result']:
            start_remote(worker)
        failures = 0
        while True:
            try:
                status = query(worker)
                failures = 0
            except (OSError, subprocess.SubprocessError):
                failures += 1
                print('Waiting for the native worker connection; attempt', failures, flush=True)
                time.sleep(30)
                continue
            print(json.dumps(status), flush=True)
            if not status['active']:
                if not status['result']:
                    raise SystemExit('Native worker stopped; inspect its latest phase log before resuming')
                break
            time.sleep(30)
        collect(worker, work, marker)
        run(['systemctl', '--user', 'stop', 'vermeer-gentoo-compiler'])
    run([sys.executable, PROJECT / 'scripts/run-gentoo-offload.py', 'all', '--config', args.config.resolve()])


if __name__ == '__main__':
    main()
