# SPDX-License-Identifier: Apache-2.0
"""Replay two independent emulators through the live coordinator and TLS hosts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import hashlib
import json
from pathlib import Path
import select
import subprocess
import sys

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
            if host.poll() is None:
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


def digest(client):
    return hashlib.sha256(client.frame()[0]).hexdigest()


def exercise(record):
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
        frames = [digest(client) for client in clients]
        assert frames[0] != frames[1], 'expected distinct emulated framebuffers'
        with ThreadPoolExecutor(max_workers=2) as pool:
            media = list(pool.map(lambda client: client.stream(max_parts=40), clients))
        record['sessions'] = []
        for index, (client, target, observations) in enumerate(zip(clients, targets, media, strict=True)):
            assert client.tls_version == 'TLSv1.3'
            assert observations['video_frames'] == 30 and observations['audio_chunks'] == 10
            expected_hz = (440, 1024)[index]
            assert abs(observations['audio_frequency_median_hz'] - expected_hz) < 40, observations
            assert client.key() == 1
            changed = wait_for(lambda: (value := digest(client)) != frames[index] and value)
            assert digest(clients[1-index]) == frames[1-index], 'input crossed host boundaries'
            frames[index] = changed
            record['sessions'].append({'workload': target.value, 'host': sessions[index].host,
                                       'target_input_changed_pixels': True, 'peer_unchanged': True,
                                       'tls_version': client.tls_version, **observations})
        sessions[0].revoke()
        assert clients[0].request('/frame')[0] == 401 and digest(clients[1]) == frames[1]
        sessions[1].revoke()
        assert clients[1].request('/frame')[0] == 401
        record['targeted_revocation_verified'] = True
    record['clean_host_exit'] = True


def run(output, revision):
    output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': revision, 'physical_hosts': 1, 'physical_consoles': 0, 'result': 'failed'}
    try:
        packages = ('retroarch', 'libretro-mgba', 'libretro-gambatte', 'xvfb', 'pulseaudio', 'ffmpeg')
        record['packages'] = subprocess.check_output(
            ['dpkg-query', '-W', '-f=${Package}=${Version}\n', *packages], text=True, timeout=5).splitlines()
        exercise(record)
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
    args = parser.parse_args()
    run(args.output, args.source_revision)
