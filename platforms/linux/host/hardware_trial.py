# SPDX-License-Identifier: Apache-2.0
"""Observe the integrated H.264/AAC service through two offscreen Qt clients."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import pwd
import re
import subprocess
import tempfile

from platforms.linux.host.integrated import open_host, read_public_certificate
from platforms.linux.host.integrated_trial import observe_kernel
from streaming.linux_soak import require


def native_client(job):
    command, endpoint, code, directory, ffmpeg, client_user, binary = job
    account = pwd.getpwnam(client_user)
    directory.mkdir(mode=0o700)
    os.chown(directory, account.pw_uid, account.pw_gid)
    certificate = directory / 'host.pem'
    certificate.write_text(read_public_certificate(endpoint['certificate']), encoding='ascii')
    certificate.chmod(0o644)
    evidence = directory / 'client'
    environment = ['QT_QPA_PLATFORM=offscreen', 'SDL_AUDIODRIVER=dummy',
                   'XDG_RUNTIME_DIR=' + str(directory), 'HOME=' + str(directory)]
    process = subprocess.run([*command, 'runuser', '-u', client_user, '--', 'env', '-i',
                              'PATH=/usr/bin:/bin', *environment, str(binary),
                              '--h264-ffmpeg', str(ffmpeg), '--config-stdin'],
                             input=json.dumps({'url': endpoint['url'], 'certificate': str(certificate),
                                               'code': code, 'evidence': str(evidence)}),
                             text=True, capture_output=True, timeout=50)
    if process.returncode:
        # The SDK only logs its fixed status messages. Keep the output bounded.
        status = process.stderr.strip().splitlines()[-1:] or ['no SDK status']
        raise RuntimeError(f'Qt client exited with {process.returncode}: {status[0][:240]}')
    return json.loads(evidence.with_suffix('.json').read_text())


def record_media(record, ffmpeg, client_user, binary, root, route=None):
    with open_host(root / 'saves', 2, ffmpeg=ffmpeg, network_namespace=None if route is None else route.host_path) as host:
        accesses = [host.start('owner-1'), host.start('owner-2')]
        jobs = []
        endpoints = [host.endpoint(access) for access in accesses]
        if route:
            route.allow([endpoint['url'] for endpoint in endpoints])
        record['kernel'] = []
        for index, access in enumerate(accesses):
            slot = host.route(access)
            properties = observe_kernel(host, slot, expected_profile=host.profile)
            record['kernel'].append(properties)
            endpoint = endpoints[index]
            prefix = []
            if route:
                endpoint = {**endpoint, 'url': route.forward(endpoint['url'])}
                prefix = route.client_prefix
                route.verify_certificate_separation(endpoint['url'], endpoints[1 - index]['certificate'])
                record['wrong_session_certificate_denied'] = True
            code = host.command(access, 'approve')['code']
            jobs.append((prefix, endpoint, code, root / f'client-{index + 1}', ffmpeg, client_user, binary))
        with ThreadPoolExecutor(max_workers=2) as pool:
            clients = list(pool.map(native_client, jobs))
        record['clients'] = clients
        require(record['kernel'][0]['dynamic_uid'] != record['kernel'][1]['dynamic_uid'], 'separate service owners were not observed')
        for index, (client, expected_tone) in enumerate(zip(clients, (440, 880)), 1):
            require((client['video_width'], client['video_height']) == (1280, 720), 'Qt output is not the expected 720p viewport')
            require(client['distinct_decoded_frames'] >= 90, 'owned movement not demonstrated')
            require(client['video_frames'] >= 170, 'too few decoded frames for the six-second target')
            require(client['decoder_frame_span_fps'] >= 28.5,
                    'decoded frame cadence did not reach the 30-FPS target tolerance')
            require(abs(client['decoded_tone_hz'] - expected_tone) < 70, 'decoded audio differs from the private session tone')
            require(client['host_revocation_acknowledged'] and client['reconnected_input_acknowledgments'] == 4,
                    f'client {index} did not reconnect and revoke')
        runtime_paths = [host.controller.runtime(host.route(access)) for access in accesses]
    require(not any(path.exists() for path in runtime_paths), 'integrated worker runtime was left behind')
    record['cleanup_confirmed'] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg', type=Path, required=True)
    parser.add_argument('--qt', type=Path, required=True)
    parser.add_argument('--client-user', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--private-ssh', action='store_true')
    args = parser.parse_args()
    require(os.geteuid() == 0 and pwd.getpwnam(args.client_user).pw_uid != 0, 'use only a disposable systemd runner with an unprivileged client account')
    require(re.fullmatch(r'[a-f0-9]{40}', args.source_revision), 'exact source revision required')
    binary = args.qt.resolve(strict=True)
    ffmpeg = args.ffmpeg.resolve(strict=True)
    args.output.mkdir(mode=0o755, exist_ok=False)
    record = {'source_revision': args.source_revision, 'physical_validation': False,
              'network_scope': 'two isolated software namespaces with authenticated SSH' if args.private_ssh else 'same host loopback',
              'ffmpeg_version': subprocess.check_output([ffmpeg, '-version'], text=True, timeout=5).splitlines()[0],
              'result': 'failed'}
    try:
        with tempfile.TemporaryDirectory(prefix='adp-qualification-', dir='/run') as temp:
            root = Path(temp)
            root.chmod(0o711)  # Only individually chowned client directories are accessible.
            if args.private_ssh:
                from platforms.linux.host.private_route import PrivateRoute
                with PrivateRoute(root, args.client_user) as route:
                    record_media(record, ffmpeg, args.client_user, binary, root, route)
                record['network_cleanup_confirmed'] = True
            else:
                record_media(record, ffmpeg, args.client_user, binary, root)
        record['result'] = 'observed'
    finally:
        (args.output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    main()
