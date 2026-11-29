# SPDX-License-Identifier: Apache-2.0
"""Private Sunshine/Moonlight replay and Wolf host prerequisite observations."""
import argparse
import base64
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import secrets
import socket
import ssl
import subprocess
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

from core.session_budget import Budget, SessionBudgets
from platforms.linux.host.gpu import render_devices
from platforms.linux.poc.session import Session, wait_for
from streaming.experiment import make_certificate
from streaming.media import PrivateAudio


def cleanup(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def begin(stack, args, env, log):
    sink = stack.enter_context(log.open('wb'))
    process = subprocess.Popen(args, env=env, stdout=sink, stderr=sink, stdin=subprocess.DEVNULL)
    stack.callback(cleanup, process)
    return process


def runtime_diagnostic(output):
    missing = re.search(r'error while loading shared libraries: ([\w.+-]+)', output)
    if missing:
        return {'missing_library': missing.group(1)}
    version = re.search(r'version .(GLIBC(?:XX)?_[0-9.]+). not found', output)
    if version:
        return {'missing_abi': version.group(1)}
    if 'Could not load the Qt platform plugin' in output:
        return {'category': 'qt-platform-plugin'}
    return {'category': 'unclassified'}


def record_versions(options, root, record, display_environment):
    for name, binary in (('sunshine', options.sunshine), ('moonlight', options.moonlight)):
        home = root / f'{name}-version-home'
        home.mkdir()
        env = {**display_environment, 'HOME': str(home), 'XDG_CONFIG_HOME': str(home / '.config'),
               'QT_QPA_PLATFORM': 'xcb', 'QT_QUICK_BACKEND': 'software', 'APPDIR': str(binary.parent)}
        process = subprocess.run([str(binary), '--version'], env=env, capture_output=True,
                                 text=True, timeout=10)
        result = {'version_command_ok': process.returncode == 0, 'exit_code': process.returncode}
        if process.returncode:
            result.update(runtime_diagnostic(process.stdout + process.stderr))
        record[name] = result
    record['pins'] = {'sunshine': 'v2026.914.233613', 'moonlight': 'v6.2.0', 'wolf': 'v2026.11'}


def replay(options, root, record):
    with ExitStack() as stack:
        probe = root / 'probe'
        subprocess.run(['cc', '-O2', 'platforms/linux/poc/probe.c', '-o', str(probe), '-lX11', '-lXtst'],
                       check=True, timeout=20)
        budgets = SessionBudgets(Budget(2, 1280, 0))
        host = Session('alpha', budgets, root / 'host', probe, screen_size=(640, 480))
        client = Session('beta', budgets, root / 'client', probe, screen_size=(640, 480))
        for session in (host, client):
            stack.callback(session.stop)
            session.start()
        record_versions(options, root, record, client.env)
        audio = PrivateAudio(root / 'audio')
        stack.callback(audio.close)
        audio.start()
        certificate, key = make_certificate(root)
        username, password = 'adp-lab', secrets.token_urlsafe(24)
        pin = f'{secrets.randbelow(10000):04d}'
        home = root / 'sunshine-home'
        home.mkdir()
        env = {**audio.env, **host.env, 'HOME': str(home), 'XDG_CONFIG_HOME': str(home / '.config'),
               'APPDIR': str(options.sunshine.parent)}
        config = root / 'sunshine.conf'
        config.write_text(
            f'bind_address = 127.0.0.1\naddress_family = ipv4\norigin_web_ui_allowed = pc\n'
            f'upnp = disabled\ncapture = x11\nencoder = software\naudio_sink = alpha\n'
            f'file_apps = {root / "apps.json"}\ncert = {certificate}\npkey = {key}\n'
        )
        (root / 'apps.json').write_text(json.dumps({'apps': [{'name': 'Owned Desktop'}], 'env': {}}))
        record['stage'] = 'initialize-sunshine'
        setup = subprocess.run([str(options.sunshine), str(config), '--creds', username, password],
                               env=env, timeout=15, capture_output=True, text=True)
        if setup.returncode:
            record['sunshine'].update(runtime_diagnostic(setup.stdout + setup.stderr))
            raise RuntimeError('Sunshine credential initialization failed')
        server = begin(stack, [str(options.sunshine), str(config)], env, root / 'sunshine.log')
        trust = ssl.create_default_context(cafile=str(certificate))
        authorization = base64.b64encode(f'{username}:{password}'.encode()).decode()

        def api(path, payload=None):
            if server.poll() is not None:
                raise RuntimeError('Sunshine exited during the private replay')
            data = None if payload is None else json.dumps(payload).encode()
            request = Request('https://127.0.0.1:47990' + path, data=data, headers={
                'Authorization': 'Basic ' + authorization, 'Content-Type': 'application/json',
            })
            with urlopen(request, context=trust, timeout=8) as response:
                return json.loads(response.read(65536))

        def pending():
            try:
                return api('/api/pin')
            except URLError:
                return None

        record['stage'] = 'verified-sunshine-config-api'
        wait_for(pending, timeout=12)
        record['sunshine']['loopback_tls_api_verified'] = True
        client_home = root / 'moonlight-home'
        client_home.mkdir()
        client_env = {**client.env, 'HOME': str(client_home), 'XDG_CONFIG_HOME': str(client_home / '.config'),
                      'APPDIR': str(options.moonlight.parent),
                      'QT_QPA_PLATFORM': 'xcb', 'QT_QUICK_BACKEND': 'software',
                      'SDL_RENDER_DRIVER': 'software', 'SDL_AUDIODRIVER': 'dummy'}
        record['stage'] = 'pair-moonlight'
        pair = begin(stack, [str(options.moonlight), 'pair', '127.0.0.1', '--pin', pin],
                     client_env, root / 'pair.log')

        def pending_client():
            if pair.poll() not in (None, 0):
                raise RuntimeError('Moonlight pairing command exited')
            reply = pending()
            return reply['pairings'][0] if reply and len(reply['pairings']) == 1 else None

        candidate = wait_for(pending_client, timeout=15)
        if not api('/api/pin', {'pairing_id': candidate['id'], 'pin': pin, 'name': 'Owned Moonlight'})['status']:
            raise RuntimeError('Sunshine did not confirm Moonlight pairing')
        record['sunshine']['moonlight_pairing_acknowledged'] = True
        record['stage'] = 'close-moonlight-pairing-dialog'
        deadline = time.monotonic() + 10
        while pair.poll() is None:
            windows = subprocess.run(['xdotool', 'search', '--onlyvisible', '--pid', str(pair.pid)],
                                     env=client_env, capture_output=True, text=True, timeout=3)
            if windows.returncode == 0:
                window = windows.stdout.splitlines()[-1]
                subprocess.run(['xdotool', 'windowfocus', window, 'key', 'Escape'],
                               env=client_env, capture_output=True, timeout=3, check=True)
            if time.monotonic() >= deadline:
                raise TimeoutError('Moonlight pairing dialog did not close')
            time.sleep(0.25)
        if pair.returncode:
            raise RuntimeError('Moonlight did not confirm pairing')
        record['moonlight']['paired'] = True
        record['stage'] = 'observe-software-h264-playback'
        stream = begin(stack, [str(options.moonlight), 'stream', '127.0.0.1', 'Owned Desktop',
                              '--resolution', '640x480', '--fps', '24', '--video-codec', 'H.264',
                              '--video-decoder', 'software', '--display-mode', 'fullscreen'],
                       client_env, root / 'moonlight.log')
        screenshot = root / 'client.ppm'

        def decoded_color():
            if stream.poll() is not None:
                raise RuntimeError('Moonlight streaming command exited')
            client.command('capture', str(screenshot))
            data = screenshot.read_bytes()
            offset = 15 + 3 * (100 * 320 + 150)
            return all(abs(actual - expected) < 24 for actual, expected in
                       zip(data[offset:offset + 3], (204, 34, 68), strict=True))

        wait_for(decoded_color, timeout=15)
        record['moonlight']['software_h264_owned_pixel_verified'] = True
        record['result'] = 'passed-private-sunshine-moonlight'


def run(options):
    if os.geteuid() == 0 or {name for _, name in socket.if_nameindex()} != {'lo'}:
        raise RuntimeError('requires an isolated loopback-only namespace and non-root user')
    output = options.output
    output.mkdir(parents=True, exist_ok=False)
    record = {'source_revision': options.source_revision, 'result': 'incomplete',
              'wolf': {'render_devices': render_devices(), 'uinput_present': Path('/dev/uinput').exists(),
                       'uhid_present': Path('/dev/uhid').exists(), 'runtime_started': False}}
    try:
        with tempfile.TemporaryDirectory(prefix='adp-upstream-') as directory:
            replay(options, Path(directory), record)
    except (OSError, RuntimeError, TimeoutError, ValueError, subprocess.SubprocessError) as exc:
        record.update(result='unverified-upstream-replay', error_type=type(exc).__name__)
        if isinstance(exc, RuntimeError):
            record['reason'] = str(exc)
        print(json.dumps({'result': record['result'], 'stage': record.get('stage'), 'error_type': type(exc).__name__}))
    finally:
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sunshine', required=True, type=Path)
    parser.add_argument('--moonlight', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-revision', required=True)
    run(parser.parse_args())
