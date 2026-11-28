# SPDX-License-Identifier: Apache-2.0
"""Owned service-side workload; file mailbox is local test control, not an API."""
import base64
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time
import traceback

from core.session_budget import Budget, SessionBudgets
from platforms.linux.poc.session import Session, wait_for


def atomic_write(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value))
    temp.replace(path)


def snapshot(session):
    frame = session.directory / 'current.ppm'
    session.command('capture', str(frame))
    return {'events': len(session.events()), 'frame': hashlib.sha256(frame.read_bytes()).hexdigest()}


def main():
    identity, runtime, probe = sys.argv[1:]
    runtime = Path(runtime)
    session = Session(identity, SessionBudgets(Budget(1, 640, 0)), runtime / 'session', probe)
    try:
        session.start()
        atomic_write(runtime / 'ready.json', {'ready': True, 'uid': os.getuid(),
                     'app_pid': session.app.pid, 'server_pid': session.server.pid})
        last_id = None
        while not session.reap():
            request = runtime / 'request.json'
            if not request.exists():
                time.sleep(0.02)
                continue
            data = json.loads(request.read_text())
            if data['id'] == last_id:
                time.sleep(0.02)
                continue
            last_id = data['id']
            result = {'id': last_id}
            try:
                if data['op'] == 'snapshot':
                    result.update(snapshot(session))
                elif data['op'] == 'frame':
                    snapshot(session)
                    result['ppm_base64'] = base64.b64encode((session.directory / 'current.ppm').read_bytes()).decode('ascii')
                elif data['op'] == 'key':
                    before = snapshot(session)
                    session.command('key')
                    wait_for(lambda: len(session.events()) == before['events'] + 1)
                    wait_for(lambda: snapshot(session)['frame'] != before['frame'])
                    result.update(snapshot(session))
                elif data['op'] == 'peer_permissions':
                    try:
                        Path(data['authority']).read_bytes()
                        result['file_denied'] = False
                    except PermissionError:
                        result['file_denied'] = True
                    try:
                        os.kill(int(data['pid']), 0)
                        result['signal_denied'] = False
                    except PermissionError:
                        result['signal_denied'] = True
                elif data['op'] == 'burn':
                    # Bounded disposable-host pressure, includes a child which escapes its process group.
                    pid = os.fork()
                    if pid == 0:
                        os.setsid()
                        deadline = time.monotonic() + 8
                        while time.monotonic() < deadline:
                            pass
                        os._exit(0)
                    result['child_pid'] = pid
                elif data['op'] == 'memory_pressure':
                    # Each child remains below the old per-process AS cap; aggregate exceeds MemoryMax.
                    for _ in range(5):
                        if os.fork() == 0:
                            data_block = bytearray(72 * 1024**2)
                            # calloc/mmap can remain backed by shared zero pages until written.
                            for offset in range(0, len(data_block), 4096):
                                data_block[offset] = 1
                            time.sleep(8)
                            os._exit(bool(data_block) - 1)
                    result['pressure_started'] = True
                elif data['op'] == 'crash_app':
                    os.kill(session.app.pid, signal.SIGKILL)
                    result['crashed'] = True
                else:
                    raise ValueError('unknown owned-test operation')
            except Exception as exc:
                result['error'] = type(exc).__name__
            atomic_write(runtime / 'response.json', result)
    except Exception as exc:
        atomic_write(runtime / 'ready.json', {
            'ready': False, 'error': type(exc).__name__, 'errno': getattr(exc, 'errno', None),
            'trace': [{'file': Path(frame.filename).name, 'line': frame.lineno, 'function': frame.name}
                      for frame in traceback.extract_tb(exc.__traceback__)]})
        raise
    finally:
        session.stop()


if __name__ == '__main__':
    main()
