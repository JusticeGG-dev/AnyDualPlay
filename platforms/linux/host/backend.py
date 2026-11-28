# SPDX-License-Identifier: Apache-2.0
"""Adapt the verified two-owned-workload controller; no arbitrary app execution."""
import base64
from core.session_budget import AdmissionError
from platforms.linux.poc.validate import ppm_to_png


class LinuxHostBackend:
    capabilities = frozenset({'input', 'video', 'user', 'cpu', 'ram'})

    def __init__(self, controller):
        self.controller = controller
        self.slots = {}

    def start(self, session_id, budget):
        if session_id in self.slots:
            raise AdmissionError('duplicate backend session')
        free = [name for name in ('alpha', 'beta') if name not in self.slots.values()
                and name not in self.controller.budgets.snapshot()]
        if not free:
            raise AdmissionError('only two owned workload slots are available')
        slot = free[0]
        self.slots[session_id] = slot
        self.controller.start(slot, budget)

    def stop(self, session_id):
        slot = self.slots.get(session_id)
        if slot is not None:
            self.controller.stop(slot)
            del self.slots[session_id]

    def alive(self, session_id):
        slot = self.slots.get(session_id)
        return slot is not None and self.controller.properties(slot).get('ActiveState') == 'active'

    def input(self, session_id):
        return self.controller.command(self.slots[session_id], 'key')['events']

    def frame(self, session_id):
        reply = self.controller.command(self.slots[session_id], 'frame')
        return ppm_to_png(base64.b64decode(reply['ppm_base64'], validate=True))
