# SPDX-License-Identifier: Apache-2.0
"""Read-only, non-identifying inventory for authorized Linux qualification."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

CODECS = ('libx264', 'h264', 'aac', 'h264_vaapi', 'h264_nvenc', 'h264_qsv', 'h264_v4l2m2m')
VENDORS = {'0x1002': 'AMD', '0x10de': 'NVIDIA', '0x8086': 'Intel'}


def observed(*command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=4, check=True)
        return result.stdout
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return None


def read_value(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def video_and_input(sysfs, devices):
    drm = sysfs / 'class/drm'
    kernels = []
    for entry in sorted(drm.glob('renderD*')):
        driver = entry / 'device/driver'
        vendor = read_value(entry / 'device/vendor') or ''
        node = devices / 'dri' / entry.name
        kernels.append({'vendor': VENDORS.get(vendor, 'other or unavailable'),
                        'driver': driver.resolve().name if driver.is_symlink() else None,
                        'render_node_present': node.exists(),
                        'read_write_access': os.access(node, os.R_OK | os.W_OK)})
    statuses = [read_value(entry) for entry in drm.glob('*/status')]
    pads = 0
    for event in (devices / 'input').glob('event*'):
        properties = observed('udevadm', 'info', '--query=property', '--name', str(event))
        if properties and 'ID_INPUT_JOYSTICK=1' in properties.splitlines():
            pads += 1
    return {'drm_render_nodes': kernels, 'kernel_display_status': {
        status: statuses.count(status) for status in ('connected', 'disconnected', 'unknown')},
        'udev_joystick_count': pads if shutil.which('udevadm') else None}


def codec_inventory(executable):
    versions = observed(executable, '-version')
    result = {'version': versions.splitlines()[0] if versions else None}
    for mode in ('encoders', 'decoders'):
        content = observed(executable, '-' + mode)
        names = {fields[1] for line in (content or '').splitlines()
                 if (fields := line.split()) and len(fields) >= 2 and
                 re.fullmatch(r'[VAS][A-Z.]{5}', fields[0])}
        result[mode] = [codec for codec in CODECS if codec in names] if content else None
    content = observed(executable, '-hwaccels')
    result['compiled_acceleration_methods'] = content.splitlines()[1:] if content else None
    return result


def desktop_inventory():
    outputs = observed('xrandr', '--current') if os.environ.get('DISPLAY') else None
    audio = {name: observed('pactl', 'list', 'short', name) for name in ('sinks', 'sources')}
    return {'x11_query_completed': outputs is not None, 'connected_x11_mode_count':
            sum(' connected' in line for line in outputs.splitlines()) if outputs else None,
            'pulse_device_counts': {name: len(items.splitlines()) if items is not None else None
                                    for name, items in audio.items()}}


def inventory(executable, *, desktop=False):
    if sys.platform != 'linux':
        return {'result': 'unsupported-environment', 'physical_validation': False}
    from platforms.linux.host.controller import discover_capacity
    capacity = None
    cg = Path('/sys/fs/cgroup/cgroup.controllers').is_file()
    if cg:
        try:
            budget = discover_capacity()
            capacity = {'cpu_units': budget.cpu_units, 'memory_mib': budget.memory_mib}
        except (OSError, ValueError, StopIteration):
            pass
    return {'result': 'inventory-only', 'physical_validation': False,
            'systemd_runtime': Path('/run/systemd/system').is_dir(), 'cgroup_v2': cg,
            'kernel': platform.release(), 'architecture': platform.machine(),
            'host_cpu_memory_availability': capacity,
            'programs': {name: shutil.which(name) is not None for name in
                         ('Xvfb', 'xauth', 'pulseaudio', 'openssl', 'ssh', 'pactl', 'xrandr', 'udevadm', 'cc')},
            'codec_inventory': codec_inventory(executable),
            **video_and_input(Path('/sys'), Path('/dev')),
            'desktop_observations': desktop_inventory() if desktop else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--desktop', action='store_true',
                        help='query the authorized current display and PulseAudio context')
    parser.add_argument('--require-integrated', action='store_true',
                        help='report a blocker if the Linux H.264 host prerequisites are absent')
    args = parser.parse_args()
    report = inventory(args.ffmpeg, desktop=args.desktop)
    blockers = []
    if args.require_integrated:
        if not (report.get('systemd_runtime') and report.get('cgroup_v2')):
            blockers.append('systemd/cgroup v2 is unavailable')
        available = report.get('host_cpu_memory_availability') or {}
        if available.get('cpu_units', 0) < 320 or available.get('memory_mib', 0) < 1792:
            blockers.append('two-slot admission headroom is unavailable')
        programs = report.get('programs', {})
        if any(not programs.get(name) for name in ('Xvfb', 'xauth', 'pulseaudio', 'openssl', 'cc')):
            blockers.append('one or more host programs are unavailable')
        codecs = report.get('codec_inventory', {})
        if not {'libx264', 'aac'}.issubset(codecs.get('encoders') or ()):
            blockers.append('selected FFmpeg lacks H.264/AAC encoders')
        if not {'h264', 'aac'}.issubset(codecs.get('decoders') or ()):
            blockers.append('selected FFmpeg lacks H.264/AAC decoders')
    report['preflight_blockers'] = blockers
    print(json.dumps(report, indent=2))
    return 2 if blockers else 0


if __name__ == '__main__':
    raise SystemExit(main())
