# SPDX-License-Identifier: Apache-2.0
"""Replay two independent emulators through the live coordinator and TLS hosts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile

from core.engine import UnsupportedCapability
from core.hybrid import HostSlot, HybridCoordinator, Workload
from core.session_budget import AdmissionError
from platforms.linux.poc.session import wait_for


def message(host, timeout):
    if not select.select([host.stdout], [], [], timeout)[0]:
        raise TimeoutError('host did not reply')
    line = host.stdout.readline()
    if not line:
        raise RuntimeError(f'host exited during startup (status {host.wait(timeout=3)})')
    return json.loads(line)


@contextmanager
def lab_host(workload, variant):
    with subprocess.Popen(
        [sys.executable, '-m', 'streaming.local_host', '--sessions', '1', '--duration', '100',
         '--workload', workload.value, '--variant', str(variant)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    ) as host:
        try:
            yield host, message(host, 30)
        finally:
            if host.poll() is not None:
                raise RuntimeError(f'host exited before requested cleanup (status {host.returncode})')
            try:
                host.stdin.write('quit\n')
                host.stdin.flush()
                if host.wait(timeout=15):
                    raise RuntimeError('host exited unsuccessfully during cleanup')
            finally:
                if host.poll() is None:
                    host.kill()
                    host.wait(timeout=5)


def approval(host):
    host.stdin.write('approve alpha\n')
    host.stdin.flush()
    return message(host, 4)['code']


def frame_observation(client):
    pixels = client.frame()[0]
    offset = (100 * 320 + 160) * 3
    return hashlib.sha256(pixels).hexdigest(), list(pixels[offset:offset + 3])


def digest(client):
    return frame_observation(client)[0]


def check_native_client(record, binary, pairing):
    with tempfile.TemporaryDirectory(prefix='adp-emulator-sdk-') as directory:
        audit = Path(directory) / 'client'
        config = {**pairing.client_settings(), 'evidence': str(audit)}
        subprocess.run(['xvfb-run', '-a', str(binary.resolve()), '--config-stdin'], input=json.dumps(config),
                       text=True, check=True, stdout=subprocess.DEVNULL,
                       env={**os.environ, 'QT_QPA_PLATFORM': 'xcb', 'SDL_AUDIODRIVER': 'dummy'},
                       timeout=22)
        metrics = json.loads(audit.with_suffix('.json').read_text())
        assert metrics['video_frames'] == 30 and metrics['audio_chunks'] == 10
        assert metrics['reconnected_input_acknowledgments'] >= 2
        assert metrics['host_revocation_acknowledged']
        record['native_sdk'] = {key: metrics[key] for key in
                                ('video_frames', 'audio_chunks', 'queued_audio_bytes',
                                 'dropped_audio_bytes', 'reconnected_input_acknowledgments',
                                 'host_revocation_acknowledged')}


def exercise(record, native_binary):
    targets = (Workload.GAME_BOY_MGBA, Workload.GAME_BOY_GAMBATTE)
    coordinator = HybridCoordinator()
    with ExitStack() as resources:
        hosts = [resources.enter_context(lab_host(target, index)) for index, target in enumerate(targets)]
        for index, ((process, info), target) in enumerate(zip(hosts, targets, strict=True)):
            slot = HostSlot(f'host-{index+1}', info['url'], Path(info['certificate']), target, f'owner-{index+1}')
            coordinator.approve_slot(slot, approval(process))

        for workload in set(Workload) - {Workload.LINUX_PROBE, *targets}:
            try:
                coordinator.place('owner-1', workload)
            except UnsupportedCapability:
                continue
            raise AssertionError('unimplemented workload was admitted')
        record['unsupported_requests_denied'] = True

        try:
            coordinator.place('owner-1', targets[1])
        except AdmissionError:
            record['peer_slot_denied'] = True
        else:
            raise AssertionError('slot was assigned to the wrong owner')
        sessions = [coordinator.place(f'owner-{index+1}', target, required={'software-video', 'software-pcm', 'virtual-button'})
                    for index, target in enumerate(targets)]
        clients = [session.client for session in sessions]
        record['host_processes_distinct'] = hosts[0][0].pid != hosts[1][0].pid
        assert record['host_processes_distinct'] and clients[0].port != clients[1].port
        with ThreadPoolExecutor(max_workers=2) as pool:
            media = list(pool.map(lambda client: client.stream(max_parts=40), clients))
        initial = [frame_observation(client) for client in clients]
        frames = [digest for digest, _ in initial]
        record['sessions'] = [
            {'workload': target.value, 'host': session.host, 'center_rgb': center,
             'tls_version': session.client.tls_version, **observations}
            for target, session, observations, (_, center) in zip(targets, sessions, media, initial, strict=True)
        ]
        assert frames[0] != frames[1], record['sessions']
        for index, (client, result) in enumerate(zip(clients, record['sessions'], strict=True)):
            assert client.tls_version == 'TLSv1.3'
            assert result['video_frames'] == 30 and result['audio_chunks'] == 10
            expected_hz = (440, 1024)[index]
            assert abs(result['audio_frequency_median_hz'] - expected_hz) < 40, result
            assert client.key() == 1
            changed = wait_for(lambda: (value := digest(client)) != frames[index] and value)
            assert digest(clients[1-index]) == frames[1-index], 'input crossed host boundaries'
            frames[index] = changed
            result.update(target_input_changed_pixels=True, peer_unchanged=True)
        sessions[0].revoke()
        assert clients[0].request('/frame')[0] == 401 and digest(clients[1]) == frames[1]
        sessions[1].revoke()
        assert clients[1].request('/frame')[0] == 401
        record['targeted_revocation_verified'] = True
        if native_binary is not None:
            process, info = hosts[0]
            slot = HostSlot('host-1', info['url'], Path(info['certificate']), targets[0], 'owner-1')
            coordinator.approve_slot(slot, approval(process))
            pairing = coordinator.claim('owner-1', targets[0], required={'software-video', 'software-pcm'})
            check_native_client(record, native_binary, pairing)
    record['clean_host_exit'] = True


def run(output, revision, native_binary=None):
    if not __debug__:
        raise RuntimeError('the trial requires enabled assertions')
    output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': revision, 'runner_instances': 1, 'physical_consoles': 0, 'result': 'failed'}
    try:
        packages = ('retroarch', 'libretro-mgba', 'libretro-gambatte', 'xvfb', 'pulseaudio', 'ffmpeg')
        record['packages'] = subprocess.check_output(
            ['dpkg-query', '-W', '-f=${Package}=${Version}\n', *packages], text=True, timeout=5).splitlines()
        exercise(record, native_binary)
        record['result'] = 'passed-emulator-hosts-loopback'
    except Exception as exc:
        record['error_type'] = type(exc).__name__
        raise
    finally:
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--native-binary', type=Path)
    args = parser.parse_args()
    run(args.output, args.source_revision, args.native_binary)
