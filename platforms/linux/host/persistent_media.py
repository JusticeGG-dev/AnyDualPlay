# SPDX-License-Identifier: Apache-2.0
"""Measure one persistent, bounded X11/Pulse encoder without changing live transport."""
import json
import subprocess

from streaming.phase5_video import media_run


def start(session, audio, runtime):
    output = runtime / 'capture.mkv'
    if output.exists() or hasattr(session, 'capture_process'):
        raise ValueError('only one persistent capture per session')
    with (runtime / 'capture.log').open('wb') as log:
        process = subprocess.Popen([
            'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-filter_threads', '1',
            '-thread_queue_size', '8', '-f', 'x11grab', '-framerate', '30', '-video_size', '1280x720',
            '-i', session.env['DISPLAY'], '-thread_queue_size', '16', '-f', 'pulse',
            '-fragment_size', '9600', '-i', f'{session.identity}.monitor',
            '-map', '0:v:0', '-map', '1:a:0', '-t', '12', '-fs', '4194304',
            '-fps_mode', 'passthrough', '-c:v', 'libx264', '-preset', 'ultrafast',
            '-tune', 'zerolatency', '-threads:v', '1', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '64k', '-threads:a', '1', str(output),
        ], env={**audio.env, **session.env}, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    session.capture_process = process
    return process


def finish(session, runtime):
    process = session.capture_process
    if process.wait(timeout=35):
        raise RuntimeError(f'persistent encoder exited with status {process.returncode}')
    output = runtime / 'capture.mkv'
    probe = json.loads(media_run('ffprobe', '-v', 'error', '-show_streams', '-show_packets', '-of', 'json', str(output)))
    video, audio = probe['streams']
    if (video['codec_name'], video['width'], video['height'], audio['codec_name']) != ('h264', 1280, 720, 'aac'):
        raise RuntimeError('persistent encoder produced an unexpected stream')
    times = [float(packet['pts_time']) for packet in probe['packets'] if packet['stream_index'] == video['index']]
    raw = media_run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-threads', '1', '-i', str(output),
                    '-map', '0:v:0', '-threads', '1', '-fps_mode', 'passthrough', '-f', 'framemd5', '-')
    frames = [line.rsplit(b',', 1)[-1] for line in raw.splitlines() if not line.startswith(b'#')]
    pcm = media_run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-threads', '1', '-i', str(output),
                    '-map', '0:a:0', '-ac', '1', '-ar', '48000', '-f', 's16le', '-')
    if len(times) < 2 or len(frames) != len(times) or len(pcm) < 96000 or times[-1] <= times[0]:
        raise RuntimeError(
            f'incomplete persistent media: {len(times)} video packets, {len(frames)} decoded frames, '
            f'{len(pcm)} decoded PCM bytes'
        )
    return {'resolution': [1280, 720], 'target_fps': 30, 'frames_decoded': len(frames),
            'observed_fps': (len(times) - 1) / (times[-1] - times[0]),
            'max_video_gap_ms': max(b - a for a, b in zip(times, times[1:])) * 1000,
            'decoded_pcm_bytes': len(pcm), 'distinct_frames': len(set(frames)),
            'encoded_bytes': output.stat().st_size}
