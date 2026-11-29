# SPDX-License-Identifier: Apache-2.0
"""Reproduce private three- and four-session streaming, codec, and game evidence."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import threading
import time

from core.engine import SessionEngine
from core.session_budget import AdmissionError, Budget
from platforms.linux.host.gpu import render_devices, validate_vaapi_h264
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.client import Client
from streaming.experiment import make_certificate
from streaming.media import PrivateAudio, tone_frequency
from streaming.phase5_games import launch_games, run_freeciv
from streaming.phase5_video import measure
from streaming.server import LabServer

SESSION_BUDGET = Budget(1, 640, 0)


def observe_streams(clients, identities):
    barrier = threading.Barrier(len(clients))

    def stream(client):
        barrier.wait(timeout=5)
        started = time.monotonic()
        result = client.stream()
        return started, time.monotonic(), result

    with ThreadPoolExecutor(max_workers=len(clients)) as pool:
        observations = list(pool.map(stream, clients))
    overlap = min(item[1] for item in observations) - max(item[0] for item in observations)
    if overlap <= 0:
        raise RuntimeError('no overlap between the client stream windows')
    metrics = []
    for identity, (_, _, result) in zip(identities, observations, strict=True):
        if (result['video_frames'] != 10 or result['audio_chunks'] != 10
                or abs(result['audio_frequency_median_hz'] - tone_frequency(identity)) >= 35):
            raise RuntimeError(f'incomplete or crossed media route for {identity}: {result}')
        metrics.append({'session': identity, **result})
    return {'overlap_seconds': round(overlap, 3), 'clients': metrics}


def verify_input(clients):
    def digest(client):
        return hashlib.sha256(client.frame()[0]).hexdigest()

    previous = [digest(client) for client in clients]
    if len(set(previous)) != len(clients):
        raise RuntimeError('initial client frames are not distinct')
    timings = []
    for index, client in enumerate(clients):
        started = time.monotonic()
        if client.key() != 1:
            raise RuntimeError('unexpected per-session input count')
        active = digest(client)
        timings.append(round((time.monotonic() - started) * 1000, 2))
        if active == previous[index] or any(
            digest(peer) != previous[other] for other, peer in enumerate(clients) if other != index
        ):
            raise RuntimeError('owned input did not change only the requested framebuffer')
        previous[index] = active
    return timings


def workload(count, root, record):
    probe = root / 'probe'
    subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2', 'platforms/linux/poc/probe.c',
                    '-o', str(probe), '-lX11', '-lXtst'], check=True, timeout=30)
    backend = LocalX11Backend(root, probe, max_sessions=count, screen_size=(640, 480))
    engine = SessionEngine(backend, Budget(count, count * SESSION_BUDGET.memory_mib, 0))
    audio = server = thread = None
    try:
        accesses = [engine.start(name, SESSION_BUDGET) for name in backend.identities]
        try:
            engine.start('over-capacity', SESSION_BUDGET)
        except AdmissionError:
            record['over_capacity_denied'] = True
        else:
            raise AssertionError('over-capacity start was admitted')
        sessions = [backend.sessions[access.session_id] for access in accesses]
        record['distinct_x_displays'] = len({session.env['DISPLAY'] for session in sessions})
        if record['distinct_x_displays'] != count:
            raise RuntimeError('X display collision')
        audio = PrivateAudio(root / 'audio', max_sessions=count)
        audio.start()
        time.sleep(0.5)
        cert, key = make_certificate(root)
        grants = Grants(engine)
        server = LabServer(('127.0.0.1', 0), cert, key, grants, backend, audio, cache_capacity=count)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        url = f'https://127.0.0.1:{server.server_address[1]}'
        clients = []
        for access in accesses:
            client = Client(url, cert)
            client.pair(grants.approve(access))
            clients.append(client)
        record['input_to_decoded_pixel_ms'] = verify_input(clients)
        record['streaming'] = observe_streams(clients, backend.identities)
        record['jpeg_cache'] = {'hit_count': server.cache_hits, 'encode_count': server.encodes}
        if clients[0].request('/revoke', {})[0] != 200 or clients[0].request('/frame')[0] != 401:
            raise RuntimeError('revoked client retained media access')
        if any(client.request('/frame')[0] != 200 for client in clients[1:]):
            raise RuntimeError('a peer was affected by revocation')
        record['peer_survived_revoke'] = True

        record['games'], games = launch_games(engine, accesses)
        record['games_alive_at_encode_start'] = all(game.poll() is None for game in games)
        with ThreadPoolExecutor(max_workers=count) as pool:
            videos = list(pool.map(lambda session: measure(session, audio.env, root), sessions))
        for observation, game in zip(record['games'], games, strict=True):
            observation['exit_status_at_encode_end'] = game.poll()
            observation['alive_at_encode_end'] = observation['exit_status_at_encode_end'] is None
        record['games_simultaneously_alive'] = (record['games_alive_at_encode_start'] and
                                                all(item['alive_at_encode_end'] for item in record['games']))
        record['video'] = videos
        if count == 4:
            try:
                record['multiplayer'] = run_freeciv(sessions[:2], root)
            except (OSError, RuntimeError, TimeoutError, subprocess.SubprocessError) as exc:
                record['multiplayer'] = {'game': 'Freeciv', 'result': 'unverified',
                                         'reason': str(exc) if isinstance(exc, (TimeoutError, RuntimeError))
                                         else type(exc).__name__}
    finally:
        errors = []
        if server:
            server.closed.set()
            if thread and thread.is_alive():
                server.shutdown()
            server.server_close()
            if thread and thread.ident is not None:
                thread.join(timeout=5)
        for resource in (audio, engine):
            if resource is not None:
                try:
                    resource.close()
                except Exception as exc:
                    errors.append(type(exc).__name__)
        record['cleanup'] = {'reservations_empty': not engine.budgets.snapshot(),
                             'backend_empty': not backend.sessions, 'errors': errors}
        if errors or engine.budgets.snapshot() or backend.sessions:
            raise RuntimeError('owned loopback cleanup unresolved')


def run(output, revision, *, render_device=None):
    if platform.system() != 'Linux' or os.geteuid() == 0:
        raise RuntimeError('requires non-root disposable Linux')
    output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': revision, 'kernel': platform.release(), 'machine': platform.machine(),
              'listener': '127.0.0.1', 'physical_validation': False, 'trials': [],
              'drm_render_devices': render_devices(), 'hardware_encoding_tested': False}
    try:
        record['ffmpeg'] = subprocess.check_output(['ffmpeg', '-version'], text=True, timeout=5).splitlines()[0]
        record['packages'] = subprocess.check_output(
            ['dpkg-query', '-W', '-f=${Package}=${Version}\n', 'xbill', 'xmahjongg',
             'freeciv-client-gtk3', 'freeciv-server'], text=True, timeout=5,
        ).splitlines()
        if render_device is not None:
            record['hardware_validation'] = validate_vaapi_h264(render_device)
            record['hardware_encoding_tested'] = True
        for count in (3, 4):
            trial = {'sessions': count}
            record['trials'].append(trial)
            with tempfile.TemporaryDirectory(prefix='adp-multiplay-') as temporary:
                workload(count, Path(temporary), trial)
        record['result'] = 'passed-software-loopback'
    except BaseException as exc:
        record.update(result='failed', error_type=type(exc).__name__)
        raise
    finally:
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--render-device', help='explicit authorized DRM node for a bounded VA-API probe')
    options = parser.parse_args()
    run(options.output, options.source_revision, render_device=options.render_device)
