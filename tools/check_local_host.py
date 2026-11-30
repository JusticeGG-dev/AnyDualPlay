# SPDX-License-Identifier: Apache-2.0
"""Verify two installed host slots on disposable Linux without retaining credentials."""
import argparse
import json
from pathlib import Path
import select
import signal
import subprocess
import sys

from streaming.client import Client


def reply(process, timeout):
    if not select.select([process.stdout], [], [], timeout)[0]:
        raise TimeoutError('host did not respond')
    return json.loads(process.stdout.readline())


def write(process, command):
    process.stdin.write(command + '\n')
    process.stdin.flush()


def check(host=None):
    command = [str(host.resolve())] if host else [sys.executable, '-m', 'streaming.local_host']
    with subprocess.Popen([*command, '--sessions', '2', '--duration', '45'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as process:
        try:
            health = reply(process, 20)
            certificate = Path(health['certificate'])
            clients = [Client(health['url'], certificate) for _ in ('alpha', 'beta')]
            for client, name in zip(clients, ('alpha', 'beta'), strict=True):
                write(process, 'approve ' + name)
                client.pair(reply(process, 5)['code'])
            if clients[0].frame()[0] == clients[1].frame()[0]:
                raise RuntimeError('two installed slots did not return independent frames')
            if any(client.key() != 1 for client in clients):
                raise RuntimeError('installed slots did not route independent input')
            if clients[0].request('/revoke', {})[0] != 200 or clients[0].request('/frame')[0] != 401:
                raise RuntimeError('host did not enforce revocation')
            if clients[1].key() != 2:
                raise RuntimeError('the remaining slot stopped after targeted revocation')
            # Verify the installed host follows the same cleanup path on SIGTERM.
            process.send_signal(signal.SIGTERM)
            if process.wait(timeout=15) or certificate.exists():
                raise RuntimeError('host did not clean up its private runtime on SIGTERM')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    print(json.dumps({'result': 'passed-two-slot-loopback', 'installed_host': host is not None,
                      'signal_cleanup_verified': True, 'credentials_retained': False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path)
    check(parser.parse_args().host)
