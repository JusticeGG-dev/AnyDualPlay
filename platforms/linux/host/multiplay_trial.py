# SPDX-License-Identifier: Apache-2.0
"""Run four owned service workloads and verify real cgroup v2 resource changes."""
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
import time

from core.engine import SessionEngine
from core.performance import Profile, apply_profile
from core.session_budget import AdmissionError, Budget
from platforms.linux.host.backend import LinuxHostBackend
from platforms.linux.host.controller import HostController
from platforms.linux.host.safety import SafetyPressure, check_headroom


def limits(group):
    return {key: (group / key).read_text().strip() for key in
            ('cpu.max', 'cpu.weight', 'memory.current', 'memory.high', 'memory.max', 'memory.swap.max')}


def retry_pressure(operation, record, *, timeout=25):
    deadline = time.monotonic() + timeout
    while True:
        try:
            return operation()
        except SafetyPressure as exc:
            record.setdefault('pressure_deferrals', []).append(exc.telemetry)
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)


def exercise(engine, backend, controller, record):
    accesses = [retry_pressure(lambda: engine.start(f'phase5-worker-{index}'), record)
                for index in range(1, 5)]
    baselines = [engine.frame(access)['payload'] for access in accesses]
    if len(set(baselines)) != 4:
        raise RuntimeError('owned service framebuffers are not distinct')
    groups = [controller.cgroup(backend.slots[access.session_id]) for access in accesses]
    record['four_distinct_cgroups'] = len(set(groups)) == 4
    if not record['four_distinct_cgroups']:
        raise RuntimeError('owned cgroup collision')
    for index, access in enumerate(accesses):
        previous = baselines[index]
        if engine.send_key(access) != 1:
            raise RuntimeError('unexpected service input counter')
        baselines[index] = engine.frame(access)['payload']
        if previous == baselines[index] or any(
            engine.frame(peer)['payload'] != baselines[other]
            for other, peer in enumerate(accesses) if index != other
        ):
            raise RuntimeError('cgroup-backed input crossed service framebuffers')
    record['independent_inputs'] = True
    record['frame_digests'] = [hashlib.sha256(frame).hexdigest() for frame in baselines]
    record['safety_telemetry'] = retry_pressure(check_headroom, record)

    target = accesses[0]
    record['live_limits'] = {'balanced': limits(groups[0])}
    for profile in (Profile.PERFORMANCE, Profile.ECO, Profile.BALANCED):
        retry_pressure(lambda: apply_profile(engine, target, profile), record)
        record['live_limits'][profile.name.lower() + '_after_resize'] = limits(groups[0])
        if engine.frame(target)['payload'] != baselines[0]:
            raise RuntimeError('framebuffer changed across a resource update')
    try:
        apply_profile(engine, target, Profile.EXPERIMENTAL)
    except PermissionError:
        record['experimental_without_opt_in_denied'] = True
    else:
        raise AssertionError('Experimental accepted without operator opt-in')
    if not record['safety_telemetry']['cpu_thermal']:
        try:
            apply_profile(engine, target, Profile.EXPERIMENTAL, experimental_opt_in=True)
        except AdmissionError:
            record['experimental_without_sensors_denied'] = True
        else:
            raise AssertionError('Experimental accepted without thermal telemetry')

    try:
        engine.reconfigure(target, Budget(controller.capacity.cpu_units, 256, 0))
    except AdmissionError:
        record['competing_capacity_request_denied'] = True
    else:
        raise AssertionError('competing request exceeded capacity')
    try:
        engine.reconfigure(target, Budget(20, 16, 0))
    except AdmissionError:
        record['unsafe_memory_decrease_denied'] = True
    else:
        raise AssertionError('resize omitted workload memory headroom')
    try:
        engine.start('fifth-worker')
    except AdmissionError:
        record['configured_session_limit_enforced'] = True
    else:
        raise AssertionError('fifth service exceeded the configured budget')

    engine.stop(target)
    if groups[0].exists() or engine.send_key(accesses[1]) != 2:
        raise RuntimeError('stop did not clean only the targeted service')
    replacement = retry_pressure(lambda: engine.start('replacement-worker'), record)
    if engine.send_key(replacement) != 1:
        raise RuntimeError('replacement workload inherited input state')
    record['replacement_starts_clean'] = True


def run(output, revision):
    if platform.system() != 'Linux' or os.geteuid() != 0 or not Path('/run/systemd/system').is_dir():
        raise RuntimeError('requires authorized root on disposable systemd Linux')
    output.mkdir(parents=True, exist_ok=False)
    stage = Path(tempfile.mkdtemp(prefix='adp-phase5-', dir='/opt'))
    stage.chmod(0o755)
    controller = engine = None
    record = {'source_revision': revision, 'kernel': platform.release(), 'physical_validation': False,
              'result': 'incomplete', 'reserve': {'cpu_percent_of_one_core': 20, 'memory_mib': 256}}
    try:
        repo = Path(__file__).resolve().parents[3]
        for directory in ('core', 'platforms'):
            shutil.copytree(repo / directory, stage / directory, ignore=shutil.ignore_patterns('__pycache__'))
        probe = stage / 'probe'
        subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-O2',
                        str(stage / 'platforms/linux/poc/probe.c'), '-o', str(probe), '-lX11', '-lXtst'],
                       check=True, timeout=30)
        controller = HostController(secrets.token_hex(8), stage, probe, max_sessions=4,
                                    safety_reserve=Budget(20, 256, 0))
        backend = LinuxHostBackend(controller)
        engine = SessionEngine(backend, controller.capacity)
        # Package setup can leave the runner's ten-second PSI average elevated.
        record['admission_telemetry'] = retry_pressure(check_headroom, record, timeout=85)
        exercise(engine, backend, controller, record)
        record['result'] = 'passed-owned-systemd-cgroup-v2'
    except SafetyPressure as exc:
        record.update(result='blocked-sustained-host-pressure', error_type=type(exc).__name__)
    except BaseException as exc:
        record.update(result='failed', error_type=type(exc).__name__)
        raise
    finally:
        errors = []
        for resource in (engine, controller):
            if resource is not None:
                try:
                    resource.close()
                except Exception as exc:
                    errors.append(type(exc).__name__)
        record['cleanup'] = {'engine_reservations_empty': engine is None or not engine.budgets.snapshot(),
                             'host_reservations_empty': controller is None or not controller.budgets.snapshot(),
                             'errors': errors}
        if errors:
            record['result'] = 'failed-cleanup'
        else:
            shutil.rmtree(stage)
            if controller:
                shutil.rmtree(controller.state_dir)
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')
        if errors:
            raise RuntimeError('owned cgroup cleanup unresolved')
    return record['result'] == 'passed-owned-systemd-cgroup-v2'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-revision', required=True)
    options = parser.parse_args()
    raise SystemExit(0 if run(options.output, options.source_revision) else 1)
