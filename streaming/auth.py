# SPDX-License-Identifier: Apache-2.0
"""Ephemeral operator-approved pairing; standard TLS carries bearer credentials."""
import secrets
import threading
import time


class Grants:
    def __init__(self, engine, clock=time.monotonic):
        self.engine = engine
        self.clock = clock
        self.lock = threading.RLock()
        self.codes = {}
        self.tokens = {}

    def approve(self, access, ttl=60):
        with self.lock:
            self.engine.authorize(access)
            self._prune()
            if len(self.codes) >= 16:
                raise RuntimeError('pairing capacity reached')
            self.codes = {k:v for k,v in self.codes.items() if v[0].session_id != access.session_id}
            code = secrets.token_urlsafe(32)
            self.codes[code] = (access, self.clock() + min(max(ttl, 1), 60))
            return code

    def _prune(self):
        now = self.clock()
        self.codes = {key: value for key, value in self.codes.items() if value[1] > now}
        self.tokens = {key: value for key, value in self.tokens.items() if value['expires'] > now}

    def pair(self, code):
        with self.lock:
            self._prune()
            if not isinstance(code, str) or len(code) > 128 or code not in self.codes:
                raise PermissionError('pairing denied')
            if len(self.tokens) >= 16:
                raise PermissionError('grant capacity reached')
            access, _ = self.codes.pop(code)
            self.engine.authorize(access)
            self.tokens = {k:v for k,v in self.tokens.items() if v['access'].session_id != access.session_id}
            token = secrets.token_urlsafe(32)
            self.tokens[token] = {'access': access, 'expires': self.clock() + 300,
                                  'epoch': 0, 'sequence': 0}
            return token

    def _grant(self, token):
        self._prune()
        if not isinstance(token, str) or len(token) > 128 or token not in self.tokens:
            raise PermissionError('grant denied')
        grant = self.tokens[token]
        self.engine.authorize(grant['access'])
        return grant

    def connect(self, token):
        with self.lock:
            grant = self._grant(token)
            grant['epoch'] += 1
            grant['sequence'] = 0
            return {'epoch': grant['epoch'], 'session': grant['access'].session_id}

    def action(self, token, epoch, operation):
        # Bounded operations share the revocation lock: after revoke returns no
        # earlier authorized write/input is still in progress. Lab throughput only.
        with self.lock:
            grant = self._grant(token)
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
            self.codes = {k:v for k,v in self.codes.items() if v[0].session_id != session_id}
            self.tokens = {k:v for k,v in self.tokens.items() if v['access'].session_id != session_id}
