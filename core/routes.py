# SPDX-License-Identifier: Apache-2.0
"""Bounded software-only peripheral/PCM routes. No physical device adapter."""
from collections import deque


class LocalRoutes:
    def __init__(self, engine, lock):
        self.engine = engine
        self.lock = lock
        self.ports = {}

    def bind(self, access, port, kind):
        if not isinstance(port, str) or not port.startswith('virtual:') or len(port) > 128:
            raise ValueError('only explicitly virtual endpoints are implemented')
        if kind not in ('input', 'pcm'):
            raise ValueError('unsupported virtual route')
        with self.lock:
            self.engine.authorize(access)
            if port in self.ports:
                raise ValueError('endpoint already assigned')
            self.ports[port] = (access.session_id, kind, deque())

    def _route(self, access, port, kind):
        self.engine.authorize(access)
        entry = self.ports.get(port)
        if entry is None or entry[0] != access.session_id or entry[1] != kind:
            raise PermissionError('endpoint is not assigned to this session')
        return entry[2]

    def key(self, access, port):
        with self.lock:
            self._route(access, port, 'input')
            return self.engine.send_key(access)

    def push_pcm(self, access, port, payload):
        # Fixed software contract: signed little-endian 16-bit stereo, 48000 Hz.
        if not isinstance(payload, bytes) or not payload or len(payload) > 8192 or len(payload) % 4:
            raise ValueError('expected 1..2048 complete stereo PCM frames')
        with self.lock:
            queue = self._route(access, port, 'pcm')
            if len(queue) >= 4:
                raise BufferError('audio queue full; explicit backpressure')
            queue.append(payload)

    def pop_pcm(self, access, port):
        with self.lock:
            queue = self._route(access, port, 'pcm')
            return queue.popleft() if queue else None

    def release(self, session_id):
        with self.lock:
            for port, entry in list(self.ports.items()):
                if entry[0] == session_id:
                    del self.ports[port]
