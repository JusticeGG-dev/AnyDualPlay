# SPDX-License-Identifier: Apache-2.0
"""Run the TLS, X11 and PCM lab pipeline as one unprivileged systemd service."""
import argparse
import base64
from contextlib import ExitStack
import json
import os
from pathlib import Path
import signal
import threading
import traceback

from core.engine import SessionEngine
from core.session_budget import Budget
from platforms.linux.host.worker import atomic_write
from platforms.linux.poc.session import wait_for
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.linux_soak import audible_tone
from streaming.media import PrivateAudio, tone_frequency
from streaming.live_h264 import LiveH264
from streaming.server import LabServer
from streaming.tls import make_certificate


def run(identity, runtime, probe, ffmpeg=None):
    if os.geteuid() == 0:
        raise PermissionError('the media worker requires an unprivileged service user')
    budget = Budget(1, 640, 0)
    stopped = threading.Event()
    signal.signal(signal.SIGTERM, lambda _signal, _frame: stopped.set())
    with ExitStack() as cleanup:
        backend = LocalX11Backend(runtime, probe, max_sessions=1, screen_size=(1280, 720), identity=identity, motion=ffmpeg is not None)
        engine = SessionEngine(backend, budget)
        audio = PrivateAudio(runtime / 'audio', max_sessions=1, identity=identity, executable=ffmpeg or 'ffmpeg')
        cleanup.callback(engine.close)
        cleanup.callback(audio.close)
        access = engine.start(identity, budget)
        session = backend.sessions[access.session_id]
        audio.start()
        wait_for(lambda: audible_tone(audio, identity, tone_frequency(identity)), timeout=8)
        cert, key = make_certificate(runtime)
        grants = Grants(engine)
        server = LabServer(('127.0.0.1', 0), cert, key, grants, backend, audio,
                           video_frames=30, fps=30, audio_every=3, cache_capacity=1,
                           live_h264=None if ffmpeg is None else LiveH264(backend, audio, ffmpeg))
        thread = threading.Thread(target=server.serve_forever)
        thread.start()

        def stop_server():
            server.closed.set()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
            if thread.is_alive():
                raise RuntimeError('media thread did not stop')

        cleanup.callback(stop_server)
        atomic_write(runtime / 'ready.json', {
            'ready': True, 'uid': os.getuid(), 'port': server.server_port,
            'worker_pid': os.getpid(), 'xvfb_pid': session.server.pid, 'app_pid': session.app.pid,
            'pulse_pid': audio.children[0].pid, 'media_pids': [p.pid for p in audio.children[1:]],
        })
        request = runtime / 'request.json'
        while not stopped.wait(.025) and backend.alive(access.session_id):
            try:
                data = json.loads(request.read_text())
                request.unlink()
            except FileNotFoundError:
                continue
            response = {'id': data['id']}
            try:
                operation = data['op']
                if operation == 'approve':
                    response['code'] = grants.approve(access)
                elif operation == 'revoke':
                    grants.revoke(access.session_id)
                    response['revoked'] = True
                elif operation == 'key':
                    response['events'] = engine.send_key(access)
                elif operation == 'frame':
                    with engine.lock:
                        engine.frame(access)
                        response['ppm_base64'] = base64.b64encode(
                            (session.directory / 'transport.ppm').read_bytes()).decode('ascii')
                elif operation == 'peer_permissions':
                    try:
                        Path(data['path']).stat()
                    except PermissionError:
                        response['peer_runtime_denied'] = True
                    else:
                        response['peer_runtime_denied'] = False
                    try:
                        os.kill(int(data['pid']), 0)
                    except PermissionError:
                        response['peer_signal_denied'] = True
                    else:
                        response['peer_signal_denied'] = False
                elif operation == 'crash_app':
                    session.app.kill()
                    response['crashed'] = True
                elif operation == 'capture_start':
                    from platforms.linux.host.persistent_media import start
                    response['capture_pid'] = start(session, audio, runtime).pid
                elif operation == 'capture_finish':
                    from platforms.linux.host.persistent_media import finish
                    response['capture'] = finish(session, runtime)
                elif operation == 'game':
                    from platforms.linux.host.freeciv_save import game_command
                    response.update(game_command(runtime, data))
                else:
                    raise ValueError('unsupported integrated host operation')
            except Exception as exc:
                response['error'] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
            atomic_write(runtime / 'response.json', response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('identity')
    parser.add_argument('runtime', type=Path)
    parser.add_argument('probe', type=Path)
    parser.add_argument('--ffmpeg', type=Path)
    args = parser.parse_args()
    try:
        run(args.identity, args.runtime, args.probe, args.ffmpeg)
    except Exception as exc:
        atomic_write(args.runtime / 'ready.json', {
            'ready': False, 'error': type(exc).__name__, 'errno': getattr(exc, 'errno', None),
            'trace': [{'file': Path(frame.filename).name, 'line': frame.lineno, 'function': frame.name}
                      for frame in traceback.extract_tb(exc.__traceback__)],
        })
        raise


if __name__ == '__main__':
    main()
