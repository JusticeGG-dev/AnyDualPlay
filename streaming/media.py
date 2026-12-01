# SPDX-License-Identifier: Apache-2.0
"""External FFmpeg codecs and private PulseAudio sinks; no hardware claim."""
import os
from pathlib import Path
import subprocess
import threading
import time
from platforms.linux.slots import SLOTS, session_slots

LAB_VIEWPORTS = ((320, 200), (640, 400))


def tone_frequency(sink):
    index = SLOTS.index(sink)
    return (440, 880, 680, 770)[index] if index < 4 else 960 + 80 * (index - 4)


def ffmpeg(args, data=None, env=None):
    result = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-max_alloc', '16777216', '-threads', '1',
                             *args], input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=8, env=env, check=True)
    if len(result.stdout) > 1024 * 1024:
        raise ValueError('media output exceeded lab bound')
    return result.stdout


def encode_jpeg(png):
    return ffmpeg(['-f','image2pipe','-i','pipe:0','-frames:v','1','-threads','1',
                   '-c:v','mjpeg','-q:v','5','-f','image2pipe','pipe:1'], png)


def validate_jpeg_viewport(data):
    """Bound encoded size and SOF dimensions before starting a native decoder.

    This reads JPEG segment metadata only; FFmpeg still performs all decoding.
    Only the two owned lab viewports are accepted.
    """
    if not isinstance(data, bytes) or not 4 <= len(data) <= 262144 or data[:2] != b'\xff\xd8':
        raise ValueError('invalid or oversized JPEG envelope')
    offset = 2
    dimensions = None
    sof = {0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}
    while offset < len(data):
        if data[offset] != 0xff:
            raise ValueError('invalid JPEG segment')
        while offset < len(data) and data[offset] == 0xff:
            offset += 1
        if offset >= len(data):break
        marker = data[offset];offset += 1
        if marker in (0xd8,0xd9,0x00) or 0xd0 <= marker <= 0xd7:
            raise ValueError('JPEG dimensions missing before image data')
        if offset + 2 > len(data):break
        length = int.from_bytes(data[offset:offset+2],'big')
        if length < 2 or offset + length > len(data):break
        if marker == 0xda:
            if dimensions and length >= 6:
                return dimensions
            raise ValueError('JPEG dimensions missing before scan')
        if marker in sof:
            if dimensions:
                raise ValueError('duplicate JPEG frame header')
            if length < 8 or data[offset+2] != 8:
                raise ValueError('unsupported JPEG precision')
            height = int.from_bytes(data[offset+3:offset+5],'big')
            width = int.from_bytes(data[offset+5:offset+7],'big')
            components = data[offset+7]
            if components not in (1,3) or length != 8 + 3 * components:
                raise ValueError('invalid JPEG component metadata')
            if (width, height) not in LAB_VIEWPORTS:
                raise ValueError('JPEG dimensions exceed owned viewport')
            dimensions = width, height
        offset += length
    raise ValueError('truncated JPEG metadata')


def decode_jpeg(jpeg):
    width, height = validate_jpeg_viewport(jpeg)
    raw = ffmpeg(['-protocol_whitelist', 'pipe', '-f', 'mjpeg', '-c:v', 'mjpeg',
                  '-max_pixels', str(640 * 400), '-i', 'pipe:0', '-frames:v', '1', '-threads', '1',
                  '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'], jpeg)
    if len(raw) != width * height * 3:
        raise ValueError('decoded image dimensions do not match owned viewport')
    return raw


class PrivateAudio:
    def __init__(self, directory, *, max_sessions=2, generate_tones=True, identity=None, executable="ffmpeg"):
        self.identities = session_slots(max_sessions) if identity is None else (identity,)
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700)
        self.socket = self.directory / 'native'
        self.env = {'PATH': os.defpath, 'HOME': str(self.directory.resolve()),
                    'XDG_RUNTIME_DIR': str(self.directory.resolve()),
                    'PULSE_SERVER': 'unix:' + str(self.socket.resolve()), 'LANG': 'C'}
        self.children = []
        self.generate_tones = generate_tones
        self.executable = str(executable)
        self.condition = threading.Condition()
        self.latest = {}
        self.consumed = dict.fromkeys(self.identities, 0)
        self.readers = []
        self.stopping = False

    def start(self):
        self.children.append(subprocess.Popen(['pulseaudio', '--daemonize=no', '--exit-idle-time=-1',
            '--use-pid-file=no', '-n', '--load=module-native-protocol-unix socket=' + str(self.socket.resolve()) + ' auth-anonymous=1',
            *(f'--load=module-null-sink sink_name={sink} rate=48000 channels=1 norewinds=1'
              for sink in self.identities)],
            env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        from platforms.linux.poc.session import wait_for
        wait_for(lambda: self.socket.exists(), timeout=5)
        for sink in self.identities if self.generate_tones else ():
            frequency = tone_frequency(sink)
            env = {**self.env, 'PULSE_SINK':sink}
            self.children.append(subprocess.Popen([self.executable,'-hide_banner','-loglevel','error',
                '-filter_threads','1','-re','-f','lavfi','-i',f'sine=frequency={frequency}:sample_rate=48000',
                '-ac','1','-f','pulse',sink], env=env,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

        for sink in self.identities:
            child = subprocess.Popen([self.executable,'-hide_banner','-loglevel','error',
                '-f','pulse','-fragment_size','9600','-i',sink+'.monitor',
                '-ac','1','-ar','48000','-f','s16le','pipe:1'],env=self.env,
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            self.children.append(child)
            reader=threading.Thread(target=self._read,args=(sink,child))
            self.readers.append(reader);reader.start()
        with self.condition:
            if not self.condition.wait_for(lambda:len(self.latest)==len(self.identities),timeout=8):
                raise TimeoutError('private audio capture did not start')

    def _read(self,sink,child):
        sequence=0
        while not self.stopping:
            data=child.stdout.read(9600)  # 100ms mono PCM, bounded single latest chunk.
            if len(data)!=9600:break
            sequence+=1
            with self.condition:
                self.latest[sink]=(sequence,data)
                self.condition.notify_all()

    def capture(self, sink):
        if sink not in self.consumed:
            raise ValueError('unknown private sink')
        with self.condition:
            def fresh():
                return self.stopping or (sink in self.latest and self.latest[sink][0] > self.consumed[sink])

            if not self.condition.wait_for(fresh, timeout=3) or self.stopping:
                raise TimeoutError('no fresh private audio chunk')
            sequence,data=self.latest[sink]
            self.consumed[sink]=sequence
            return data

    def close(self):
        with self.condition:
            self.stopping = True
            self.condition.notify_all()
        children = list(reversed(self.children))
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill();child.wait(timeout=3)
            if child.stdout is not None:child.stdout.close()
        for reader in self.readers:
            reader.join(timeout=3)
            if reader.is_alive():raise RuntimeError('private audio reader failed to stop')
