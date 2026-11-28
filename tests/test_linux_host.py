# SPDX-License-Identifier: Apache-2.0
"""Host tests opt in explicitly; require root/systemd/cgroup v2, never mock them."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from core.session_budget import AdmissionError, Budget
from platforms.linux.host.controller import HostController, validate_token
from platforms.linux.poc.session import wait_for


class HostNamespaceValidation(unittest.TestCase):
    def test_namespace_rejects_service_or_path_injection(self):
        for value in ('', '../alpha', 'alpha.service', 'A' * 16, 'a' * 17, 'a\n' * 8):
            with self.assertRaises(ValueError):
                validate_token(value)
        self.assertEqual(validate_token('0123456789abcdef'), '0123456789abcdef')


@unittest.skipUnless(os.environ.get('ANYDUALPLAY_HOST_POC') == '1',
                     'requires explicit authorized root/systemd host opt-in')
class LinuxHostProofOfConcept(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if platform.system() != 'Linux' or os.geteuid() != 0:
            raise RuntimeError('host integration opt-in requires Linux root')
        if not Path('/run/systemd/system').exists():
            raise RuntimeError('systemd is not the host service manager')
        cls.stage = Path(tempfile.mkdtemp(prefix='adp-m002-source-', dir='/opt'))
        cls.stage.chmod(0o755)
        if os.statvfs(cls.stage).f_flag & os.ST_NOEXEC:
            raise RuntimeError('the owned experiment source must be on an executable filesystem')
        for path in ('core', 'platforms'):
            shutil.copytree(path, cls.stage / path, ignore=shutil.ignore_patterns('__pycache__'))
        cls.probe = cls.stage / 'probe'
        subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2',
                        'platforms/linux/poc/probe.c', '-o', str(cls.probe), '-lX11', '-lXtst'], check=True)
        cls.probe.chmod(0o755)
        cls.output = Path('work/linux-host-evidence')
        cls.output.mkdir(parents=True, exist_ok=True)
        cls.records = {'validation': 'real-systemd-cgroup-v2-headless',
                       'physical_interactive_validation': False,
                       'kernel': platform.release(), 'machine': platform.machine(),
                       'python': platform.python_version(),
                       'systemd': subprocess.check_output(['systemctl', '--version'], text=True).splitlines()[0],
                       'tests': {}}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.stage)
        (cls.output / 'result.json').write_text(json.dumps(cls.records, indent=2) + '\n')

    def setUp(self):
        self.token = secrets.token_hex(8)
        self.manager = HostController(self.token, self.stage, self.probe)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        self.manager.close()
        shutil.rmtree(self.manager.state_dir)

    def group(self, identity):
        return Path('/sys/fs/cgroup') / self.manager.properties(identity)['ControlGroup'].lstrip('/')

    def cpu_stat(self, path):
        return {k: int(v) for k, v in (line.split() for line in (path / 'cpu.stat').read_text().splitlines())}

    def test_users_routes_admission_contention_and_teardown(self):
        a = self.manager.start('alpha')
        b = self.manager.start('beta')
        self.assertNotEqual(a['uid'], b['uid'])
        self.assertNotEqual(a['uid'], 0)
        self.assertNotEqual(b['uid'], 0)
        for name, peer, info in (('alpha', 'beta', b), ('beta', 'alpha', a)):
            permission = self.manager.command(name, 'peer_permissions',
                authority=str(self.manager.runtime(peer) / 'session/authority'), pid=info['app_pid'])
            self.assertTrue(permission['file_denied'])
            self.assertTrue(permission['signal_denied'])
        g_a, g_b = self.group('alpha'), self.group('beta')
        self.assertNotEqual(g_a, g_b)
        observations = {}
        for name, group in (('alpha', g_a), ('beta', g_b)):
            quota, period = map(int, (group / 'cpu.max').read_text().split())
            self.assertEqual(quota * 100 // period, 20)
            self.assertEqual(int((group / 'memory.max').read_text()), 256 * 1024**2)
            self.assertEqual(int((group / 'memory.high').read_text()), (256 * 1024**2 * 4 // 5) // os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PAGE_SIZE'))
            self.assertEqual(int((group / 'memory.swap.max').read_text()), 0)
            self.assertEqual(int((group / 'pids.max').read_text()), 32)
            observations[name] = {'memory_current_bytes': int((group / 'memory.current').read_text()),
                                  'memory_max_bytes': 256 * 1024**2, 'cpu_percent_one_core': 20,
                                  'tasks_max': 32}
        # The one-controller lock cannot be acquired twice; duplicate admission cannot stop a peer.
        with self.assertRaises(BlockingIOError):
            HostController(self.token, self.stage, self.probe)
        def duplicate(_):
            try:
                self.manager.start('alpha')
            except AdmissionError:
                return 'rejected'
            return 'unexpected'
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(duplicate, range(4))), ['rejected'] * 4)
        self.assertEqual(len(self.manager.budgets.snapshot()), 2)
        # Host-derived capacity is an upper admission bound; overcommit is rejected atomically.
        original = dict(self.manager.budgets.snapshot())
        with self.assertRaises(AdmissionError):
            self.manager.budgets.reserve('excess', Budget(self.manager.capacity.cpu_units + 1, 1, 0))
        self.assertEqual(dict(self.manager.budgets.snapshot()), original)
        trials = []
        for n in range(1, 11):
            for target, other in (('alpha', 'beta'), ('beta', 'alpha')):
                before = self.manager.command(target, 'snapshot')
                peer_before = self.manager.command(other, 'snapshot')
                after = self.manager.command(target, 'key')
                peer_after = self.manager.command(other, 'snapshot')
                self.assertEqual(after['events'], n)
                self.assertNotEqual(before['frame'], after['frame'])
                self.assertEqual(peer_before['frame'], peer_after['frame'])
                self.assertEqual(peer_before['events'], peer_after['events'])
                trials.append({'target': target, 'sequence': n, 'before': before['frame'],
                               'after': after['frame'], 'peer': peer_after['frame']})
        # Two competing CPU burners; setsid does not escape unit cgroup ownership.
        children = {name: self.manager.command(name, 'burn')['child_pid'] for name in ('alpha', 'beta')}
        baseline = {name: self.cpu_stat(group) for name, group in (('alpha', g_a), ('beta', g_b))}
        started = time.monotonic()
        time.sleep(2)
        elapsed = time.monotonic() - started
        cpu = {}
        for name, group in (('alpha', g_a), ('beta', g_b)):
            after = self.cpu_stat(group)
            used = (after['usage_usec'] - baseline[name]['usage_usec']) / 1e6
            throttled = after['nr_throttled'] - baseline[name]['nr_throttled']
            self.assertGreater(used, 0)
            self.assertLess(used / elapsed, 0.65)  # predefined CI scheduling/boundary allowance
            self.assertGreater(throttled, 0)
            cpu[name] = {'cpu_seconds': used, 'wall_seconds': elapsed, 'throttled_periods': throttled}
        self.manager.stop('alpha')
        self.assertFalse(g_a.exists())
        wait_for(lambda: not (Path('/proc') / str(children['alpha'])).exists())
        self.assertEqual(self.manager.command('beta', 'key')['events'], 11)
        with self.assertRaises(RuntimeError):
            self.manager.command('alpha', 'key')
        self.manager.stop('beta')
        self.assertFalse(g_b.exists())
        self.assertEqual(dict(self.manager.budgets.snapshot()), {})
        self.records['tests']['routes_contention_cleanup'] = {'trials': trials,
            'users_distinct_nonroot': True, 'peer_file_and_signal_denied': True,
            'capacity': vars(self.manager.capacity), 'reserved_per_session': {'cpu_percent': 20, 'memory_mib': 256},
            'observed': observations, 'cpu_contention': cpu, 'cgroups_removed': True,
            'escaped_process_group_child_removed': True, 'reservations_after': {}}

    def test_aggregate_memory_oom_preserves_peer_and_recovers(self):
        self.manager.start('alpha')
        self.manager.start('beta')
        group = self.group('alpha')
        # Isolate the hard maximum from the normal soft-pressure throttling policy.
        # Only this test-owned unit is changed; MemoryMax/SwapMax stay in force.
        subprocess.run(['systemctl', 'set-property', '--runtime', self.manager.unit('alpha'),
                        'MemoryHigh=268435456'], check=True, capture_output=True, timeout=5)
        self.assertEqual(int((group / 'memory.high').read_text()), 256 * 1024**2)
        self.assertEqual(int((group / 'memory.max').read_text()), 256 * 1024**2)
        try:
            self.manager.command('alpha', 'memory_pressure')
        except (TimeoutError, FileNotFoundError, RuntimeError):
            pass  # service can be OOM-killed before its mailbox acknowledgement is read
        try:
            wait_for(lambda: self.manager.properties('alpha').get('ActiveState') == 'failed', timeout=15)
        except TimeoutError:
            props = self.manager.properties('alpha')
            self.fail('aggregate OOM was not observed: ' + str({key: props.get(key) for key in
                      ('ActiveState', 'Result', 'MemoryCurrent', 'MemoryPeak')}))
        props = self.manager.properties('alpha')
        self.assertEqual(props['Result'], 'oom-kill')
        self.assertEqual(self.manager.command('beta', 'key')['events'], 1)
        self.manager.stop('alpha')
        self.assertFalse(group.exists())
        self.assertNotIn('alpha', self.manager.budgets.snapshot())
        self.manager.start('alpha')
        self.assertEqual(self.manager.command('alpha', 'key')['events'], 1)
        self.records['tests']['aggregate_oom'] = {'result': props['Result'],
            'memory_peak_bytes': int(props['MemoryPeak']),
            'soft_high_raised_to_hard_max_for_this_test': True, 'memory_max_bytes': 256 * 1024**2,
            'peer_remained_usable': True,
            'recovered_with_fresh_session': True}

    def test_partial_startup_failure_rolls_back(self):
        self.manager.probe = '/nonexistent/owned-probe'
        with self.assertRaisesRegex(RuntimeError, 'FileNotFoundError'):
            self.manager.start('alpha')
        self.assertEqual(dict(self.manager.budgets.snapshot()), {})
        self.assertFalse(self.manager.runtime('alpha').exists())
        self.records['tests']['startup_rollback'] = {'reservation_empty': True, 'runtime_removed': True}

    def test_supervisor_sigkill_and_restart_reconciliation(self):
        self.manager.close()
        # A real separate controller is killed; systemd owns its services independently.
        driver = ('import sys,time; from platforms.linux.host.controller import HostController; '
                  'm=HostController(*sys.argv[1:]); m.start("alpha"); m.start("beta"); '
                  'print("ready",flush=True); time.sleep(90)')
        child = subprocess.Popen([sys.executable, '-c', driver, self.token, str(self.stage), str(self.probe)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            import select
            self.assertTrue(select.select([child.stdout], [], [], 25)[0], 'controller startup timeout')
            self.assertEqual(child.stdout.readline().strip(), 'ready')
            groups = {name: self.group(name) for name in ('alpha', 'beta')}
            os.kill(child.pid, signal.SIGKILL)
            child.wait(timeout=5)
            self.assertEqual(self.manager.properties('alpha')['ActiveState'], 'active')
            self.manager = HostController(self.token, self.stage, self.probe)
            self.assertTrue(all(not path.exists() for path in groups.values()))
            self.assertEqual(dict(self.manager.budgets.snapshot()), {})
            self.manager.start('alpha')
            self.assertEqual(self.manager.command('alpha', 'key')['events'], 1)
            self.records['tests']['supervisor_restart'] = {'controller_killed': True,
                'stale_units_revoked_before_admission': True, 'fresh_session_usable': True}
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
            child.stdout.close()
            child.stderr.close()
            if self.manager.closed:
                self.manager = HostController(self.token, self.stage, self.probe)

    def test_phase2_engine_real_backend_routes_saves_and_cleanup(self):
        from dataclasses import replace
        import hashlib
        from core.engine import SessionEngine, UnsupportedCapability
        from core.saves import SaveStore
        from platforms.linux.host.backend import LinuxHostBackend
        backend = LinuxHostBackend(self.manager)
        engine = SessionEngine(backend, Budget(40, 512, 0))
        self.addCleanup(engine.close)
        a = engine.start('owner-a', required=('input', 'video', 'user', 'cpu', 'ram'))
        b = engine.start('owner-b')
        groups = {name: self.group(name) for name in ('alpha', 'beta')}
        before_a = engine.frame(a)['payload']
        before_b = engine.frame(b)['payload']
        self.assertTrue(before_a.startswith(b'\x89PNG'))
        self.assertNotEqual(before_a, before_b)
        trials = []
        for sequence in range(1, 11):
            for target, peer in ((a, b), (b, a)):
                original = engine.frame(target)['payload']
                peer_frame = engine.frame(peer)['payload']
                self.assertEqual(engine.send_key(target), sequence)
                current = engine.frame(target)['payload']
                self.assertNotEqual(current, original)
                self.assertEqual(engine.frame(peer)['payload'], peer_frame)
                trials.append({'target': backend.slots[target.session_id], 'sequence': sequence,
                               'png_sha256': hashlib.sha256(current).hexdigest(), 'peer_unchanged': True})
        with self.assertRaises(PermissionError):
            engine.send_key(replace(a, session_id=b.session_id))
        with self.assertRaises(UnsupportedCapability):
            engine.start('owner-c', required=('gpu',))
        routes = engine.routes
        routes.bind(a, 'virtual:pad-a', 'input')
        routes.bind(b, 'virtual:pad-b', 'input')
        self.assertEqual(routes.key(a, 'virtual:pad-a'), 11)
        with self.assertRaises(PermissionError):
            routes.key(b, 'virtual:pad-a')
        for access, port, pcm in ((a, 'virtual:audio-a', b'\x01\x00\x02\x00'),
                                 (b, 'virtual:audio-b', b'\x03\x00\x04\x00')):
            routes.bind(access, port, 'pcm')
            routes.push_pcm(access, port, pcm)
            self.assertEqual(routes.pop_pcm(access, port), pcm)
        with tempfile.TemporaryDirectory() as temp:
            store = SaveStore(engine, Path(temp) / 'saves')
            store.write(a, '0', b'owned-game-state-a')
            store.write(b, '0', b'owned-game-state-b')
            self.assertEqual(store.read(a, '0'), b'owned-game-state-a')
            self.assertEqual(store.read(b, '0'), b'owned-game-state-b')
            engine.stop(a)
            with self.assertRaises(PermissionError):
                engine.frame(a)
            self.assertEqual(engine.send_key(b), 11)
            a2 = engine.start('owner-a')
            self.assertEqual(store.read(a2, '0'), b'owned-game-state-a')
        engine.close()
        self.assertFalse(engine.budgets.snapshot())
        self.assertFalse(self.manager.budgets.snapshot())
        self.assertFalse(backend.slots)
        self.assertFalse(routes.ports)
        self.assertTrue(all(not group.exists() for group in groups.values()))
        self.records['tests']['phase2_engine'] = {
            'backend': 'real-systemd-owned-X11', 'trials': trials,
            'forged_capability_denied': True, 'physical_gpu_request_denied': True,
            'virtual_input_separate': True, 'software_pcm_separate': True,
            'physical_audio_validated': False, 'physical_input_validated': False,
            'owner_save_persistence': True, 'all_reservations_and_routes_released': True}
