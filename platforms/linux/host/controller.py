# SPDX-License-Identifier: Apache-2.0
"""Root-only disposable-host experiment, never a network-facing service."""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import threading
import time

from core.session_budget import Budget, SessionBudgets
from platforms.linux.poc.session import wait_for

CGROOT = Path('/sys/fs/cgroup')
IDENTITIES = ('alpha', 'beta')


def run(*args, check=True):
    return subprocess.run(args, text=True, capture_output=True, timeout=15, check=check)


def discover_capacity():
    """CPU units = percent of one CPU; memory = conservative available MiB."""
    cpu = len(os.sched_getaffinity(0)) * 100
    available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))) * 1024
    relative = next(line[3:] for line in Path('/proc/self/cgroup').read_text().splitlines()
                    if line.startswith('0::'))
    group = CGROOT / relative.lstrip('/')
    for path in (group, *group.parents):
        if not path.is_relative_to(CGROOT):
            break
        quota_file = path / 'cpu.max'
        if quota_file.exists():
            quota, period = quota_file.read_text().split()
            if quota != 'max':
                cpu = min(cpu, int(quota) * 100 // int(period))
        max_file = path / 'memory.max'
        if max_file.exists() and max_file.read_text().strip() != 'max':
            remaining = int(max_file.read_text()) - int((path / 'memory.current').read_text())
            available = min(available, max(0, remaining))
    return Budget(cpu, max(0, available // 1024**2 - 512), 0)


def validate_token(token):
    if not re.fullmatch('[a-f0-9]{16}', token):
        raise ValueError('expected a 16-character lowercase hex experiment token')
    return token


class HostController:
    """Serializes local admission; restart revokes all units in its exact namespace.

    One controller per token, guarded by a kernel flock. A replacement controller
    stops both allowlisted units before accepting work. Keep the token to recover;
    RuntimeMaxSec also bounds abandoned service lifetime to 120 seconds.
    """
    def __init__(self, token, source, probe):
        validate_token(token)
        if os.geteuid() != 0 or not (CGROOT / 'cgroup.controllers').exists():
            raise RuntimeError('requires an authorized root/systemd/cgroup-v2 disposable host')
        self.token = token
        self.source = str(Path(source).resolve())
        self.probe = str(Path(probe).resolve())
        self.state_dir = Path('/run') / ('adp-m002-controller-' + token)
        self.state_dir.mkdir(mode=0o700, exist_ok=True)
        info = self.state_dir.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
            raise RuntimeError('controller directory must be root-owned and private')
        self.lock_fd = os.open(self.state_dir / 'lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            os.close(self.lock_fd)
            raise
        self.lock = threading.RLock()
        self.active = set()
        self.closed = False
        self.closing = False
        try:
            self.reconcile()
            self.capacity = discover_capacity()
            self.budgets = SessionBudgets(self.capacity)
        except BaseException:
            os.close(self.lock_fd)
            raise

    def stem(self, identity):
        if identity not in IDENTITIES:
            raise ValueError('only owned test identities are accepted')
        return f'adp-m002-{self.token}-{identity}'

    def unit(self, identity):
        return self.stem(identity) + '.service'

    def runtime(self, identity):
        return Path('/run') / self.stem(identity)

    def properties(self, identity):
        result = run('systemctl', 'show', self.unit(identity),
                     '--property=LoadState,ActiveState,SubState,MainPID,ControlGroup,Result,MemoryCurrent,MemoryPeak,CPUUsageNSec,TasksCurrent', check=False)
        props = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
        if result.returncode and props.get('LoadState') != 'not-found':
            raise RuntimeError('failed to inspect owned service')
        return props

    def reconcile(self):
        # Never enumerate/stop unrelated services. Unknown/lost tokens are not recovered.
        for identity in IDENTITIES:
            props = self.properties(identity)
            if props.get('LoadState') != 'not-found':
                run('systemctl', 'stop', self.unit(identity))
                run('systemctl', 'reset-failed', self.unit(identity), check=False)
            if self.runtime(identity).exists():
                raise RuntimeError('systemd did not reclaim the owned runtime directory')

    def start(self, identity, budget=Budget(20, 256, 0)):
        with self.lock:
            if self.closed or self.closing:
                raise RuntimeError('controller is closed')
            self.stem(identity)
            if budget.encoder_slots != 0:
                raise ValueError('no encoder is available in this experiment')
            self.budgets.reserve(identity, budget)
            try:
                args = ['systemd-run', '--quiet', '--service-type=exec',
                        '--unit=' + self.unit(identity),
                        '--setenv=PYTHONPATH=' + self.source]
                settings = {
                    'DynamicUser': 'yes', 'RuntimeDirectory': self.stem(identity),
                    'RuntimeDirectoryMode': '0700', 'UMask': '0077',
                    'CPUAccounting': 'yes', 'MemoryAccounting': 'yes', 'TasksAccounting': 'yes',
                    'CPUQuota': str(budget.cpu_units) + '%', 'CPUQuotaPeriodSec': '100ms',
                    'MemoryHigh': str(budget.memory_mib * 1024**2 * 4 // 5),
                    'MemoryMax': str(budget.memory_mib * 1024**2), 'MemorySwapMax': '0',
                    'TasksMax': '32', 'KillMode': 'control-group', 'OOMPolicy': 'kill',
                    'TimeoutStopSec': '3s', 'RuntimeMaxSec': '120s',
                    'PrivateTmp': 'yes', 'PrivateDevices': 'yes', 'NoNewPrivileges': 'yes',
                    'ProtectHome': 'yes', 'ProtectSystem': 'strict',
                    'RestrictAddressFamilies': 'AF_UNIX',
                    'StandardOutput': 'null', 'StandardError': 'null',
                }
                for key, value in settings.items():
                    args += ['--property=' + key + '=' + value]
                args += ['/usr/bin/python3', '-m', 'platforms.linux.host.worker', identity,
                         str(self.runtime(identity)), self.probe]
                run(*args)
                wait_for(lambda: (self.runtime(identity) / 'ready.json').exists(), timeout=10)
                ready = json.loads((self.runtime(identity) / 'ready.json').read_text())
                if not ready.get('ready'):
                    raise RuntimeError('workload initialization failed: ' + json.dumps(ready, sort_keys=True))
                self.active.add(identity)
                return ready
            except BaseException:
                # Fail closed: retain the reservation if systemd cannot confirm stop.
                self._stop_unit(identity)
                self.budgets.release(identity)
                raise

    def command(self, identity, operation, **payload):
        with self.lock:
            if identity not in self.active:
                raise RuntimeError('session is not running')
            if self.properties(identity).get('ActiveState') != 'active':
                self.stop(identity)
                raise RuntimeError('session exited')
            runtime = self.runtime(identity)
            request_id = time.monotonic_ns()
            temporary = runtime / 'request.tmp'
            temporary.write_text(json.dumps({'id': request_id, 'op': operation, **payload}))
            # Runtime directory belongs to the service user; no secret is in the request.
            temporary.chmod(0o644)
            temporary.replace(runtime / 'request.json')
            def reply_ready():
                response = runtime / 'response.json'
                return response.exists() and json.loads(response.read_text()).get('id') == request_id
            wait_for(reply_ready, timeout=10)
            response = json.loads((runtime / 'response.json').read_text())
            if 'error' in response:
                raise RuntimeError(response['error'])
            return response

    def _stop_unit(self, identity):
        if self.properties(identity).get('LoadState') == 'not-found':
            return
        run('systemctl', 'stop', self.unit(identity))
        props = self.properties(identity)
        if props.get('ActiveState') not in ('inactive', 'failed'):
            raise RuntimeError('unit did not stop; retaining resource reservation')
        if self.runtime(identity).exists():
            raise RuntimeError('runtime directory was not reclaimed')
        run('systemctl', 'reset-failed', self.unit(identity), check=False)

    def stop(self, identity):
        with self.lock:
            self.stem(identity)
            if identity not in self.budgets.snapshot():
                return
            self.active.discard(identity)  # Revoke routing even if OS cleanup fails.
            self._stop_unit(identity)
            self.budgets.release(identity)

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closing = True
            errors = []
            for identity in IDENTITIES:
                try:
                    self.stop(identity)
                except Exception as exc:
                    errors.append(exc)
            if errors:
                # Keep the ownership lock and failed reservations for an explicit retry.
                # A second controller must not start while cleanup is unresolved.
                raise RuntimeError("owned service cleanup failed; controller remains closed to admission") from errors[0]
            os.close(self.lock_fd)
            self.closed = True
