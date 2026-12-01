# SPDX-License-Identifier: Apache-2.0
"""Run the Phase 2 owned-workload engine on an authorized disposable Linux host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import subprocess
import tempfile

from core.engine import SessionEngine, UnsupportedCapability
from core.session_budget import Budget
from core.saves import SaveStore
from platforms.linux.host.backend import LinuxHostBackend
from platforms.linux.host.controller import HostController


def run_demo(output, source_revision):
    if not __debug__:
        raise RuntimeError('the evidence command requires enabled assertions')
    if platform.system() != 'Linux' or os.geteuid() != 0 or not Path('/run/systemd/system').exists():
        raise RuntimeError('requires explicit root execution on disposable systemd Linux')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    stage = Path(tempfile.mkdtemp(prefix='adp-phase2-', dir='/opt'))
    stage.chmod(0o755)
    controller = engine = None
    record = {'source_revision': source_revision, 'result': 'incomplete',
              'backend': 'real-systemd-owned-X11', 'physical_validation': False,
              'remote_streaming': False, 'gpu_validation': False, 'trials': []}
    cleanup_errors = []
    try:
        source = Path(__file__).resolve().parents[3]
        for directory in ('core', 'platforms'):
            shutil.copytree(source / directory, stage / directory, ignore=shutil.ignore_patterns('__pycache__'))
        probe = stage / 'probe'
        subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2',
                        str(stage / 'platforms/linux/poc/probe.c'), '-o', str(probe), '-lX11', '-lXtst'], check=True, timeout=30)
        controller = HostController(secrets.token_hex(8), stage, probe)
        backend = LinuxHostBackend(controller)
        engine = SessionEngine(backend, Budget(40, 512, 0))
        a, b = engine.start('demo-owner-a'), engine.start('demo-owner-b')
        for name, access in (('alpha', a), ('beta', b)):
            (output / (name + '-initial.png')).write_bytes(engine.frame(access)['payload'])
            engine.routes.bind(access, 'virtual:' + name, 'input')
        for sequence in range(1, 11):
            for name, access, peer in (('alpha', a, b), ('beta', b, a)):
                before = engine.frame(access)['payload']
                peer_before = engine.frame(peer)['payload']
                assert engine.routes.key(access, 'virtual:' + name) == sequence
                after = engine.frame(access)['payload']
                assert after != before and engine.frame(peer)['payload'] == peer_before
                record['trials'].append({'target': name, 'sequence': sequence,
                    'png_sha256': hashlib.sha256(after).hexdigest(), 'peer_unchanged': True})
        for name, access in (('alpha', a), ('beta', b)):
            (output / (name + '-final.png')).write_bytes(engine.frame(access)['payload'])
        store = SaveStore(engine, output / 'saves')
        store.write(a, '0', b'owned-demo-save-a')
        store.write(b, '0', b'owned-demo-save-b')
        assert store.read(b, '0') == b'owned-demo-save-b'
        engine.routes.bind(a, 'virtual:pcm-a', 'pcm')
        engine.routes.push_pcm(a, 'virtual:pcm-a', bytes.fromhex('01000200'))
        assert engine.routes.pop_pcm(a, 'virtual:pcm-a') == bytes.fromhex('01000200')
        record['software_pcm_loopback'] = True
        record['physical_audio_validation'] = False
        try:
            engine.start('gpu-demo', required=('gpu',))
        except UnsupportedCapability:
            record['unsupported_gpu_denied'] = True
        else:
            raise AssertionError('unsupported GPU request accepted')
        engine.stop(a)
        assert engine.send_key(b) == 11
        fresh_a = engine.start('demo-owner-a')
        assert store.read(fresh_a, '0') == b'owned-demo-save-a'
        record['owner_save_survives_session_restart'] = True
        record['peer_after_revoke'] = True
        record['result'] = 'passed-local-engine-only'
    except BaseException as exc:
        record['result'] = 'failed'
        record['error_type'] = type(exc).__name__
        raise
    finally:
        for target in (engine, controller):
            if target is not None:
                try:
                    target.close()
                except Exception as exc:
                    cleanup_errors.append(type(exc).__name__)
        record['engine_reservations_empty'] = engine is None or not engine.budgets.snapshot()
        record['host_reservations_empty'] = controller is None or not controller.budgets.snapshot()
        record['virtual_routes_empty'] = engine is None or not engine.routes.ports
        if cleanup_errors or not all(record[key] for key in ('engine_reservations_empty', 'host_reservations_empty', 'virtual_routes_empty')):
            record['result'] = 'failed-cleanup'
            record['cleanup_errors'] = cleanup_errors
        else:
            shutil.rmtree(stage)
            if controller is not None:
                shutil.rmtree(controller.state_dir)
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')
        if record['result'] == 'failed-cleanup':
            raise RuntimeError('owned cleanup unresolved; source retained for recovery')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-revision', required=True)
    args = parser.parse_args()
    result = run_demo(args.output, args.source_revision)
    print(json.dumps({'result': result['result'], 'trials': len(result['trials'])}))


if __name__ == '__main__':
    main()
