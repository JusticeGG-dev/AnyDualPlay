# SPDX-License-Identifier: Apache-2.0
"""Reuse the X11 supervisor for the non-root loopback experiment."""
from pathlib import Path
from core.session_budget import Budget, SessionBudgets, AdmissionError
from platforms.linux.poc.session import Session
from platforms.linux.poc.validate import ppm_to_png
from platforms.linux.slots import session_slots


class LocalX11Backend:
    capabilities = frozenset({'input','video'})
    def __init__(self, directory, probe, *, max_sessions=2, screen_size=(320, 200), identity=None, motion=False):
        self.directory = Path(directory)
        self.probe = probe
        self.identities = session_slots(max_sessions) if identity is None else (identity,)
        self.screen_size = screen_size
        self.motion = motion
        self.budgets = SessionBudgets(Budget(max_sessions, 640 * max_sessions, 0))
        self.sessions = {}

    def start(self, sid, budget):
        if budget != Budget(1,640,0):
            raise ValueError('local backend uses fixed bookkeeping/per-process limits')
        if sid in self.sessions:
            raise AdmissionError('duplicate backend session')
        occupied = {session.identity for session in self.sessions.values()}
        free = [name for name in self.identities if name not in occupied]
        if not free:
            raise AdmissionError('all configured local workload slots are occupied')
        session = Session(free[0], self.budgets, self.directory / sid, self.probe,
                          screen_size=self.screen_size, motion=self.motion)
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
