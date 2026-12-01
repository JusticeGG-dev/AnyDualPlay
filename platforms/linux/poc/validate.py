# SPDX-License-Identifier: Apache-2.0
"""Bounded local route/pixel observer. No listener, transport, audio or decoder."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import time
import zlib

from core.session_budget import Budget, SessionBudgets
from platforms.linux.poc.session import Session, wait_for


def ppm_to_png(data):
    dimensions = {(320, 200): b'P6\n320 200\n255\n', (640, 400): b'P6\n640 400\n255\n'}
    viewport = next((size for size, header in dimensions.items() if data.startswith(header)), None)
    if viewport is None:
        raise ValueError('unexpected owned-frame header')
    width, height = viewport
    stride = width * 3
    header = dimensions[viewport]
    if len(data) != len(header) + stride * height:
        raise ValueError('unexpected owned-frame size')
    rgb = data[len(header):]
    raw = b''.join(b'\0' + rgb[row * stride:(row + 1) * stride] for row in range(height))
    def chunk(kind, payload):
        return struct.pack('!I', len(payload)) + kind + payload + struct.pack('!I', zlib.crc32(kind + payload))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B', width, height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def percentile(values, p):
    return sorted(values)[max(0, math.ceil(len(values) * p) - 1)]


def capture(session):
    path = session.directory / 'sample.ppm'
    session.command('capture', str(path))
    data = path.read_bytes()
    return data, hashlib.sha256(data).hexdigest()


def validate_routes(output, backend='xvfb', manual=False, source_revision=None):
    if platform.system() != 'Linux':
        raise RuntimeError('requires Linux; no simulated pass is provided')
    if manual and backend != 'xephyr':
        raise ValueError('manual input requires visible nested displays')
    for tool in ('cc', 'xauth', 'Xvfb' if backend == 'xvfb' else 'Xephyr'):
        if not shutil.which(tool):
            raise RuntimeError('missing experiment tool: ' + tool)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)  # Never overwrite another result.
    record = {'schema': 1, 'result': 'incomplete', 'backend': backend,
              'source_revision': source_revision, 'input': 'human-focus-routed-keyboard' if manual else 'synthetic-XTEST',
              'parent_display_observation': 'not-confirmed' if backend == 'xephyr' else 'headless',
              'physical_device_ownership_validated': False, 'remote_media_validated': False,
              'os': platform.system(), 'kernel': platform.release(), 'machine': platform.machine(),
              'trials': [], 'response_deadline_seconds': 2, 'manual_input_timeout_seconds': 30,
              'glass_to_glass_ms': None, 'audio_sync_ms': None, 'encoder_capacity': None}
    sessions = []
    budgets = SessionBudgets(Budget(2, 1280, 0))
    try:
        with tempfile.TemporaryDirectory(prefix='adp-routes-') as temp:
            root = Path(temp)
            probe = root / 'probe'
            source = Path(__file__).with_name('probe.c')
            subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2', str(source),
                            '-o', str(probe), '-lX11', '-lXtst'], check=True, timeout=30)
            for identity in ('alpha', 'beta'):
                session = Session(identity, budgets, root / identity, probe, backend=backend)
                sessions.append(session)
                session.start()
                frame, _ = capture(session)
                (output / (identity + '-initial.png')).write_bytes(ppm_to_png(frame))
            a, b = sessions
            for sequence in range(1, 11):
                for target, other in ((a, b), (b, a)):
                    _, before = capture(target)
                    _, peer_before = capture(other)
                    peer_events = len(other.events())
                    started = time.monotonic_ns()
                    if manual:
                        print(f'Focus the {target.identity} colored window and press SPACE once ({sequence}/10).', flush=True)
                    else:
                        target.command('key')
                    wait_for(lambda: len(target.events()) >= sequence or len(other.events()) != peer_events,
                             timeout=30 if manual else 2)
                    response_start = time.monotonic_ns()
                    if len(other.events()) != peer_events or len(target.events()) != sequence:
                        raise AssertionError('input reached the wrong session or repeated unexpectedly')
                    wait_for(lambda: capture(target)[1] != before, timeout=2)
                    _, after = capture(target)
                    _, peer_after = capture(other)
                    elapsed_ms = (time.monotonic_ns() - started) / 1e6
                    if before == after or peer_before != peer_after or len(other.events()) != peer_events:
                        raise AssertionError('framebuffer route separation failed')
                    record['trials'].append({'target': target.identity, 'sequence': sequence,
                        'before_sha256': before, 'after_sha256': after, 'peer_sha256': peer_after,
                        'peer_unchanged': True, 'peer_event_count': peer_events,
                        'injection_to_observed_pixel_ms': None if manual else elapsed_ms,
                        'event_observation_to_pixel_ms': (time.monotonic_ns() - response_start) / 1e6})
            for session in sessions:
                frame, _ = capture(session)
                (output / (session.identity + '-final.png')).write_bytes(ppm_to_png(frame))
            # Revoke one session and prove its peer still responds.
            a.stop()
            if any(child.poll() is None for child in a.children):
                raise AssertionError('revoked processes still running')
            b.command('key')
            wait_for(lambda: len(b.events()) == 11, timeout=2)
            record['peer_after_revoke'] = True
            record['result'] = 'passed-local-routes-only'
            if not manual:
                samples = [item['injection_to_observed_pixel_ms'] for item in record['trials']]
                record['local_probe_timing_ms'] = {'median': percentile(samples, .5),
                    'p95': percentile(samples, .95), 'p99': percentile(samples, .99),
                    'scope': 'controller command plus helper startup/polling/capture; not remote or physical latency'}
    except BaseException as exc:
        record['result'] = 'failed'
        record['error_type'] = type(exc).__name__  # No private paths/credentials in retained errors.
        raise
    finally:
        started = time.monotonic_ns()
        errors = []
        for session in reversed(sessions):
            try:
                session.stop()
            except Exception as exc:
                errors.append(type(exc).__name__)
        record['cleanup_ms'] = (time.monotonic_ns() - started) / 1e6
        record['all_children_reaped'] = all(child.poll() is not None for session in sessions for child in session.children)
        record['reservations_after'] = {key: vars(value) for key, value in budgets.snapshot().items()}
        if errors or record['reservations_after'] or not record['all_children_reaped']:
            record['result'] = 'failed-cleanup'
            record['cleanup_errors'] = errors
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')
        if record['result'] == 'failed-cleanup':
            raise RuntimeError('owned route cleanup failed; inspect sanitized result')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--backend', choices=('xvfb', 'xephyr'), default='xvfb')
    parser.add_argument('--manual', action='store_true', help='20 human focus/key trials on an authorized X desktop')
    parser.add_argument('--source-revision')
    args = parser.parse_args()
    result = validate_routes(args.output, args.backend, args.manual, args.source_revision)
    print(json.dumps({'result': result['result'], 'trials': len(result['trials'])}))


if __name__ == '__main__':
    main()
