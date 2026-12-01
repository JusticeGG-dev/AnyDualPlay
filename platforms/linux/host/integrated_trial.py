# SPDX-License-Identifier: Apache-2.0
"""Verify the integrated systemd route on a disposable Linux CI runner."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from platforms.linux.host.controller import CGROOT, MIB, read_worker_record
from platforms.linux.host.integrated import PROFILE, open_host, read_public_certificate
from platforms.linux.host.multiplay_trial import retry_pressure
from platforms.linux.poc.session import wait_for
from streaming.client import Client
from streaming.linux_soak import collect, frame_digest, interrupt, require, verify_segment
from streaming.media import tone_frequency


def observe_kernel(host, slot, extra=(), *, expected_profile=PROFILE):
    group = host.controller.cgroup(slot)
    runtime = host.controller.runtime(slot)
    ready = read_worker_record(runtime / 'ready.json')
    expected_cgroup = '/' + str(group.relative_to(CGROOT))
    members = set(map(int, (group / 'cgroup.procs').read_text().split()))
    pids = {
        'worker': ready['worker_pid'], 'display': ready['xvfb_pid'],
        'application': ready['app_pid'], 'audio_server': ready['pulse_pid'],
        'audio_generator': ready['media_pids'][0], 'audio_capture': ready['media_pids'][1],
        **dict(extra),
    }
    for role, pid in pids.items():
        require(pid in members, f'{role} is outside the worker cgroup')
        proc = Path('/proc') / str(pid)
        require(f'0::{expected_cgroup}' in (proc / 'cgroup').read_text().splitlines(),
                f'{role} cgroup membership does not match')
        uid = next(line.split()[1] for line in (proc / 'status').read_text().splitlines() if line.startswith('Uid:'))
        require(int(uid) == ready['uid'] and int(uid) != 0, f'{role} uses the wrong service user')
    quota, period = map(int, (group / 'cpu.max').read_text().split())
    memory = int((group / 'memory.max').read_text())
    require(quota * 100 == period * expected_profile.cpu_units and memory == expected_profile.memory_mib * MIB,
            'kernel budgets differ from configured session values')
    return {'dynamic_uid': ready['uid'], 'roles_in_cgroup': sorted(pids),
            'cpu_quota_us': quota, 'cpu_period_us': period, 'memory_max_bytes': memory,
            'memory_peak_bytes': int((group / 'memory.peak').read_text()),
            'cpu_stat': dict((name, int(value)) for line in (group / 'cpu.stat').read_text().splitlines()
                             for name, value in [line.split()])}


def connect(host, access):
    endpoint = host.endpoint(access)
    with tempfile.NamedTemporaryFile(mode='w') as public_copy:
        public_copy.write(read_public_certificate(endpoint['certificate']))
        public_copy.flush()
        client = Client(endpoint['url'], public_copy.name)
    client.pair(host.command(access, 'approve')['code'])
    require(client.tls_version == 'TLSv1.3', 'integrated route did not negotiate TLS 1.3')
    return client


def saves_and_recovery(host, accesses, record):
    first, peer = accesses[:2]
    digests, states = [], []
    for index, access in enumerate((first, peer)):
        digest, state = host.create_game_save(access, '0', f'adp_owner{index+1}')
        digests.append(digest)
        states.append(state)
    require(digests[0] != digests[1] and states[0] != states[1], 'native owner saves overlap')
    require(hashlib.sha256(host.saves.read(peer, '0')).hexdigest() == digests[1], 'peer save was replaced')
    try:
        host.saves.read(replace(peer, owner=first.owner), '0')
    except PermissionError:
        pass
    else:
        raise RuntimeError('forged save owner was accepted')

    interrupted = host.endpoint(first)
    previous_group = host.controller.cgroup(host.route(first))
    host.command(first, 'crash_app')
    wait_for(lambda: not host.backend.alive(first.session_id), timeout=15)
    host.engine.reap()
    require(not previous_group.exists(), 'crashed graphics cgroup still exists')
    require(not interrupted['certificate'].exists(), 'crashed worker kept its runtime')
    fresh = retry_pressure(lambda: host.start(first.owner), record, timeout=90)
    require(fresh.session_id != first.session_id, 'replacement reused session identity')
    require(host.restore_game(fresh, '0') == states[0], 'Freeciv did not recover the first owner and turn')
    replacement = connect(host, fresh)
    verify_segment(replacement, (320, 200), 440)
    require(host.restore_game(peer, '0') == states[1], 'Freeciv did not recover peer-owned state')
    try:
        host.saves.read(first, '0')
    except PermissionError:
        pass
    else:
        raise RuntimeError('a dead session retained save access')
    record['game'] = {'name': 'Freeciv', 'native_save_sha256': digests, 'restored_game_states': states,
                      'forged_owner_denied': True, 'dead_session_denied': True,
                      'recovered_from_graphics_failure': True, 'fresh_pairing': True}


def exercise(record, save_directory, count, duration):
    with open_host(save_directory, count) as host:
        accesses = [retry_pressure(lambda i=i: host.start(f'owner-{i+1}'), record, timeout=180) for i in range(count)]
        slots = [host.route(access) for access in accesses]
        kernel = [observe_kernel(host, slot) for slot in slots]
        require(len({item['dynamic_uid'] for item in kernel}) == count, 'service users are shared')
        record['kernel_before_load'] = kernel
        clients = [connect(host, access) for access in accesses]
        for index, access in enumerate(accesses):
            peer = host.controller.runtime(slots[(index + 1) % count])
            other = read_worker_record(peer / 'ready.json')
            permissions = host.command(access, 'peer_permissions', path=str(peer / 'cert.pem'),
                                       pid=other['app_pid'])
            require(permissions['peer_signal_denied'] and permissions['peer_runtime_denied'],
                    'a separate service user reached a peer process or runtime')
        record['peer_os_access_denied'] = True

        # Capture with one persistent FFmpeg process inside each active worker
        # while the live TLS route remains independently active.
        for index, access in enumerate(accesses):
            pid = host.command(access, 'capture_start')['capture_pid']
            kernel[index] = observe_kernel(host, slots[index], {'persistent_encoder': pid})
        record['kernel_with_encoder'] = kernel
        originals = [frame_digest(client) for client in clients]
        require(len(set(originals)) == count, 'graphical session frames were not distinct')
        for index, client in enumerate(clients):
            require(client.key() == 1, 'virtual input was not routed')
            wait_for(lambda: frame_digest(client) != originals[index], timeout=5)
            require(all(frame_digest(peer) == originals[peer_index] for peer_index, peer in enumerate(clients)
                        if peer_index > index), 'input changed another active route')
        started = threading.Barrier(count)
        finish = time.monotonic() + duration
        with ThreadPoolExecutor(max_workers=count) as workers:
            tasks = [workers.submit(collect, client, (320, 200), tone_frequency(slot), started, finish)
                     for client, slot in zip(clients, slots, strict=True)]
            record['concurrent_routes'] = [task.result() for task in tasks]
        require(all(item['seconds'] >= duration - 1 for item in record['concurrent_routes']),
                'one of the routes ended before the sustained interval')
        record['persistent_local_media'] = []
        for access in accesses:
            record['persistent_local_media'].append(host.command(access, 'capture_finish', timeout=50)['capture'])
        record['kernel_after_load'] = [observe_kernel(host, slot) for slot in slots]

        interrupt(clients[0])
        verify_segment(clients[0], (320, 200), 440)
        require(clients[0].request('/revoke', {})[0] == 200 and clients[0].request('/frame')[0] == 401,
                'revoked media remained accessible')
        verify_segment(clients[1], (320, 200), 880)
        record['targeted_revocation_peer_alive'] = True
        saves_and_recovery(host, accesses, record)
        groups = [host.controller.cgroup(slot) for slot in slots]
        runtimes = [host.controller.runtime(slot) for slot in slots]
    require(not any(path.exists() for path in groups + runtimes), 'session resources survived teardown')
    record['cleanup_confirmed'] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--sessions', type=int, choices=(2, 4), required=True)
    parser.add_argument('--seconds', type=int, default=60)
    args = parser.parse_args()
    if not 30 <= args.seconds <= 180:
        parser.error('sustained duration must be 30..180 seconds')
    args.output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': args.source_revision, 'result': 'failed', 'sessions': args.sessions,
              'physical_validation': False, 'network_scope': 'IPv4 loopback'}
    try:
        packages = ('systemd', 'ffmpeg', 'pulseaudio', 'freeciv-server', 'xvfb')
        record['packages'] = subprocess.check_output(
            ['dpkg-query', '-W', '-f=${Package}=${Version}\n', *packages], text=True, timeout=5).splitlines()
        with tempfile.TemporaryDirectory(prefix='adp-owned-saves-') as workspace:
            saves = Path(workspace) / 'saves'
            exercise(record, saves, args.sessions, args.seconds)
            if args.sessions == 2:
                with open_host(saves, args.sessions) as host:
                    access = host.start('owner-1')
                    require(host.restore_game(access, '0') == record['game']['restored_game_states'][0],
                            'reopened supervisor did not restore the saved game')
                record['game']['restored_after_supervisor_reopen'] = True
        record['result'] = 'passed-integrated-software-host'
    finally:
        (args.output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    main()
