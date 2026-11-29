# SPDX-License-Identifier: Apache-2.0
"""Core failure/concurrency tests use an explicit fake backend, not OS evidence."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from core.engine import SessionEngine, UnsupportedCapability
from core.performance import Profile, apply_profile
from core.session_budget import AdmissionError, Budget, ResourceUpdateUncertain
from core.saves import SaveStore


class FakeBackend:
    capabilities = frozenset({'input', 'video'})
    def __init__(self):
        self.sessions = {}
        self.fail_stop = set()
        self.fail_start = False
    def start(self, sid, budget):
        self.sessions[sid] = 0
        if self.fail_start:
            raise RuntimeError('injected partial start')
    def stop(self, sid):
        if sid in self.fail_stop:
            raise RuntimeError('injected stop')
        self.sessions.pop(sid, None)
    def alive(self, sid):
        return sid in self.sessions
    def input(self, sid):
        self.sessions[sid] += 1
        return self.sessions[sid]
    def frame(self, sid):
        return str(self.sessions[sid]).encode()


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend()
        self.engine = SessionEngine(self.backend, Budget(40, 512, 0))
        self.addCleanup(self.engine.close)

    def test_independent_authorized_routes_and_revocation(self):
        a = self.engine.start('owner-a')
        b = self.engine.start('owner-b')
        for bad in (replace(a, owner='owner-b'), replace(a, token='wrong'), replace(a, session_id=b.session_id)):
            with self.assertRaises(PermissionError):
                self.engine.send_key(bad)
        peer = self.engine.frame(b)
        self.engine.send_key(a)
        self.assertEqual(self.engine.frame(b)['payload'], peer['payload'])
        self.assertEqual(self.engine.frame(a)['sequence'], 1)
        self.engine.stop(a)
        with self.assertRaises(PermissionError):
            self.engine.send_key(a)
        self.assertEqual(self.engine.send_key(b), 1)

    def test_concurrent_admission_and_hardware_rejection(self):
        def attempt(_):
            try:
                return self.engine.start('owner')
            except AdmissionError:
                return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            accepted = [x for x in pool.map(attempt, range(16)) if x]
        self.assertEqual(len(accepted), 2)
        before = dict(self.engine.budgets.snapshot())
        for required in (('gpu',), ('physical-input',), ('physical-audio',)):
            with self.assertRaises(UnsupportedCapability):
                self.engine.start('owner', required=required)
        with self.assertRaises(UnsupportedCapability):
            self.engine.start('owner', Budget(20, 256, 1))
        self.assertEqual(dict(self.engine.budgets.snapshot()), before)

    def test_partial_start_rollback_and_stop_failure_retain_reservations(self):
        self.backend.fail_start = True
        with self.assertRaises(RuntimeError):
            self.engine.start('owner')
        self.assertFalse(self.engine.budgets.snapshot())
        self.backend.fail_start = False
        a = self.engine.start('a')
        b = self.engine.start('b')
        self.backend.fail_stop.add(a.session_id)
        with self.assertRaises(RuntimeError):
            self.engine.close()
        self.assertEqual(set(self.engine.budgets.snapshot()), {a.session_id})
        self.assertNotIn(b.session_id, self.backend.sessions)
        with self.assertRaises(RuntimeError):
            self.engine.send_key(a)
        with self.assertRaises(RuntimeError):
            self.engine.start('new')
        self.backend.fail_stop.clear()
        self.engine.close()
        self.assertFalse(self.engine.budgets.snapshot())

    def test_unexpected_process_exit_revokes_and_reclaims(self):
        a = self.engine.start('a')
        self.backend.sessions.pop(a.session_id)
        self.assertEqual(self.engine.reap(), [a.session_id])
        self.assertFalse(self.engine.budgets.snapshot())
        with self.assertRaises(PermissionError):
            self.engine.frame(a)

    def test_resize_recovery_holds_capacity_until_confirmed_cleanup(self):
        backend = FakeBackend()
        backend.capabilities |= {'resize'}
        backend.resize = Mock()
        engine = SessionEngine(backend, Budget(60, 640, 0))
        self.addCleanup(engine.close)
        target = engine.start('target')
        peer = engine.start('peer')
        original = engine.budgets.snapshot()[target.session_id]
        with self.assertRaises(PermissionError):
            apply_profile(engine, target, Profile.EXPERIMENTAL)
        backend.resize.assert_not_called()
        new_budget = Budget(40, 192, 0)
        backend.resize.side_effect = RuntimeError('host verified rollback')
        with self.assertRaisesRegex(RuntimeError, 'verified rollback'):
            engine.reconfigure(target, new_budget)
        self.assertEqual(engine.budgets.snapshot()[target.session_id], original)
        backend.resize.side_effect = ResourceUpdateUncertain('host state unknown')
        with self.assertRaises(ResourceUpdateUncertain):
            engine.reconfigure(target, new_budget)
        self.assertEqual(engine.budgets.snapshot()[target.session_id], Budget(40, 256, 0))
        with self.assertRaises(RuntimeError):
            engine.send_key(target)
        self.assertEqual(engine.send_key(peer), 1)
        self.assertEqual(engine.reap(), [target.session_id])
        self.assertNotIn(target.session_id, engine.budgets.snapshot())

    def test_virtual_peripheral_and_pcm_exclusivity_backpressure_and_reuse(self):
        a = self.engine.start('a')
        b = self.engine.start('b')
        routes = self.engine.routes
        routes.bind(a, 'virtual:keyboard-a', 'input')
        routes.bind(a, 'virtual:pcm-a', 'pcm')
        routes.bind(b, 'virtual:pcm-b', 'pcm')
        with self.assertRaises(ValueError):
            routes.bind(b, 'virtual:keyboard-a', 'input')
        with self.assertRaises(ValueError):
            routes.bind(a, '/dev/input/event0', 'input')
        with self.assertRaises(PermissionError):
            routes.key(b, 'virtual:keyboard-a')
        self.assertEqual(routes.key(a, 'virtual:keyboard-a'), 1)
        for index in range(4):
            routes.push_pcm(a, 'virtual:pcm-a', index.to_bytes(4, 'little'))
        with self.assertRaises(BufferError):
            routes.push_pcm(a, 'virtual:pcm-a', bytes(4))
        self.assertIsNone(routes.pop_pcm(b, 'virtual:pcm-b'))
        with self.assertRaises(PermissionError):
            routes.pop_pcm(b, 'virtual:pcm-a')
        self.assertEqual(routes.pop_pcm(a, 'virtual:pcm-a'), bytes(4))
        self.engine.stop(a)
        routes.bind(b, 'virtual:keyboard-a', 'input')
        with self.assertRaises(PermissionError):
            routes.pop_pcm(a, 'virtual:pcm-a')

    def test_saves_owner_persistence_atomic_failure_and_path_defenses(self):
        a = self.engine.start('owner-a')
        b = self.engine.start('owner-b')
        with tempfile.TemporaryDirectory() as temp:
            store = SaveStore(self.engine, Path(temp) / 'saves')
            digest = store.write(a, '0', b'original')
            self.assertEqual(digest, hashlib.sha256(b'original').hexdigest())
            with self.assertRaises(FileNotFoundError):
                store.read(b, '0')
            for slot in ('../0', '/tmp/0', '8', '', '00'):
                with self.assertRaises(ValueError):
                    store.write(a, slot, b'bad')
            with self.assertRaises(ValueError):
                store.write(a, '0', bytes(1024 * 1024 + 1))
            with patch('core.saves.os.replace', side_effect=OSError('injected disk failure')):
                with self.assertRaises(OSError):
                    store.write(a, '0', b'replacement')
            self.assertEqual(store.read(a, '0'), b'original')
            ownerdir = store.root / hashlib.sha256(a.owner.encode()).hexdigest()
            self.assertFalse(list(ownerdir.glob('.pending-*')))
            outside = Path(temp) / 'outside'; outside.write_bytes(b'private')
            (ownerdir / '1').symlink_to(outside)
            with self.assertRaises(OSError):
                store.read(a, '1')
            store.write(a, '1', b'owned')  # Atomic replace never follows destination link.
            self.assertEqual(outside.read_bytes(), b'private')
            self.engine.stop(a)
            with self.assertRaises(PermissionError):
                store.read(a, '0')
            a2 = self.engine.start('owner-a')
            self.assertEqual(store.read(a2, '0'), b'original')
