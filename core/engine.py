# SPDX-License-Identifier: Apache-2.0
"""Local session orchestration; capabilities are not remote authentication."""
from dataclasses import dataclass
import hmac
import secrets
import threading
from typing import Protocol

from core.session_budget import Budget, SessionBudgets, ResourceUpdateUncertain
from core.routes import LocalRoutes


class UnsupportedCapability(ValueError):
    pass


class SessionBackend(Protocol):
    capabilities: frozenset
    def start(self, session_id: str, budget: Budget): ...
    def stop(self, session_id: str): ...
    def input(self, session_id: str): ...
    def frame(self, session_id: str): ...
    def alive(self, session_id: str): ...


@dataclass(frozen=True)
class Access:
    session_id: str
    owner: str
    token: str


class SessionEngine:
    """Serialize admission, authorization, routing and confirmed release.

    Backend capacity/enforcement must also be checked by the platform. Only trusted
    local callers may assert owner names. No listener or cross-platform support
    follows from the backend protocol. A failed stop retains its reservation.
    """
    def __init__(self, backend: SessionBackend, capacity: Budget):
        self.backend = backend
        self.budgets = SessionBudgets(capacity)
        self.lock = threading.RLock()
        self.sessions = {}
        self.closing = False
        self.routes = LocalRoutes(self, self.lock)

    def start(self, owner, budget=Budget(20, 256, 0), *, required=()):
        if not isinstance(owner, str) or not owner.strip() or len(owner) > 128:
            raise ValueError('expected a bounded local owner label')
        if not isinstance(budget, Budget):
            raise TypeError('budget must be a Budget')
        if budget.encoder_slots or set(required) - self.backend.capabilities:
            raise UnsupportedCapability('requested hardware or route is unavailable')
        with self.lock:
            if self.closing:
                raise RuntimeError('engine is closing')
            access = Access(secrets.token_hex(16), owner, secrets.token_hex(32))
            sid = access.session_id
            self.budgets.reserve(sid, budget)
            self.sessions[sid] = {'access': access, 'state': 'starting', 'frame_sequence': 0}
            try:
                self.backend.start(sid, budget)
                self.sessions[sid]['state'] = 'running'
            except BaseException:
                self.sessions[sid]['state'] = 'draining'
                self._stop(sid)  # Reservation survives if backend cannot confirm cleanup.
                raise
            return access

    def _entry(self, access, running=True):
        if not isinstance(access, Access):
            raise PermissionError('session access required')
        entry = self.sessions.get(access.session_id)
        if entry is None or access.owner != entry['access'].owner or not hmac.compare_digest(access.token, entry['access'].token):
            raise PermissionError('session access denied')
        if running and entry['state'] != 'running':
            raise RuntimeError('session routing revoked')
        return entry

    def authorize(self, access):
        with self.lock:
            self._entry(access)
            if not self.backend.alive(access.session_id):
                self._stop(access.session_id)
                raise RuntimeError('workload exited')

    def send_key(self, access):
        with self.lock:
            self.authorize(access)
            return self.backend.input(access.session_id)

    def frame(self, access):
        with self.lock:
            self.authorize(access)
            payload = self.backend.frame(access.session_id)
            entry = self._entry(access)
            entry['frame_sequence'] += 1
            return {'session_id': access.session_id, 'sequence': entry['frame_sequence'],
                    'format': 'png', 'payload': payload}

    def reconfigure(self, access, budget, *, cpu_weight=100, experimental=False):
        if not isinstance(budget, Budget) or not budget.cpu_units or not budget.memory_mib:
            raise ValueError('sessions require positive CPU and memory budgets')
        if 'resize' not in self.backend.capabilities or budget.encoder_slots:
            raise UnsupportedCapability('live resource changes are unavailable')
        with self.lock:
            self.authorize(access)
            sid = access.session_id
            previous = self.budgets.snapshot()[sid]
            # Hold the maximum of the old and new reservations during mixed changes.
            self.budgets.resize(sid, Budget(max(previous.cpu_units, budget.cpu_units),
                                           max(previous.memory_mib, budget.memory_mib), 0))
            try:
                self.backend.resize(sid, budget, cpu_weight=cpu_weight, experimental=experimental)
            except ResourceUpdateUncertain:
                self.sessions[sid]['state'] = 'draining'
                raise
            except BaseException:
                self.budgets.resize(sid, previous)
                raise
            self.budgets.resize(sid, budget)

    def _stop(self, sid):
        entry = self.sessions[sid]
        entry['state'] = 'draining'  # Revoke before attempting any OS operation.
        self.backend.stop(sid)
        self.routes.release(sid)
        self.budgets.release(sid)
        del self.sessions[sid]

    def stop(self, access):
        with self.lock:
            self._entry(access, running=False)
            self._stop(access.session_id)

    def reap(self):
        with self.lock:
            reaped = []
            for sid, entry in list(self.sessions.items()):
                if entry['state'] == 'draining' or not self.backend.alive(sid):
                    self._stop(sid)
                    reaped.append(sid)
            return reaped

    def close(self):
        with self.lock:
            self.closing = True
            errors = []
            for sid in list(self.sessions):
                try:
                    self._stop(sid)
                except Exception as exc:
                    errors.append(exc)
            if errors:
                raise RuntimeError('session cleanup unresolved; retry close') from errors[0]
