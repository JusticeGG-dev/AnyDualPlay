# SPDX-License-Identifier: Apache-2.0
"""Bounded loopback-only HTTPS lab adapter. Not an Internet-facing service."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import OrderedDict
import hashlib
import json
import secrets
import ssl
import threading
import time

from streaming.media import encode_jpeg


class LabServer(ThreadingHTTPServer):
    daemon_threads = False
    request_queue_size = 8
    allow_reuse_address = False

    def __init__(self, address, cert, key, grants, backend, audio, *, video_frames=10, fps=10, audio_every=1, cache_capacity=2, fixed_delay=False, live_h264=None):
        if address[0] != '127.0.0.1':
            raise ValueError('only numeric IPv4 loopback is permitted')
        if type(video_frames) is not int or not 1 <= video_frames <= 120 or fps not in (10,30) or audio_every not in (1,3):
            raise ValueError('unsupported bounded lab stream profile')
        if type(cache_capacity) is not int or not 1 <= cache_capacity <= 16:
            raise ValueError('invalid JPEG cache capacity')
        self.video_frames, self.fps, self.audio_every = video_frames, fps, audio_every
        self.fixed_delay = fixed_delay
        self.live_h264 = live_h264
        self.grants, self.backend, self.audio = grants, backend, audio
        self.instance = secrets.token_hex(16)
        self.slots = threading.BoundedSemaphore(8)
        self.closed = threading.Event()
        self.cache_enabled = True
        self.jpeg_cache = OrderedDict()
        self.cache_lock = threading.Lock()
        self.cache_capacity = cache_capacity
        self.cache_hits = 0
        self.encodes = 0
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_3
        self.tls.load_cert_chain(cert, key)
        super().__init__(address, Handler)

    def image(self, access):
        png = self.grants.engine.frame(access)['payload']
        digest = hashlib.sha256(png).digest()
        with self.cache_lock:
            cached = self.jpeg_cache.get(access.session_id)
            if self.cache_enabled and cached and cached[0] == digest:
                self.jpeg_cache.move_to_end(access.session_id)
                self.cache_hits += 1
                return cached[1]
        jpeg = encode_jpeg(png)
        with self.cache_lock:
            self.encodes += 1
            self.jpeg_cache[access.session_id] = (digest, jpeg)
            self.jpeg_cache.move_to_end(access.session_id)
            if len(self.jpeg_cache) > self.cache_capacity:
                self.jpeg_cache.popitem(last=False)
        return jpeg

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            request.settimeout(5)
            try:
                tls_request = self.tls.wrap_socket(request, server_side=True)
            except OSError:
                self.shutdown_request(request)
                return
            super().process_request_thread(tls_request, client_address)
        finally:
            self.slots.release()

    def server_close(self):
        self.closed.set()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server_version = 'AnyDualPlay-Lab/0'
    sys_version = ''

    def log_message(self, *args):
        pass  # Do not log paths, tokens, codes or request bodies.

    def send(self, status, data, kind='application/json'):
        payload = json.dumps(data).encode() if kind == 'application/json' else data
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(payload)

    def start_multipart(self):
        self.send_response(200)
        self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=adp-frame')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()

    def part(self, kind, data):
        self.wfile.write(b'--adp-frame\r\nContent-Type: ' + kind +
                         b'\r\nContent-Length: ' + str(len(data)).encode() +
                         b'\r\n\r\n' + data + b'\r\n')

    def credentials(self):
        value = self.headers.get('Authorization', '')
        if not value.startswith('Bearer ') or len(value) > 140:
            raise PermissionError('authentication required')
        epoch = self.headers.get('X-Connection-Epoch','0')
        if not epoch.isascii() or not epoch.isdigit() or len(epoch) > 9:
            raise PermissionError('invalid epoch')
        return value[7:], int(epoch)

    def body(self):
        lengths = self.headers.get_all('Content-Length', [])
        if self.headers.get('Transfer-Encoding') or len(lengths) != 1:
            raise ValueError('bounded content length required')
        if not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 4:
            raise ValueError('invalid length')
        size = int(lengths[0])
        if size > 1024 or self.headers.get('Content-Type') != 'application/json':
            raise ValueError('invalid JSON envelope')
        data = json.loads(self.rfile.read(size))
        if not isinstance(data, dict):
            raise ValueError('object required')
        return data

    def do_GET(self):
        self.handle_api(False)

    def do_POST(self):
        self.handle_api(True)

    def handle_api(self, post):
        streaming = False
        try:
            if not post and self.path == '/info':
                return self.send(200, {'protocol':'adp-loopback-lab-1','instance':self.server.instance})
            if post and self.path == '/pair':
                data = self.body()
                if set(data) != {'code'}:
                    raise ValueError('pair accepts only an approved one-use code')
                return self.send(200, {'token':self.server.grants.pair(data['code'])})
            token, epoch = self.credentials()
            if post and self.path == '/connect':
                if self.body():
                    raise ValueError('connect takes no selectors')
                return self.send(200, self.server.grants.connect(token))
            if post and self.path == '/revoke':
                if self.body():raise ValueError('revoke takes no selectors')
                self.server.grants.action(token,epoch,lambda grant:self.server.grants.revoke(grant['access'].session_id))
                return self.send(200, {'revoked':True})
            if post and self.path == '/input':
                data = self.body()
                if set(data) != {'sequence'}:
                    raise ValueError('only sequenced Space input is implemented')
                count = self.server.grants.key(token,epoch,data['sequence'])
                return self.send(200, {'events':count})
            if not post and self.path in ('/frame','/audio'):
                access = self.server.grants.action(token, epoch, lambda grant: grant['access'])
                if self.path == '/frame':
                    data, kind = self.server.image(access), 'image/jpeg'
                else:
                    sink = self.server.backend.sessions[access.session_id].identity
                    data, kind = self.server.audio.capture(sink), 'audio/pcm'
                return self.server.grants.action(token, epoch, lambda grant: self.send(200, data, kind))
            if not post and self.path == '/avstream-h264' and self.server.live_h264 is not None:
                access = self.server.grants.action(token, epoch, lambda grant: grant['access'])
                with self.server.live_h264.open(access, self.server.closed) as chunks:
                    streaming = True
                    self.server.grants.action(token, epoch, lambda grant: self.start_multipart())
                    for chunk in chunks:
                        self.server.grants.action(token, epoch, lambda grant: self.part(b'video/mp2t', chunk))
                    if not self.server.closed.is_set():
                        self.server.grants.action(token, epoch, lambda grant: self.wfile.write(b'--adp-frame--\r\n'))
                return
            if not post and self.path in ('/stream','/avstream'):
                access = self.server.grants.action(token, epoch, lambda grant: grant['access'])
                self.start_multipart()
                streaming = True
                start = time.monotonic()
                interval = 1 / self.server.fps
                for frame_index in range(self.server.video_frames):
                    if self.server.closed.is_set():
                        return
                    jpeg = self.server.image(access)
                    pcm = None
                    if self.path == '/avstream' and frame_index % self.server.audio_every == 0:
                        sink = self.server.backend.sessions[access.session_id].identity
                        pcm = self.server.audio.capture(sink)

                    def packet(grant):
                        self.part(b'image/jpeg', jpeg)
                        if pcm is not None:
                            self.part(b'audio/pcm', pcm)
                        self.wfile.flush()
                    self.server.grants.action(token,epoch,packet)
                    delay = interval if self.server.fixed_delay else start + (frame_index + 1) * interval - time.monotonic()
                    if self.server.closed.wait(max(0, delay)):
                        return
                self.server.grants.action(token, epoch, lambda _grant: self.wfile.write(b'--adp-frame--\r\n'))
                return
            self.send(404, {'error':'unsupported endpoint'})
        except PermissionError:
            if not streaming:
                self.send(401, {'error':'access denied'})
        except (ValueError, KeyError, TypeError, UnicodeError):
            if not streaming:
                self.send(400, {'error':'invalid request'})
        except (BrokenPipeError, ConnectionError, TimeoutError):
            pass
        except Exception:
            if not streaming:
                self.send(503, {'error':'lab operation unavailable'})
