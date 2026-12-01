# SPDX-License-Identifier: Apache-2.0
"""Bounded H.264/AAC segments from one owned X11 display and one private sink."""
from contextlib import contextmanager
import os
from pathlib import Path
import selectors
import subprocess
import threading
import time

DURATION = 6
MAX_SEGMENT_BYTES = 4 * 1024 * 1024
PART_BYTES = 188 * 128
PART_INTERVAL = 0.05


class LiveH264:
    def __init__(self, backend, audio, executable):
        self.backend = backend
        self.audio = audio
        self.executable = str(executable)
        self.active = threading.Lock()

    @contextmanager
    def open(self, access, closed):
        if not self.active.acquire(blocking=False):
            raise RuntimeError('one H.264 stream per media worker')
        try:
            session = self.backend.sessions[access.session_id]
            with subprocess.Popen([
                self.executable, '-hide_banner', '-loglevel', 'error', '-nostdin',
                '-filter_threads', '1', '-thread_queue_size', '8', '-f', 'x11grab',
                '-framerate', '30', '-video_size', '1280x720', '-i', session.env['DISPLAY'],
                '-thread_queue_size', '16', '-f', 'pulse', '-fragment_size', '4800',
                '-i', session.identity + '.monitor', '-map', '0:v:0', '-map', '1:a:0',
                '-t', str(DURATION), '-fps_mode', 'passthrough',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'zerolatency',
                '-threads:v', '2', '-pix_fmt', 'yuv420p', '-g', '30',
                '-maxrate', '2500k', '-bufsize', '500k',
                '-c:a', 'aac', '-b:a', '64k', '-threads:a', '1', '-ac', '1', '-ar', '48000',
                '-muxdelay', '0', '-muxpreload', '0', '-flush_packets', '1',
                '-f', 'mpegts', 'pipe:1',
            ], executable=self.executable, env={**self.audio.env, **session.env},
               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as encoder:
                try:
                    yield self._parts(encoder, closed)
                finally:
                    if encoder.poll() is None:
                        encoder.kill()
                    encoder.wait(timeout=2)
        finally:
            self.active.release()

    @staticmethod
    def _parts(encoder, closed):
        deadline = time.monotonic() + DURATION + 6
        pending = bytearray()
        total = 0
        last_part = time.monotonic()
        with selectors.DefaultSelector() as selector:
            selector.register(encoder.stdout, selectors.EVENT_READ)
            while not closed.is_set():
                if time.monotonic() >= deadline:
                    raise TimeoutError('H.264 segment exceeded its time bound')
                now = time.monotonic()
                aligned = len(pending) // 188 * 188
                if aligned and now - last_part >= PART_INTERVAL:
                    yield bytes(pending[:aligned])
                    del pending[:aligned]
                    last_part = now
                if not selector.select(timeout=PART_INTERVAL / 2):
                    continue
                chunk = os.read(encoder.stdout.fileno(), PART_BYTES - len(pending))
                if not chunk:
                    if encoder.wait(timeout=2) or not total or (total % 188):
                        raise RuntimeError('incomplete H.264/AAC transport output')
                    if pending:
                        yield bytes(pending)
                    return
                pending.extend(chunk)
                total += len(chunk)
                if total > MAX_SEGMENT_BYTES:
                    raise ValueError('H.264 segment exceeded its byte bound')
                if len(pending) == PART_BYTES:
                    yield bytes(pending)
                    pending.clear()
                    last_part = time.monotonic()


def deployed_codec(path):
    """The operator selects one absolute installed executable, never a request."""
    path = Path(path)
    if not path.is_absolute():
        raise ValueError('FFmpeg path must be absolute')
    path = path.resolve(strict=True)
    for entry in (path, *path.parents):
        info = entry.stat()
        if info.st_uid != 0 or info.st_mode & 0o022:
            raise PermissionError('FFmpeg and its directories must be root-controlled')
    if not path.is_file() or not os.access(path, os.X_OK):
        raise ValueError('FFmpeg executable is unavailable')
    return path
