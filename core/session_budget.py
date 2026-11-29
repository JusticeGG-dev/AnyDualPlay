# SPDX-License-Identifier: Apache-2.0
"""Thread-safe in-memory admission model, not OS enforcement or authentication."""
from dataclasses import dataclass
from threading import Lock
from types import MappingProxyType

@dataclass(frozen=True)
class Budget:
    cpu_units: int
    memory_mib: int
    encoder_slots: int

    def __post_init__(self):
        for value in (self.cpu_units, self.memory_mib, self.encoder_slots):
            if type(value) is not int or value < 0:
                raise ValueError("Budget values must be non-negative integers")

class AdmissionError(ValueError):
    """A request cannot be admitted without exceeding the declared capacity."""


class ResourceUpdateUncertain(RuntimeError):
    """Host limits could not be restored; retain capacity until cleanup."""


class SessionBudgets:
    """Reserve immutable budgets; callers must enforce them outside this model.

    IDs are opaque local labels. They do not authenticate a user. This model has
    no persistence, expiration, device allocation, or host-level accounting.
    """
    def __init__(self, capacity: Budget):
        if not isinstance(capacity, Budget):
            raise TypeError("capacity must be a Budget")
        self._capacity = capacity
        self._reservations = {}
        self._lock = Lock()

    def reserve(self, session_id: str, budget: Budget) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        if len(session_id) > 128:
            raise ValueError("session_id exceeds 128 characters")
        if not isinstance(budget, Budget):
            raise TypeError("budget must be a Budget")
        if budget.cpu_units == 0 or budget.memory_mib == 0:
            raise ValueError("sessions require positive CPU and memory budgets")
        with self._lock:
            if session_id in self._reservations:
                raise AdmissionError("session already reserved")
            self._check_capacity(session_id, budget)
            self._reservations[session_id] = budget

    def _check_capacity(self, session_id, budget):
        for field in ('cpu_units', 'memory_mib', 'encoder_slots'):
            used = sum(getattr(b, field) for key, b in self._reservations.items() if key != session_id)
            if used + getattr(budget, field) > getattr(self._capacity, field):
                raise AdmissionError('insufficient ' + field)

    def resize(self, session_id, budget):
        if not isinstance(budget, Budget) or not budget.cpu_units or not budget.memory_mib:
            raise ValueError('sessions require positive CPU and memory budgets')
        with self._lock:
            previous = self._reservations[session_id]
            self._check_capacity(session_id, budget)
            self._reservations[session_id] = budget
            return previous

    def release(self, session_id: str) -> bool:
        """Idempotent bookkeeping cleanup; does not stop an OS workload."""
        with self._lock:
            return self._reservations.pop(session_id, None) is not None

    def snapshot(self):
        """Return an immutable copy, never a mutable view of internal state."""
        with self._lock:
            return MappingProxyType(dict(self._reservations))
