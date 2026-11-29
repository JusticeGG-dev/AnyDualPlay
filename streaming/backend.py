# SPDX-License-Identifier: Apache-2.0
"""Reuse M001 X11 supervisor for a non-root two-session loopback experiment."""
from pathlib import Path
from core.session_budget import Budget, SessionBudgets, AdmissionError
from platforms.linux.poc.session import Session
from platforms.linux.poc.validate import ppm_to_png


class LocalX11Backend:
    capabilities = frozenset({'input','video'})
    def __init__(self, directory, probe):
        self.directory = Path(directory)
        self.probe = probe
        self.budgets = SessionBudgets(Budget(2,1280,0))
        self.sessions = {}

    def start(self, sid, budget):
        if budget != Budget(1,640,0):
            raise ValueError('local backend uses fixed bookkeeping/per-process limits')
        free = [name for name in ('alpha','beta') if name not in self.budgets.snapshot()]
        if not free:
            raise AdmissionError('only two owned sessions')
        session = Session(free[0], self.budgets, self.directory / sid, self.probe)
        self.sessions[sid] = session
        session.start()

    def alive(self, sid):
        session = self.sessions.get(sid)
        return session is not None and session.state == 'running' and all(p.poll() is None for p in session.children)

    def stop(self, sid):
        session = self.sessions.get(sid)
        if session is not None:
            session.stop()
            del self.sessions[sid]

    def input(self, sid):
        from platforms.linux.poc.session import wait_for
        session = self.sessions[sid]
        before = len(session.events())
        session.command('key')
        wait_for(lambda: len(session.events()) == before + 1)
        return before + 1

    def frame(self, sid):
        session = self.sessions[sid]
        target = session.directory / 'transport.ppm'
        session.command('capture', str(target))
        return ppm_to_png(target.read_bytes())
