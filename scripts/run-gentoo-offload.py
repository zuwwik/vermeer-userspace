#!/usr/bin/env python3
"""Run the resumable Gentoo build with a private, local compiler server."""
import argparse
import fcntl
import json
import ipaddress
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from compiler_offload import PROJECT, TOOLS, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    local = PROJECT / 'config.gentoo-image.local.json'
    parser.add_argument('phase', default='all', nargs='?')
    parser.add_argument('--config', type=Path, default=local if local.exists() else PROJECT / 'gentoo-image.example.json')
    parser.add_argument('--server-only', action='store_true', help='Serve the matching compiler to a native ARM64 worker')
    parser.add_argument('--listen', default='127.0.0.1', help='Specific private address for the temporary compiler server')
    parser.add_argument('--allow', action='append', help='Allowed worker address (defaults to localhost)')
    args = parser.parse_args()
    allowed = args.allow or ['127.0.0.1']
    for address in (args.listen, *allowed):
        value = ipaddress.IPv4Address(address)
        if value.is_unspecified or value.is_multicast or not value.is_private:
            parser.error('Use specific private IPv4 addresses for compiler access')
    config = json.loads(args.config.read_text())
    work = (PROJECT / config['work_dir']).resolve()
    if work == PROJECT or not work.is_relative_to(PROJECT):
        raise ValueError('work_dir must stay in its dedicated project directory')
    tool_lock = (TOOLS / 'compiler-offload.lock').open('a')
    fcntl.flock(tool_lock.fileno(), fcntl.LOCK_SH | fcntl.LOCK_NB)
    validate(work / 'root-tree/@')
    environment = dict(os.environ, PATH=str(TOOLS / 'distcc-offload/server-bin') + ':/usr/bin:/bin')
    # A second server must never silently serve a different compiler on this port.
    with socket.socket() as check:
        check.bind((args.listen, 3633))
    log = (work / 'compiler-server.log').open('a')
    access = [item for address in allowed for item in ('--allow', address)]
    server = subprocess.Popen([str(TOOLS / 'distcc-offload/host/bin/distccd'), '--daemon', '--no-detach',
        '--listen', args.listen, *access, '--port', '3633',
        '--jobs', str(int(config['make_jobs'])), '--log-stderr', '--log-level', 'info'],
        env=environment, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    build = None
    previous_handler = signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        for attempt in range(100):
            if server.poll() is not None:
                raise RuntimeError('Local compiler server exited; inspect compiler-server.log')
            listeners = [line.split() for line in Path('/proc/net/tcp').read_text().splitlines()[1:]]
            listen_hex = ipaddress.IPv4Address(args.listen).packed[::-1].hex().upper() + ':0E31'
            if any(line[1] == listen_hex and line[3] == '0A' for line in listeners):
                break
            time.sleep(0.05)
        else:
            raise RuntimeError('Local compiler server did not become ready')
        if args.server_only:
            while True:
                if server.poll() is not None:
                    raise RuntimeError('Compiler server exited')
                time.sleep(1)
        build_env = dict(os.environ, VERMEER_DISTCC='1')
        build = subprocess.Popen([sys.executable, str(PROJECT / 'scripts/gentoo-rootfs.py'), args.phase,
                                  '--config', str(args.config.resolve())], env=build_env, start_new_session=True)
        return build.wait()
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
        for process in (build, server):
            if process is not None and process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
        log.close()
        tool_lock.close()


if __name__ == '__main__':
    raise SystemExit(main())
