# SPDX-License-Identifier: Apache-2.0
"""Bounded X11/PulseAudio to H.264/AAC and software decode benchmark."""
import json
from pathlib import Path
import subprocess
import time


def media_run(*args, env=None):
    return subprocess.check_output(args, stdin=subprocess.DEVNULL, env=env, timeout=20)


def measure(session, audio_env, directory):
    output = Path(directory) / f'{session.identity}.mkv'
    start = time.monotonic()
    media_run(
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-filter_threads', '1',
        '-thread_queue_size', '16', '-f', 'x11grab', '-framerate', '24', '-video_size', '640x480',
        '-i', session.env['DISPLAY'], '-thread_queue_size', '16', '-f', 'pulse', '-fragment_size', '9600',
        '-i', f'{session.identity}.monitor', '-map', '0:v:0', '-map', '1:a:0',
        '-t', '5', '-fs', '2097152', '-c:v', 'libx264', '-preset', 'ultrafast',
        '-tune', 'zerolatency', '-threads:v', '1', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '64k', '-threads:a', '1', str(output),
        env={**audio_env, **session.env},
    )
    capture_elapsed = time.monotonic() - start
    probe = json.loads(media_run('ffprobe', '-v', 'error', '-show_streams', '-show_packets',
                                 '-of', 'json', str(output)))
    video, audio = probe['streams']
    if (video['codec_name'], video['width'], video['height'], audio['codec_name']) != ('h264', 640, 480, 'aac'):
        raise RuntimeError('unexpected encoded stream format')
    tracks = {stream['index']: [] for stream in (video, audio)}
    for packet in probe['packets']:
        tracks[packet['stream_index']].append(float(packet['pts_time']))
    video_pts, audio_pts = tracks[video['index']], tracks[audio['index']]
    start = time.monotonic()
    raw = media_run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-threads', '1', '-i', str(output),
                    '-map', '0:v:0', '-threads', '1', '-f', 'framemd5', '-')
    decode_elapsed = time.monotonic() - start
    frame_digests = [line.rsplit(b',', 1)[-1] for line in raw.splitlines() if not line.startswith(b'#')]
    if len(frame_digests) < 100 or len(frame_digests) != len(video_pts) or len(audio_pts) < 180:
        raise RuntimeError('insufficient decoded video or audio timestamps')
    pcm = media_run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-threads', '1', '-i', str(output),
                    '-map', '0:a:0', '-ac', '1', '-ar', '48000', '-f', 's16le', '-')
    if len(pcm) < 96_000:
        raise RuntimeError('insufficient decoded audio')
    return {
        'session': session.identity, 'codec': 'h264/libx264', 'resolution': [640, 480], 'target_fps': 24,
        'decoded_frames': len(frame_digests), 'distinct_frame_digests': len(set(frame_digests)),
        'decoded_pcm_bytes': len(pcm), 'encoded_bytes': output.stat().st_size,
        'capture_wall_seconds': round(capture_elapsed, 3), 'decode_wall_seconds': round(decode_elapsed, 3),
        'video_max_pts_gap_ms': round(max(b - a for a, b in zip(video_pts, video_pts[1:])) * 1000, 2),
        'start_audio_minus_video_pts_ms': round((audio_pts[0] - video_pts[0]) * 1000, 2),
        'last_audio_minus_video_pts_ms': round((audio_pts[-1] - video_pts[-1]) * 1000, 2),
    }
