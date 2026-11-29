# SPDX-License-Identifier: Apache-2.0
"""External FFmpeg codecs and private PulseAudio sinks; no hardware claim."""
import os
from pathlib import Path
import subprocess


def ffmpeg(args, data=None, env=None):
    result = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-threads', '1',
                             *args], input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=8, env=env, check=True)
    if len(result.stdout) > 1024 * 1024:
        raise ValueError('media output exceeded lab bound')
    return result.stdout


def encode_jpeg(png):
    return ffmpeg(['-f','image2pipe','-i','pipe:0','-frames:v','1','-threads','1',
                   '-c:v','mjpeg','-q:v','5','-f','image2pipe','pipe:1'], png)


def decode_jpeg(jpeg):
    raw = ffmpeg(['-f','image2pipe','-i','pipe:0','-frames:v','1','-threads','1',
                  '-pix_fmt','rgb24','-f','rawvideo','pipe:1'], jpeg)
    if len(raw) != 320 * 200 * 3:
        raise ValueError('decoded image dimensions do not match owned viewport')
    return raw


class PrivateAudio:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700)
        self.socket = self.directory / 'native'
        self.env = {'PATH': os.defpath, 'HOME': str(self.directory.resolve()),
                    'XDG_RUNTIME_DIR': str(self.directory.resolve()),
                    'PULSE_SERVER': 'unix:' + str(self.socket.resolve()), 'LANG': 'C'}
        self.children = []

    def start(self):
        self.children.append(subprocess.Popen(['pulseaudio', '--daemonize=no', '--exit-idle-time=-1',
            '--use-pid-file=no', '-n', '--load=module-native-protocol-unix socket=' + str(self.socket.resolve()) + ' auth-anonymous=1',
            '--load=module-null-sink sink_name=alpha rate=48000 channels=1',
            '--load=module-null-sink sink_name=beta rate=48000 channels=1'],
            env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        from platforms.linux.poc.session import wait_for
        wait_for(lambda: self.socket.exists(), timeout=5)
        for sink, frequency in (('alpha',440),('beta',880)):
            env = {**self.env, 'PULSE_SINK':sink}
            self.children.append(subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error',
                '-re','-f','lavfi','-i',f'sine=frequency={frequency}:sample_rate=48000',
                '-ac','1','-f','pulse',sink], env=env,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

    def capture(self, sink):
        if sink not in ('alpha','beta'):
            raise ValueError('unknown private sink')
        return ffmpeg(['-f','pulse','-i',sink + '.monitor','-t','0.2',
                       '-ac','1','-ar','48000','-f','s16le','pipe:1'], env=self.env)

    def close(self):
        for child in reversed(self.children):
            if child.poll() is None:
                child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait(timeout=3)
