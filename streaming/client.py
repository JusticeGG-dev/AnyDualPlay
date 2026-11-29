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

from streaming.media import decode_jpeg


class Client:
    def __init__(self, url, certificate):
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or parsed.hostname != '127.0.0.1' or parsed.path not in ('','/') or parsed.query or parsed.username or parsed.password:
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
            raise PermissionError('input denied')
        return json.loads(data)['events']


def exercise(config):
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
            'stream_frames_decoded':len(frames),'pcm_bytes':len(pcm),'pcm_frequency_hz':frequency,
            'reconnect_new_epoch':True,'stale_epoch_denied':True,
            'scope':'loopback input request to decoded changed pixel; no physical display latency'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    config=json.load(sys.stdin)  # Credentials never appear in argv/artifacts.
    print(json.dumps(exercise(config)))


if __name__ == '__main__':
    main()
