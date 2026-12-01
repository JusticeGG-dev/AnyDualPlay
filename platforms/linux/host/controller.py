# SPDX-License-Identifier: Apache-2.0
"""Root-only disposable-host experiment, never a network-facing service."""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import threading
import time

from core.session_budget import AdmissionError, Budget, SessionBudgets, ResourceUpdateUncertain
from platforms.linux.host.safety import check_headroom
from platforms.linux.poc.session import wait_for
from platforms.linux.slots import SLOTS, session_slots

CGROOT = Path('/sys/fs/cgroup')
MIB = 1024 ** 2


def read_worker_record(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise RuntimeError('unexpected worker mailbox file type')
        data = stream.read(MIB + 1)
    if len(data) > MIB:
        raise RuntimeError('worker mailbox record exceeds its bound')
    return json.loads(data)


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
    stops its allowlisted units before accepting work. Keep the token to recover;
    RuntimeMaxSec also bounds abandoned service lifetime to 120 seconds.
    """
    def __init__(self, token, source, probe, *, max_sessions=2, safety_reserve=Budget(0, 0, 0), media=False, ffmpeg=None, network_namespace=None):
        validate_token(token)
        if os.geteuid() != 0 or not (CGROOT / 'cgroup.controllers').exists():
            raise RuntimeError('requires an authorized root/systemd/cgroup-v2 disposable host')
        self.token = token
        self.media = media
        self.ffmpeg = ffmpeg
        self.network_namespace = network_namespace
        self.identities = session_slots(max_sessions)
        if not isinstance(safety_reserve, Budget) or safety_reserve.encoder_slots:
            raise ValueError('invalid software host safety reserve')
        self.used_weights = {}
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
            available = discover_capacity()
            self.capacity = Budget(max(0, available.cpu_units - safety_reserve.cpu_units),
                                   max(0, available.memory_mib - safety_reserve.memory_mib), 0)
            self.budgets = SessionBudgets(self.capacity)
        except BaseException:
            os.close(self.lock_fd)
            raise

    def stem(self, identity):
        if identity not in SLOTS:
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
        for identity in SLOTS:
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
            if identity not in self.identities:
                raise ValueError('worker is outside the configured capacity')
            if budget.encoder_slots != 0:
                raise ValueError('no encoder is available in this experiment')
            if len(self.identities) > 2:
                check_headroom()
            self.budgets.reserve(identity, budget)
            try:
                args = ['systemd-run', '--quiet', '--service-type=exec',
                        '--unit=' + self.unit(identity),
                        '--setenv=PYTHONPATH=' + self.source]
                settings = {
                    'DynamicUser': 'yes', 'RuntimeDirectory': self.stem(identity),
                    'RuntimeDirectoryMode': '0700', 'UMask': '0077',
                    'CPUAccounting': 'yes', 'MemoryAccounting': 'yes', 'TasksAccounting': 'yes',
                    **self.resource_properties(budget, 100),
                    'CPUQuotaPeriodSec': '100ms', 'MemorySwapMax': '0',
                    'TasksMax': '32', 'KillMode': 'control-group', 'OOMPolicy': 'kill',
                    'TimeoutStopSec': '3s', 'RuntimeMaxSec': '120s',
                    'PrivateTmp': 'yes', 'PrivateDevices': 'yes', 'NoNewPrivileges': 'yes',
                    'ProtectHome': 'yes', 'ProtectSystem': 'strict',
                    'RestrictAddressFamilies': 'AF_UNIX',
                    'StandardOutput': 'null', 'StandardError': 'null',
                }
                module = 'platforms.linux.host.worker'
                if self.media:
                    module = 'platforms.linux.host.media_worker'
                    settings.update(RuntimeMaxSec='480s', TasksMax='96',
                                    RestrictAddressFamilies='AF_UNIX AF_INET',
                                    IPAddressDeny='any', IPAddressAllow='localhost')
                if self.media and self.network_namespace is not None:
                    settings['NetworkNamespacePath'] = str(self.network_namespace)
                for key, value in settings.items():
                    args += ['--property=' + key + '=' + value]
                args += ['/usr/bin/python3', '-m', module, identity,
                         str(self.runtime(identity)), self.probe]
                if self.media and self.ffmpeg is not None:
                    args += ['--ffmpeg', str(self.ffmpeg)]
                run(*args)
                wait_for(lambda: (self.runtime(identity) / 'ready.json').exists(), timeout=25 if self.media else 10)
                ready = read_worker_record(self.runtime(identity) / 'ready.json')
                if not ready.get('ready'):
                    raise RuntimeError('workload initialization failed: ' + json.dumps(ready, sort_keys=True))
                self.active.add(identity)
                self.used_weights[identity] = 100
                return ready
            except BaseException:
                # Fail closed: retain the reservation if systemd cannot confirm stop.
                self._stop_unit(identity)
                self.budgets.release(identity)
                raise

    @staticmethod
    def resource_properties(budget, weight):
        return {'CPUQuota': f'{budget.cpu_units}%', 'CPUWeight': str(weight),
                'MemoryHigh': str(budget.memory_mib * MIB * 4 // 5),
                'MemoryMax': str(budget.memory_mib * MIB)}

    def cgroup(self, identity):
        props = self.properties(identity)
        if props.get('ActiveState') != 'active' or not props.get('ControlGroup'):
            raise RuntimeError('owned cgroup is unavailable')
        group = (CGROOT / props['ControlGroup'].lstrip('/')).resolve()
        if not group.is_relative_to(CGROOT) or group == CGROOT:
            raise RuntimeError('invalid owned cgroup')
        return group

    def apply_resources(self, identity, group, budget, weight):
        settings = self.resource_properties(budget, weight)
        run('systemctl', 'set-property', '--runtime', self.unit(identity),
            *(f'{key}={value}' for key, value in settings.items()))
        quota, period = map(int, (group / 'cpu.max').read_text().split())
        page_size = os.sysconf('SC_PAGE_SIZE')
        expected = {'cpu.weight': weight, 'memory.max': int(settings['MemoryMax']),
                    'memory.high': int(settings['MemoryHigh']) // page_size * page_size}
        if quota * 100 != period * budget.cpu_units or any(
            int((group / name).read_text()) != value for name, value in expected.items()
        ):
            raise RuntimeError('kernel limits differ from requested properties')

    def resize(self, identity, budget, *, cpu_weight=100, experimental=False):
        if (not isinstance(budget, Budget) or not budget.cpu_units or not budget.memory_mib
                or budget.encoder_slots or type(cpu_weight) is not int or not 1 <= cpu_weight <= 10000):
            raise ValueError('unsupported live resource settings')
        with self.lock:
            if identity not in self.active or self.closing:
                raise RuntimeError('worker is unavailable for resize')
            previous = self.budgets.snapshot()[identity]
            old_weight = self.used_weights[identity]
            group = self.cgroup(identity)
            if experimental or budget.cpu_units > previous.cpu_units or budget.memory_mib > previous.memory_mib or cpu_weight > old_weight:
                check_headroom(experimental=experimental)
            if budget.memory_mib < previous.memory_mib:
                current = int((group / 'memory.current').read_text())
                if current + 16 * MIB >= int(self.resource_properties(budget, cpu_weight)['MemoryHigh']):
                    raise AdmissionError('memory decrease would remove workload headroom')
            held = Budget(max(previous.cpu_units, budget.cpu_units),
                          max(previous.memory_mib, budget.memory_mib), 0)
            self.budgets.resize(identity, held)
            try:
                self.apply_resources(identity, group, budget, cpu_weight)
            except BaseException:
                try:
                    self.apply_resources(identity, group, previous, old_weight)
                except BaseException as rollback_error:
                    self.active.discard(identity)
                    raise ResourceUpdateUncertain('owned worker requires cleanup') from rollback_error
                self.budgets.resize(identity, previous)
                raise
            self.budgets.resize(identity, budget)
            self.used_weights[identity] = cpu_weight

    def command(self, identity, operation, *, timeout=10, **payload):
        with self.lock:
            if identity not in self.active:
                raise RuntimeError('session is not running')
            if self.properties(identity).get('ActiveState') != 'active':
                self.stop(identity)
                raise RuntimeError('session exited')
            runtime = self.runtime(identity)
            request_id = time.monotonic_ns()
            fd, name = tempfile.mkstemp(prefix='host-request-', dir=runtime)
            temporary = Path(name)
            try:
                with os.fdopen(fd, 'w') as stream:
                    json.dump({'id': request_id, 'op': operation, **payload}, stream)
                    os.fchmod(stream.fileno(), 0o644)
                temporary.replace(runtime / 'request.json')
            finally:
                temporary.unlink(missing_ok=True)

            def reply_ready():
                try:
                    response = read_worker_record(runtime / 'response.json')
                except FileNotFoundError:
                    return None
                return response if response.get('id') == request_id else None
            response = wait_for(reply_ready, timeout=timeout)
            (runtime / 'response.json').unlink(missing_ok=True)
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
            self.used_weights.pop(identity, None)

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closing = True
            errors = []
            for identity in self.budgets.snapshot():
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
