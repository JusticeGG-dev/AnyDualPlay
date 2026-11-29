# SPDX-License-Identifier: Apache-2.0
"""Separate-process HTTPS client; certificate trust must be supplied out of band."""
import argparse
import array
import hashlib
import http.client
import json
import ssl
import statistics
import sys
import time
from urllib.parse import urlsplit

from streaming.media import LAB_VIEWPORTS, decode_jpeg


class Client:
    def __init__(self, url, certificate):
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.hostname != '127.0.0.1' or not parsed.port
                or parsed.path not in ('', '/') or '?' in url or '#' in url or parsed.username is not None):
            raise ValueError('client supports only explicit loopback HTTPS seeds')
        self.host, self.port = parsed.hostname, parsed.port
        self.context = ssl.create_default_context(cafile=str(certificate))
        self.context.minimum_version = ssl.TLSVersion.TLSv1_3
        self.token = None
        self.epoch = 0
        self.sequence = 0
        self.tls_version = None

    def request(self, path, data=None, authenticated=True):
        connection = http.client.HTTPSConnection(self.host,self.port,context=self.context,timeout=12)
        headers = {}
        if authenticated and self.token:
            headers.update(Authorization='Bearer ' + self.token)
            headers['X-Connection-Epoch'] = str(self.epoch)
        body = None
        if data is not None:
            body = json.dumps(data)
            headers['Content-Type'] = 'application/json'
        try:
            connection.connect()
            self.tls_version = connection.sock.version()
            connection.request('POST' if data is not None else 'GET',path,body,headers)
            response = connection.getresponse()
            content = response.read(1024 * 1024 + 1)
            if len(content) > 1024 * 1024:
                raise ValueError('response exceeded bound')
            return response.status,content
        finally:
            connection.close()

    def stream(self, *, max_parts=20):
        if type(max_parts) is not int or not 1 <= max_parts <= 40:
            raise ValueError('unsupported multipart profile')
        connection = http.client.HTTPSConnection(self.host,self.port,context=self.context,timeout=12)
        start = time.monotonic_ns()
        frames = chunks = payload_bytes = audio_bytes = 0
        first = None
        frequencies = []
        decoded_sizes = set()
        try:
            connection.request('GET','/avstream',headers={'Authorization':'Bearer '+self.token,
                               'X-Connection-Epoch':str(self.epoch)})
            response = connection.getresponse()
            if response.status != 200:
                raise PermissionError('stream denied')
            while True:
                boundary = response.readline(256)
                if boundary == b'--adp-frame--\r\n':
                    if response.read(1) or not frames or not chunks:
                        raise ValueError('invalid stream termination')
                    break
                if boundary != b'--adp-frame\r\n':
                    raise ValueError('invalid stream boundary')
                kind = response.readline(256).strip()
                length = response.readline(256).strip()
                if not length.startswith(b'Content-Length: ') or response.readline(256) != b'\r\n':
                    raise ValueError('invalid part headers')
                size = int(length[16:])
                if not 0 < size <= 262144 or frames + chunks >= max_parts:
                    raise ValueError('part exceeds experiment bounds')
                data = response.read(size)
                if len(data) != size or response.read(2) != b'\r\n':
                    raise ValueError('truncated media part')
                payload_bytes += size
                if kind == b'Content-Type: image/jpeg':
                    decoded_sizes.add(len(decode_jpeg(data)))
                    frames += 1
                    if first is None:first = (time.monotonic_ns()-start)/1e6
                elif kind == b'Content-Type: audio/pcm':
                    if len(data) % 2 or len(data) > 19200:
                        raise ValueError('invalid bounded PCM part')
                    samples = array.array('h',data)
                    if sys.byteorder != 'little':samples.byteswap()
                    if len(samples) < 4000:raise ValueError('audio chunk too short')
                    crossings = sum(samples[i-1] <= 0 < samples[i] for i in range(1,len(samples)))
                    frequencies.append(crossings*48000/len(samples))
                    chunks += 1;audio_bytes += size
                else:raise ValueError('unknown stream media type')
            elapsed = (time.monotonic_ns()-start)/1e9
            return {'video_frames':frames,'audio_chunks':chunks,'audio_bytes':audio_bytes,
                    'audio_frequency_median_hz':statistics.median(frequencies),
                    'payload_bytes':payload_bytes,'elapsed_seconds':elapsed,
                    'observed_video_fps':frames/elapsed,'payload_bits_per_second':payload_bytes*8/elapsed,
                    'first_decoded_frame_ms':first,'physical_playback':False,
                    'video_resolutions': [[w, h] for w, h in LAB_VIEWPORTS if w*h*3 in decoded_sizes]}
        finally:
            connection.close()

    def pair(self, code):
        status,data = self.request('/pair',{'code':code},authenticated=False)
        if status != 200:
            raise PermissionError('pairing denied')
        self.token = json.loads(data)['token']
        return self.connect()

    def connect(self):
        status,data = self.request('/connect',{})
        if status != 200:
            raise PermissionError('connection denied')
        reply = json.loads(data)
        self.epoch = reply['epoch']
        self.sequence = 0
        return reply

    def frame(self):
        status,data = self.request('/frame')
        if status != 200:
            raise PermissionError('frame denied')
        return decode_jpeg(data), data

    def key(self):
        self.sequence += 1
        status,data = self.request('/input',{'sequence':self.sequence})
        if status != 200:
            raise PermissionError(f'input denied (HTTP {status})')
        return json.loads(data)['events']


def exercise(config):
    if not __debug__:
        raise RuntimeError('the evidence command requires enabled assertions')
    client = Client(config['url'],config['certificate'])
    status, discovery = client.request('/info',authenticated=False)
    assert status == 200 and json.loads(discovery)['protocol'] == 'adp-loopback-lab-1'
    reply = client.pair(config['code'])
    raw,encoded = client.frame()
    initial = hashlib.sha256(raw).hexdigest()
    timings, trials = [], []
    for sequence in range(1,6):
        before = hashlib.sha256(raw).hexdigest()
        start = time.monotonic_ns()
        client.key()
        deadline = time.monotonic() + 5
        while True:
            raw,encoded = client.frame()
            after = hashlib.sha256(raw).hexdigest()
            if before != after:
                break
            if time.monotonic() > deadline:
                raise TimeoutError('decoded pixel did not change')
        elapsed = (time.monotonic_ns() - start)/1e6
        timings.append(elapsed)
        trials.append({'sequence':sequence,'changed':True,'input_to_decoded_pixel_ms':elapsed})
    old_epoch = client.epoch
    client.connect()  # New TLS connections + fresh epoch, same still-live workload.
    status,_ = client.request('/input',{'sequence':1})
    assert status == 200
    stale = client.epoch
    client.epoch = old_epoch
    assert client.request('/frame')[0] == 401
    client.epoch = stale
    status,multipart = client.request('/stream')
    assert status == 200 and multipart.count(b'Content-Type: image/jpeg') == 10
    frames=[]
    for part in multipart.split(b'--adp-frame\r\n')[1:]:
        header, data = part.split(b'\r\n\r\n',1)
        size = int(header.split(b'Content-Length: ')[1].split(b'\r\n')[0])
        frame = decode_jpeg(data[:size]); frames.append(hashlib.sha256(frame).hexdigest())
    av = client.stream()
    assert av['video_frames'] == 10 and av['audio_chunks'] == 10
    assert abs(av['audio_frequency_median_hz'] - config['frequency']) < 35
    # Abort an in-flight media response, then reconnect with a fresh epoch.
    interrupted = http.client.HTTPSConnection(client.host,client.port,context=client.context,timeout=12)
    interrupted.request('GET','/avstream',headers={'Authorization':'Bearer '+client.token,
                        'X-Connection-Epoch':str(client.epoch)})
    response = interrupted.getresponse()
    assert response.status == 200
    response.read(128)
    response.close();interrupted.close()
    client.connect()
    assert client.key() == 7
    status,pcm = client.request('/audio')
    assert status == 200 and len(pcm) > 8000
    samples = array.array('h',pcm)
    if sys.byteorder != 'little': samples.byteswap()
    crossing=sum(samples[i-1] <= 0 < samples[i] for i in range(1,len(samples)))
    frequency = crossing * 48000 / len(samples)
    assert abs(frequency - config['frequency']) < 35, (frequency,config['frequency'])
    return {'session':reply['session'],'tls':client.tls_version,'initial_decoded_sha256':initial,
            'final_decoded_sha256':hashlib.sha256(raw).hexdigest(),'trials':trials,
            'timing_ms':{'median':statistics.median(timings),'min':min(timings),'max':max(timings)},
            'av_stream':av,'stream_frames_decoded':len(frames),'pcm_bytes':len(pcm),'pcm_frequency_hz':frequency,
            'interrupted_stream_recovered':True,'reconnect_new_epoch':True,'stale_epoch_denied':True,
            'scope':'loopback input request to decoded changed pixel; no physical display latency'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    config=json.load(sys.stdin)  # Credentials never appear in argv/artifacts.
    print(json.dumps(exercise(config)))


if __name__ == '__main__':
    main()
