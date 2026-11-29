# SPDX-License-Identifier: Apache-2.0
"""Observe one owned CPU-only PS4 guest on a disposable shadPS4 desktop host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile

from platforms.emulation.ps4_probe import build_probe
from platforms.linux.poc.session import wait_for

MARKER = b'Exit function called'
UPSTREAM = 'shadPS4 v.0.21.0'


def run(emulator, output, revision):
    if os.geteuid() == 0 or not os.environ.get('DISPLAY'):
        raise RuntimeError('requires a non-root disposable desktop lab')
    output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': revision, 'emulator': UPSTREAM, 'result': 'failed',
              'console_executed': False, 'guest_exit_callback_seen': False,
              'guest_gpu_output_verified': False}
    try:
        with tempfile.TemporaryDirectory(prefix='adp-ps4-') as directory:
            root = Path(directory)
            data = root / 'data'
            profile = data / 'shadPS4'
            for name in ('savedata', 'trophy', 'inputs'):
                (profile / 'home' / '1000' / name).mkdir(parents=True)
            (profile / 'config.json').write_text(json.dumps({'GPU': {'null_gpu': True}}))
            guest = root / 'owned-cpu-probe.elf'
            blob = build_probe()
            guest.write_bytes(blob)
            record['owned_guest_sha256'] = hashlib.sha256(blob).hexdigest()
            env = {key: os.environ[key] for key in ('DISPLAY', 'XAUTHORITY', 'VK_DRIVER_FILES') if key in os.environ}
            env.update(PATH=os.defpath, LANG='C', HOME=str(root), XDG_DATA_HOME=str(data),
                       SDL_AUDIO_DRIVER='dummy', SDL_VIDEO_DRIVER='x11', LP_NUM_THREADS='2')
            log_path = root / 'shadps4.log'
            with log_path.open('wb') as sink:
                process = subprocess.Popen(
                    [str(emulator.resolve()), '--ignore-game-patch', str(guest)],
                    env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                try:
                    def observed():
                        with log_path.open('rb') as log:
                            log.seek(max(0, log_path.stat().st_size - 64 * 1024))
                            tail = log.read(64 * 1024)
                        if MARKER in tail:
                            return True
                        if process.poll() is not None:
                            diagnostic = tail.decode(errors='replace').replace(directory, '<private-lab>')
                            diagnostic = re.sub(r'\x1b\[[0-9;]*m', '', diagnostic)
                            print(diagnostic[-3500:])
                            raise RuntimeError(f'emulator exited before owned callback (status {process.returncode})')
                        return False

                    wait_for(observed, timeout=25)
                    record.update(result='passed-owned-ps4-guest-cpu', guest_exit_callback_seen=True)
                finally:
                    if process.poll() is None:
                        os.killpg(process.pid, signal.SIGTERM)
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            os.killpg(process.pid, signal.SIGKILL)
                            process.wait(timeout=3)
                    record['emulator_reaped'] = process.poll() is not None
    finally:
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emulator', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    args = parser.parse_args()
    run(args.emulator, args.output, args.source_revision)
