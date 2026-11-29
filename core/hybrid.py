# SPDX-License-Identifier: Apache-2.0
"""Allocate operator-approved, already provisioned slots across existing lab hosts."""
from dataclasses import dataclass, field
from enum import Enum
import hashlib
from pathlib import Path
from threading import Lock

from core.engine import UnsupportedCapability
from core.session_budget import AdmissionError, Budget
from streaming.client import Client


class Workload(str, Enum):
    LINUX_PROBE = 'linux-probe'
    GAME_BOY_MGBA = 'game-boy-mgba'
    GAME_BOY_GAMBATTE = 'game-boy-gambatte'
    PS4_NATIVE = 'ps4-native'
    PS5_NATIVE = 'ps5-native'
    XBOX_ONE_NATIVE = 'xbox-one-native'
    XBOX_SERIES_NATIVE = 'xbox-series-native'
    PS4_EMULATION = 'ps4-emulation'
    PS5_EMULATION = 'ps5-emulation'
    XBOX_ONE_EMULATION = 'xbox-one-emulation'
    XBOX_SERIES_EMULATION = 'xbox-series-emulation'
    MIRRORING = 'mirroring'
    REMOTE_PLAY = 'remote-play'


SUPPORTED = frozenset({Workload.LINUX_PROBE, Workload.GAME_BOY_MGBA, Workload.GAME_BOY_GAMBATTE})
LAB_BUDGET = Budget(1, 640, 0)
LAB_ROUTES = frozenset({'software-video', 'software-pcm', 'virtual-button'})


@dataclass(frozen=True)
class HostSlot:
    """Trusted operator inventory for one subject-bound, single-use pairing code."""
    host: str
    endpoint: str
    certificate: Path
    workload: Workload
    owner: str


@dataclass(frozen=True)
class ApprovedPairing:
    slot: HostSlot
    _client: Client = field(repr=False)
    _code: str = field(repr=False)

    def client_settings(self):
        """Transfer the one-use code to an approved client over private local IPC."""
        return {'url': self.slot.endpoint, 'certificate': str(self.slot.certificate), 'code': self._code}

    def connect(self):
        self._client.pair(self._code)
        return PlacedSession(self.slot.host, self._client)


@dataclass(frozen=True)
class PlacedSession:
    host: str
    client: Client

    def revoke(self):
        status, _ = self.client.request('/revoke', {})
        if status != 200:
            raise PermissionError('host could not confirm revocation')


class HybridCoordinator:
    """One-shot placement for an operator's private inventory.

    A selected code is consumed before network I/O. If its outcome is uncertain,
    the operator can revoke the host slot and issue a fresh code. The coordinator
    never retries on a different host after a pairing attempt.
    """
    def __init__(self):
        self._available = []
        self._seen = set()
        self._lock = Lock()

    def approve_slot(self, slot, pairing_code):
        if not isinstance(slot, HostSlot) or slot.workload not in SUPPORTED:
            raise UnsupportedCapability('host workload has no implemented adapter')
        if not all(isinstance(value, str) and value.strip() and len(value) <= 128
                   for value in (slot.host, slot.owner, pairing_code)):
            raise ValueError('expected host, owner and bounded operator pairing code')
        client = Client(slot.endpoint, slot.certificate)
        if not client.port:
            raise ValueError('the selected host requires an explicit tunnel or lab port')
        identity = (client.port, hashlib.sha256(pairing_code.encode()).digest())
        with self._lock:
            if identity in self._seen:
                raise ValueError('pairing code already registered for this endpoint')
            if len(self._seen) >= 64:
                raise AdmissionError('operator inventory is full')
            self._seen.add(identity)
            self._available.append(ApprovedPairing(slot, client, pairing_code))

    def claim(self, owner, workload, *, required=(), budget=LAB_BUDGET):
        """Remove an approved offer before pairing or handing it to the native SDK."""
        if workload not in SUPPORTED or set(required) - LAB_ROUTES or budget != LAB_BUDGET:
            raise UnsupportedCapability('requested execution, route or budget is unavailable')
        with self._lock:
            for index, pairing in enumerate(self._available):
                if pairing.slot.owner == owner and pairing.slot.workload == workload:
                    return self._available.pop(index)
        raise AdmissionError('no operator-approved slot for this owner and workload')

    def place(self, owner, workload, *, required=(), budget=LAB_BUDGET):
        return self.claim(owner, workload, required=required, budget=budget).connect()
