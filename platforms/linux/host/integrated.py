# SPDX-License-Identifier: Apache-2.0
"""Operator entry point for the bounded systemd, X11, TLS and Freeciv Linux lab."""
import argparse
import base64
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import ssl
import stat
import shutil
import subprocess
import sys
import threading

from core.engine import SessionEngine
from core.session_budget import Budget
from core.saves import SaveStore
from platforms.linux.host.backend import LinuxHostBackend
from platforms.linux.host.controller import HostController, read_worker_record
from streaming.live_h264 import deployed_codec

PROFILE = Budget(65, 640, 0)
H264_PROFILE = Budget(150, 768, 0)


def read_public_certificate(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('expected a regular public certificate')
        data = stream.read(8193)
    if len(data) > 8192:
        raise ValueError('public certificate exceeds the export bound')
    pem = data.decode('ascii').strip()
    if pem.count('-----BEGIN ') != 1 or pem.count('-----END ') != 1:
        raise ValueError('expected one public certificate')
    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(cadata=pem)
        return ssl.DER_cert_to_PEM_cert(ssl.PEM_cert_to_DER_cert(pem))
    except ssl.SSLError as exc:
        raise ValueError('worker certificate could not be exported') from exc


class IntegratedHost:
    def __init__(self, controller, save_directory):
        self.controller = controller
        self.backend = LinuxHostBackend(controller)
        self.engine = SessionEngine(self.backend, controller.capacity)
        self.saves = SaveStore(self.engine, save_directory)
        self.profile = H264_PROFILE if controller.ffmpeg is not None else PROFILE

    def start(self, owner):
        return self.engine.start(owner, self.profile, required={'user', 'cpu', 'ram'})

    def route(self, access):
        self.engine.authorize(access)
        return self.backend.slots[access.session_id]

    def endpoint(self, access):
        slot = self.route(access)
        runtime = self.controller.runtime(slot)
        health = read_worker_record(runtime / 'ready.json')
        port = health['port']
        if type(port) is not int or not 1 <= port <= 65535:
            raise RuntimeError('invalid service endpoint')
        return {'url': f'https://127.0.0.1:{port}', 'certificate': runtime / 'cert.pem'}

    def command(self, access, operation, **options):
        return self.controller.command(self.route(access), operation, **options)

    def create_game_save(self, access, slot, player):
        data = self.command(access, 'game', player=player, timeout=35)
        payload = base64.b64decode(data['save'], validate=True)
        if hashlib.sha256(payload).hexdigest() != data['save_sha256']:
            raise RuntimeError('native save checksum mismatch')
        return self.saves.write(access, slot, payload), data['game_state']

    def restore_game(self, access, slot):
        payload = self.saves.read(access, slot)
        reply = self.command(access, 'game', save=base64.b64encode(payload).decode(), timeout=35)
        return reply['game_state']


@contextmanager
def open_host(save_directory, count, *, ffmpeg=None, network_namespace=None):
    if os.geteuid() or not Path('/run/systemd/system').is_dir() or count not in (2, 4):
        raise RuntimeError('requires an authorized disposable Linux systemd host and two or four slots')
    if ffmpeg is not None and count != 2:
        raise ValueError('H.264 qualification uses the two-slot profile')
    ffmpeg = None if ffmpeg is None else deployed_codec(ffmpeg)
    save_directory = Path(save_directory)
    save_directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    SaveStore._validate_directory(save_directory)
    token = hashlib.sha256(os.fsencode(save_directory.resolve())).hexdigest()[:16]
    lock_fd = os.open(save_directory / '.supervisor.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, 'rb') as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise RuntimeError('expected a regular operator lock file')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with stage_host(save_directory, count, token, ffmpeg, network_namespace) as host:
            yield host


@contextmanager
def stage_host(save_directory, count, token, ffmpeg, network_namespace):
    # A stable state-directory ID lets a new supervisor reconcile its own units
    # after an interrupted supervisor without enumerating unrelated services.
    stage = Path('/opt') / ('adp-integrated-' + token)
    source = Path(__file__).resolve().parents[3]
    controller = host = None
    staged = False
    try:
        probe = stage / 'probe'
        controller = HostController(token, stage, probe, max_sessions=count,
                                    safety_reserve=Budget(20, 256, 0), media=True, ffmpeg=ffmpeg,
                                    network_namespace=network_namespace)
        if stage.exists() or stage.is_symlink():
            info = stage.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                raise PermissionError('unexpected integrated staging path ownership')
            shutil.rmtree(stage)
        stage.mkdir(mode=0o755)
        staged = True
        for directory in ('core', 'platforms', 'streaming'):
            shutil.copytree(source / directory, stage / directory,
                            ignore=shutil.ignore_patterns('__pycache__'))
        subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2', str(stage / 'platforms/linux/poc/probe.c'),
                        '-o', str(probe), '-lX11', '-lXtst'], check=True, timeout=30)
        host = IntegratedHost(controller, save_directory)
        yield host
    finally:
        try:
            if host:
                host.engine.close()
        finally:
            if controller:
                controller.close()
                if controller.budgets.snapshot():
                    raise RuntimeError('worker reservations remain')
        if staged:
            shutil.rmtree(stage)
        if controller:
            shutil.rmtree(controller.state_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save-directory', type=Path, required=True)
    parser.add_argument('--sessions', type=int, choices=(2, 4), default=2)
    parser.add_argument('--ffmpeg', type=Path, help='enable the experimental H.264/AAC profile with this root-controlled executable')
    args = parser.parse_args()
    stopped = threading.Event()
    signal.signal(signal.SIGTERM, lambda _signal, _frame: stopped.set())
    with open_host(args.save_directory, args.sessions, ffmpeg=args.ffmpeg) as host:
        accesses = [host.start(f'owner-{index + 1}') for index in range(args.sessions)]
        print('Commands: endpoint | certificate | approve | revoke | save | restore | restart. Then give a slot number. Quit with quit.',
              flush=True)
        while not stopped.is_set():
            if not select.select([sys.stdin], [], [], .5)[0]:
                continue
            line = sys.stdin.readline()
            if not line or line.strip() == 'quit':
                break
            try:
                verb, value = line.split()
                index = int(value) - 1
                if not 0 <= index < len(accesses):
                    raise ValueError('unknown operator slot')
                access = accesses[index]
                if verb == 'endpoint':
                    response = {'url': host.endpoint(access)['url']}
                elif verb == 'certificate':
                    response = {'public_certificate_pem': read_public_certificate(host.endpoint(access)['certificate'])}
                elif verb in ('approve', 'revoke'):
                    reply = host.command(access, verb)
                    response = {key: reply[key] for key in ('code', 'revoked') if key in reply}
                elif verb == 'save':
                    _, response = host.create_game_save(access, '0', f'adp_owner{index + 1}')
                elif verb == 'restore':
                    response = host.restore_game(access, '0')
                elif verb == 'restart':
                    host.engine.stop(access)
                    accesses[index] = host.start(access.owner)
                    response = {'restarted': True}
                else:
                    raise ValueError('unsupported operator command')
                print(json.dumps(response), flush=True)
            except (ValueError, RuntimeError, OSError) as exc:
                print(json.dumps({'error': type(exc).__name__}), flush=True)


if __name__ == '__main__':
    main()
