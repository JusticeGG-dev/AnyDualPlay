# SPDX-License-Identifier: Apache-2.0
"""Read-only Mac feasibility gate. Does not create/start/alter any VM or setting."""
import argparse
import json
import platform
import shutil
import subprocess
from pathlib import Path

GIB = 1024**3


def assess(pressure, ram_bytes, disk_free_bytes, orb_available):
    blockers = []
    # This sysctl exports dispatch NOTE_MEMORYSTATUS flags, not internal XNU enum values.
    if pressure != 1:
        blockers.append('memory_pressure_not_normal_or_unknown')
    if ram_bytes < 8 * GIB:
        blockers.append('less_than_8GiB_host_ram')
    if disk_free_bytes < 10 * GIB:
        blockers.append('less_than_10GiB_free_disk')
    if not orb_available:
        blockers.append('existing_OrbStack_not_available')
    return {'eligible_for_bounded_trial': not blockers, 'blockers': blockers,
            'pressure_dispatch_flag': pressure, 'ram_bytes': ram_bytes,
            'disk_free_bytes': disk_free_bytes,
            'proposed_limits': {'cpu_cores': 1, 'memory_mib': 1536, 'disk_gib': 3},
            'proposed_create_arguments': ['orbctl', 'create', '--isolated', '--isolate-network',
                '--memory', '1536M', '--cpus', '1', '--disk', '3G', '--user', 'adp',
                'ubuntu:24.04', 'anydualplay-m001b'],
            'actions_performed': [], 'guest_created': False,
            'limits': ['shared OrbStack Linux kernel', 'no GUI by default',
                       'isolated mode has no host files/SSH-agent/USB/audio integration',
                       'passing preflight is not a promise of zero host interference']}


def sysctl_integer(name):
    result = subprocess.run(['sysctl', '-n', name], text=True, capture_output=True, timeout=5, check=True)
    return int(result.stdout.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if platform.system() != 'Darwin':
        raise SystemExit('Mac-only read-only preflight; no simulated assessment')
    try:
        pressure = sysctl_integer('kern.memorystatus_vm_pressure_level')
    except (ValueError, subprocess.SubprocessError):
        pressure = None
    result = assess(pressure, sysctl_integer('hw.memsize'),
                    shutil.disk_usage(Path.cwd()).free, bool(shutil.which('orbctl')))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as output:
        json.dump(result, output, indent=2)
        output.write('\n')
    print(json.dumps({'eligible': result['eligible_for_bounded_trial'], 'blockers': result['blockers']}))
    return 0 if result['eligible_for_bounded_trial'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
