# SPDX-License-Identifier: Apache-2.0
"""Discover accessible DRM render devices and validate one VA-API encode on demand."""
import os
from pathlib import Path
import stat

from streaming.media import ffmpeg

DRM = Path('/sys/class/drm')
RENDER = Path('/dev/dri')
VAAPI_DRIVERS = {('0x8086', 'i915'), ('0x8086', 'xe'), ('0x1002', 'amdgpu')}


def render_devices():
    devices = []
    for entry in sorted(DRM.glob('renderD[0-9]*')):
        node = RENDER / entry.name
        try:
            number = (entry / 'dev').read_text().strip()
            vendor = (entry / 'device/vendor').read_text().strip()
            driver = (entry / 'device/driver').readlink().name
            info = node.stat()
        except OSError:
            continue
        if not stat.S_ISCHR(info.st_mode) or number != f'{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}':
            continue
        devices.append({'node': str(node), 'vendor': vendor, 'driver': driver,
                        'accessible': os.access(node, os.R_OK | os.W_OK),
                        'vaapi_candidate': (vendor, driver) in VAAPI_DRIVERS})
    return devices


def validate_vaapi_h264(node):
    if os.geteuid() == 0:
        raise PermissionError('use the owned non-root lab account for encoder validation')
    if not any(device['node'] == node and device['accessible'] and device['vaapi_candidate']
               for device in render_devices()):
        raise ValueError('no accessible supported VA-API render candidate')
    encoded = ffmpeg(['-init_hw_device', f'vaapi=adp:{node}', '-filter_hw_device', 'adp',
                      '-f', 'lavfi', '-i', 'testsrc2=s=320x200:r=24',
                      '-vf', 'format=nv12,hwupload', '-frames:v', '1',
                      '-c:v', 'h264_vaapi', '-f', 'h264', 'pipe:1'])
    decoded = ffmpeg(['-f', 'h264', '-i', 'pipe:0', '-frames:v', '1',
                      '-pix_fmt', 'yuv420p', '-f', 'rawvideo', 'pipe:1'], encoded)
    if len(decoded) != 320 * 200 * 3 // 2:
        raise RuntimeError('VA-API frame did not round-trip at the expected size')
    return {'node': node, 'encoder': 'h264_vaapi', 'encoded_bytes': len(encoded), 'decoded_frames': 1}
