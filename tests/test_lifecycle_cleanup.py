# SPDX-License-Identifier: Apache-2.0
"""Failure-path regressions without requiring a privileged host."""
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from core.session_budget import Budget, SessionBudgets
from platforms.linux.host.controller import HostController
from platforms.linux.poc.session import Session


class CleanupRegressions(unittest.TestCase):
    def test_successful_stop_never_signals_recycled_process_groups(self):
        with tempfile.TemporaryDirectory() as directory:
            session = Session('alpha', SessionBudgets(Budget(1, 640, 0)), Path(directory) / 'session', '/unused')
            session.state = 'running'
            child = Mock(pid=1234567)
            session.children = [child]
            with patch('platforms.linux.poc.session.os.killpg') as kill:
                session.stop()
                self.assertEqual(kill.call_count, 1)
                session.stop()
                self.assertEqual(kill.call_count, 1)
                self.assertEqual(child.wait.call_count, 1)

    def test_failed_close_reclaims_peer_revokes_routing_and_retains_ownership(self):
        manager = HostController.__new__(HostController)
        manager.lock = threading.RLock()
        manager.closed = False
        manager.closing = False
        manager.lock_fd = 1234567
        manager.active = {'alpha', 'beta'}
        manager.used_weights = {'alpha': 100, 'beta': 100}
        manager.token = '0123456789abcdef'
        manager.budgets = SessionBudgets(Budget(40, 512, 0))
        for identity in ('alpha', 'beta'):
            manager.budgets.reserve(identity, Budget(20, 256, 0))
        attempts = []
        def stop_unit(identity):
            attempts.append(identity)
            if identity == 'alpha' and attempts.count('alpha') == 1:
                raise RuntimeError('injected unit stop failure')
        manager._stop_unit = stop_unit
        with patch('platforms.linux.host.controller.os.close') as close:
            with self.assertRaisesRegex(RuntimeError, 'cleanup failed'):
                manager.close()
            self.assertEqual(attempts, ['alpha', 'beta'])
            self.assertEqual(set(manager.budgets.snapshot()), {'alpha'})
            self.assertEqual(manager.active, set())
            close.assert_not_called()
            with self.assertRaisesRegex(RuntimeError, 'closed'):
                manager.start('beta')
            with self.assertRaisesRegex(RuntimeError, 'not running'):
                manager.command('alpha', 'key')
            manager.close()  # Retry only the unresolved unit, then release ownership once.
            self.assertEqual(dict(manager.budgets.snapshot()), {})
            close.assert_called_once_with(1234567)
            manager.close()
            close.assert_called_once()
