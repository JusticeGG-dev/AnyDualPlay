# SPDX-License-Identifier: Apache-2.0
"""Ephemeral operator-approved pairing; standard TLS carries bearer credentials."""
from contextlib import contextmanager
import secrets
import threading
import time
from weakref import WeakValueDictionary


class Grants:
    def __init__(self, engine, clock=time.monotonic):
        self.engine = engine
        self.clock = clock
        self.lock = threading.RLock()
        self.gates = WeakValueDictionary()
        self.codes = {}
        self.tokens = {}

    def _gate(self, session_id):
        # Call under the registry lock. Active operations keep a strong reference.
        gate = self.gates.get(session_id)
        if gate is None:
            gate = threading.RLock()
            self.gates[session_id] = gate
        return gate

    def _prune(self):
        now = self.clock()
        self.codes = {key: value for key, value in self.codes.items() if value[1] > now}
        self.tokens = {key: value for key, value in self.tokens.items() if value['expires'] > now}

    def approve(self, access, ttl=60):
        self.engine.authorize(access)
        with self.lock:
            gate = self._gate(access.session_id)
        with gate, self.lock:
            self._prune()
            if len(self.codes) >= 16:
                raise RuntimeError('pairing capacity reached')
            self.codes = {k: v for k, v in self.codes.items() if v[0].session_id != access.session_id}
            code = secrets.token_urlsafe(32)
            self.codes[code] = (access, self.clock() + min(max(ttl, 1), 60))
            return code

    def pair(self, code):
        with self.lock:
            self._prune()
            if not isinstance(code, str) or len(code) > 128 or code not in self.codes:
                raise PermissionError('pairing denied')
            access, _ = self.codes[code]
            gate = self._gate(access.session_id)
        with gate:
            self.engine.authorize(access)
            with self.lock:
                self._prune()
                if code not in self.codes:
                    raise PermissionError('pairing denied')
                if len(self.tokens) >= 16:
                    raise PermissionError('grant capacity reached')
                self.codes.pop(code)
                self.tokens = {k: v for k, v in self.tokens.items() if v['access'].session_id != access.session_id}
                token = secrets.token_urlsafe(32)
                self.tokens[token] = {'access': access, 'expires': self.clock() + 300,
                                      'epoch': 0, 'sequence': 0}
                return token

    def _grant(self, token):
        self._prune()
        if not isinstance(token, str) or len(token) > 128 or token not in self.tokens:
            raise PermissionError('grant denied')
        return self.tokens[token]

    @contextmanager
    def _authorized(self, token):
        with self.lock:
            grant = self._grant(token)
            gate = self._gate(grant['access'].session_id)
        with gate:
            with self.lock:
                grant = self._grant(token)
            self.engine.authorize(grant['access'])
            yield grant

    def connect(self, token):
        with self._authorized(token) as grant:
            grant['epoch'] += 1
            grant['sequence'] = 0
            return {'epoch': grant['epoch'], 'session': grant['access'].session_id}

    def action(self, token, epoch, operation):
        # A bounded write/input and its revocation serialize for one session.
        # A slow media client leaves the registry and peer sessions available.
        with self._authorized(token) as grant:
            if type(epoch) is not int or epoch < 1 or epoch != grant['epoch']:
                raise PermissionError('stale connection')
            return operation(grant)

    def key(self, token, epoch, sequence):
        def send(grant):
            if type(sequence) is not int or sequence != grant['sequence'] + 1:
                raise PermissionError('input sequence denied')
            # Consume before routing: a timeout cannot replay an already delivered input.
            grant['sequence'] = sequence
            return self.engine.send_key(grant['access'])
        return self.action(token, epoch, send)

    def revoke(self, session_id):
        with self.lock:
            gate = self._gate(session_id)
        with gate, self.lock:
            self.codes = {k: v for k, v in self.codes.items() if v[0].session_id != session_id}
            self.tokens = {k: v for k, v in self.tokens.items() if v['access'].session_id != session_id}
