# SPDX-License-Identifier: Apache-2.0
"""Compare media scheduling and exercise two concurrent TLS sessions on disposable Linux."""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time

from core.engine import SessionEngine
from core.session_budget import Budget
from platforms.linux.poc.session import wait_for
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.client import Client
from streaming.tls import make_certificate
from streaming.media import LAB_VIEWPORTS, PrivateAudio
from streaming.server import LabServer


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def frame_digest(client):
    return hashlib.sha256(client.frame()[0]).digest()


def verify_segment(client, viewport, frequency):
    observation = client.stream(max_parts=40)
    require(observation['video_resolutions'] == [list(viewport)], 'wrong decoded resolution')
    require(observation['video_frames'] == 30 and observation['audio_chunks'] == 10,
            'incomplete video or audio segment')
    observed = observation['audio_frequency_median_hz']
    require(abs(observed - frequency) < 35, f'wrong session audio: expected {frequency} Hz, observed {observed} Hz')
    return observation


def audible_tone(audio, sink, expected):
    samples = array('h', audio.capture(sink))
    if sys.byteorder != 'little':
        samples.byteswap()
    crossings = sum(a <= 0 < b for a, b in zip(samples, samples[1:]))
    return abs(crossings * 48000 / len(samples) - expected) < 35


def interrupt(client):
    with closing(http.client.HTTPSConnection(client.host, client.port, context=client.context,
                                               timeout=10)) as connection:
        connection.request('GET', '/avstream', headers={'Authorization': 'Bearer ' + client.token,
                           'X-Connection-Epoch': str(client.epoch)})
        with connection.getresponse() as response:
            require(response.status == 200 and len(response.read(128)) == 128, 'no active stream to interrupt')
    old_epoch = client.epoch
    client.connect()
    fresh_epoch = client.epoch
    require(fresh_epoch > old_epoch, 'reconnect did not rotate the epoch')
    try:
        client.epoch = old_epoch
        require(client.request('/frame')[0] == 401, 'stale connection still has access')
    finally:
        client.epoch = fresh_epoch


def collect(client, viewport, frequency, start, finish):
    rates, first_frames = [], []
    start.wait(timeout=10)
    began = time.monotonic()
    while True:
        observation = verify_segment(client, viewport, frequency)
        rates.append(observation['observed_video_fps'])
        first_frames.append(observation['first_decoded_frame_ms'])
        if time.monotonic() >= finish:
            return {'segments': len(rates), 'frames': len(rates) * 30, 'audio_chunks': len(rates) * 10,
                    'seconds': time.monotonic() - began, 'fps_median': statistics.median(rates),
                    'fps_min': min(rates), 'first_decoded_ms_median': statistics.median(first_frames),
                    'first_decoded_ms_max': max(first_frames)}


def exercise(root, probe, viewport, seconds, *, fixed_delay=False):
    budget = Budget(1, 640, 0)
    backend = LocalX11Backend(root, probe, screen_size=viewport)
    engine = SessionEngine(backend, Budget(2, 1280, 0))
    audio = PrivateAudio(root / 'audio')
    with ExitStack() as cleanup:
        cleanup.callback(audio.close)
        cleanup.callback(engine.close)
        accesses = [engine.start(owner, budget) for owner in ('soak-a', 'soak-b')]
        audio.start()
        # PulseAudio can publish silent monitor buffers before its tone sources start.
        for sink, frequency in zip(backend.identities, (440, 880), strict=True):
            wait_for(lambda: audible_tone(audio, sink, frequency), timeout=6)
        cert, key = make_certificate(root)
        grants = Grants(engine)
        server = LabServer(('127.0.0.1', 0), cert, key, grants, backend, audio,
                           video_frames=30, fps=30, audio_every=3, fixed_delay=fixed_delay)
        worker = threading.Thread(target=server.serve_forever)
        worker.start()

        def stop():
            server.closed.set()
            server.shutdown()
            server.server_close()
            worker.join(timeout=5)
            require(not worker.is_alive(), 'server thread leaked')

        cleanup.callback(stop)
        clients = [Client(f'https://127.0.0.1:{server.server_port}', cert) for _ in accesses]
        for client, access in zip(clients, accesses, strict=True):
            client.pair(grants.approve(access))
            require(client.tls_version == 'TLSv1.3', 'wrong TLS version')

        before = [frame_digest(client) for client in clients]
        require(before[0] != before[1], 'session contents are indistinguishable')
        timings = []
        for index, client in enumerate(clients):
            started = time.monotonic()
            require(client.key() == 1, 'key was not routed')
            changed = wait_for(lambda: (digest := frame_digest(client)) != before[index] and digest, timeout=2)
            timings.append((time.monotonic() - started) * 1000)
            require(frame_digest(clients[1-index]) == before[1-index], 'input changed peer pixels')
            before[index] = changed

        finish = time.monotonic() + seconds
        start = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(collect, client, viewport, frequency, start, finish)
                     for client, frequency in zip(clients, (440, 880), strict=True)]
            observations = [task.result() for task in tasks]
        require(all(observation['seconds'] >= seconds - 1 for observation in observations),
                'one of the concurrent observations was too short')
        interrupt(clients[0])
        verify_segment(clients[0], viewport, 440)
        require(clients[0].request('/revoke', {})[0] == 200 and clients[0].request('/frame')[0] == 401,
                'revoked session was still routable')
        verify_segment(clients[1], viewport, 880)
    require(not engine.budgets.snapshot() and not backend.sessions, 'session reservations or workloads leaked')
    require(all(child.poll() is not None for child in audio.children), 'private audio process leaked')
    return {'resolution': list(viewport), 'pacing': 'fixed-delay' if fixed_delay else 'deadline',
            'video_waits_for_audio': fixed_delay,
            'input_to_changed_decode_ms': timings, 'sessions': observations,
            'clean_shutdown': True, 'interruption_recovered': True, 'peer_survived_revocation': True}


def run(output, revision, seconds):
    if platform.system() != 'Linux' or os.geteuid() == 0 or not 30 <= seconds <= 180:
        raise ValueError('requires non-root disposable Linux and 30..180 soak seconds')
    output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': revision, 'result': 'failed', 'physical_validation': False, 'cases': {}}
    try:
        packages = ('ffmpeg', 'pulseaudio', 'xvfb', 'libx11-6', 'libxtst6')
        record['packages'] = subprocess.check_output(
            ['dpkg-query', '-W', '-f=${Package}=${Version}\n', *packages], text=True, timeout=5).splitlines()
        record['kernel'] = platform.release()
        with tempfile.TemporaryDirectory(prefix='adp-soak-') as directory:
            root = Path(directory)
            probe = root / 'probe'
            source = Path(__file__).resolve().parents[1] / 'platforms/linux/poc/probe.c'
            subprocess.run(['cc', '-O2', str(source), '-o', str(probe), '-lX11', '-lXtst'],
                           check=True, timeout=30)
            for name, viewport, duration, legacy in (
                ('baseline', LAB_VIEWPORTS[0], 10, True),
                ('paced', LAB_VIEWPORTS[0], 10, False),
                ('higher_resolution_soak', LAB_VIEWPORTS[1], seconds, False),
            ):
                trial = root / name
                trial.mkdir(mode=0o700)
                record['active_case'] = name
                record['cases'][name] = exercise(trial, probe, viewport, duration, fixed_delay=legacy)
        record.pop('active_case')
        record['result'] = 'passed-software-loopback'
    finally:
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--seconds', type=int, default=120)
    arguments = parser.parse_args()
    run(arguments.output, arguments.source_revision, arguments.seconds)
