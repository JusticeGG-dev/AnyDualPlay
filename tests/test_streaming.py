# SPDX-License-Identifier: Apache-2.0
"""Protocol/permission regressions; media OS evidence lives in explicit Linux CI."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import ssl
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from core.engine import Access
from streaming.auth import Grants
from streaming.client import Client
from streaming.experiment import make_certificate
from streaming.server import LabServer


class GrantTests(unittest.TestCase):
    def setUp(self):
        self.now=10
        self.engine=Mock()
        self.engine.send_key.return_value=1
        self.grants=Grants(self.engine,lambda:self.now)
        self.a=Access('a','owner-a','local-a')
        self.b=Access('b','owner-b','local-b')

    def pair(self,access):
        token=self.grants.pair(self.grants.approve(access))
        epoch=self.grants.connect(token)['epoch']
        return token,epoch

    def test_one_use_expiry_replacement_and_owner_route(self):
        code=self.grants.approve(self.a)
        token=self.grants.pair(code)
        with self.assertRaises(PermissionError):self.grants.pair(code)
        epoch=self.grants.connect(token)['epoch']
        self.grants.key(token,epoch,1)
        self.engine.send_key.assert_called_once_with(self.a)
        other,_=self.pair(self.a)  # Fresh explicit operator approval revokes prior grant.
        with self.assertRaises(PermissionError):self.grants.connect(token)
        self.now+=301
        with self.assertRaises(PermissionError):self.grants.connect(other)
        code=self.grants.approve(self.a,ttl=1);self.now+=2
        with self.assertRaises(PermissionError):self.grants.pair(code)

    def test_epoch_sequence_replay_revocation_and_peer_survival(self):
        token,epoch=self.pair(self.a);peer,peer_epoch=self.pair(self.b)
        for sequence in (0,2,True,1.0,'1'):
            with self.assertRaises(PermissionError):self.grants.key(token,epoch,sequence)
        self.grants.key(token,epoch,1)
        with self.assertRaises(PermissionError):self.grants.key(token,epoch,1)
        new_epoch=self.grants.connect(token)['epoch']
        with self.assertRaises(PermissionError):self.grants.key(token,epoch,2)
        self.grants.key(token,new_epoch,1)
        self.grants.revoke(self.a.session_id)
        with self.assertRaises(PermissionError):self.grants.connect(token)
        self.assertEqual(self.grants.key(peer,peer_epoch,1),1)

    def test_inflight_operation_serializes_only_same_session_revocation(self):
        token, epoch = self.pair(self.a)
        peer, peer_epoch = self.pair(self.b)
        in_flight = threading.Event()
        unblock = threading.Event()

        def complete(_):
            in_flight.set()
            if not unblock.wait(5):
                raise TimeoutError('test did not release the in-flight operation')

        with ThreadPoolExecutor(max_workers=3) as workers:
            operation = workers.submit(self.grants.action, token, epoch, complete)
            try:
                self.assertTrue(in_flight.wait(2))
                revocation = workers.submit(self.grants.revoke, self.a.session_id)
                result = workers.submit(self.grants.key, peer, peer_epoch, 1)
                self.assertEqual(result.result(timeout=2), 1)
                self.assertFalse(revocation.done())
            finally:
                unblock.set()
            operation.result(timeout=2)
            revocation.result(timeout=2)
        with self.assertRaises(PermissionError):
            self.grants.key(token, epoch, 1)

    def test_server_auth_restart_requires_fresh_operator_pairing(self):
        token,epoch=self.pair(self.a)
        replacement=Grants(self.engine,lambda:self.now)
        with self.assertRaises(PermissionError):replacement.connect(token)
        fresh=replacement.pair(replacement.approve(self.a))
        self.assertEqual(replacement.connect(fresh)['epoch'],1)

    def test_public_listener_and_non_loopback_client_are_rejected(self):
        with self.assertRaises(ValueError):LabServer(('0.0.0.0',0),None,None,None,None,None)
        for url in ('http://127.0.0.1:3', 'https://example.com', 'https://localhost:3',
                    'https://127.0.0.1:3/?token=x', 'https://127.0.0.1',
                    'https://127.0.0.1:3/#part', 'https://@127.0.0.1:3'):
            with self.assertRaises(ValueError):Client(url,'unused')


class HTTPSPermissionTests(unittest.TestCase):
    def test_real_tls_requires_trust_pairing_and_fresh_epoch_without_media(self):
        engine=Mock();engine.send_key.return_value=1
        grants=Grants(engine);access=Access('session','owner','local-only')
        with tempfile.TemporaryDirectory() as directory:
            cert,key=make_certificate(Path(directory))
            server=LabServer(('127.0.0.1',0),cert,key,grants,Mock(),Mock())
            thread=threading.Thread(target=server.serve_forever);thread.start()
            try:
                client=Client('https://127.0.0.1:'+str(server.server_address[1]),cert)
                self.assertEqual(client.request('/info',authenticated=False)[0],200)
                self.assertEqual(client.tls_version,'TLSv1.3')
                self.assertEqual(client.request('/frame')[0],401)
                self.assertEqual(client.request('/pair',{'code':'wrong'})[0],401)
                self.assertEqual(client.request('/pair',{'code':'wrong','session':'peer'})[0],400)
                client.pair(grants.approve(access))
                self.assertEqual(client.key(),1)
                self.assertEqual(client.request('/input',{'sequence':1})[0],401)
                self.assertEqual(client.request('/revoke',{'session':'peer'})[0],400)
                self.assertEqual(client.request('/revoke',{})[0],200)
                self.assertEqual(client.request('/frame')[0],401)
                self.assertEqual(client.request('/connect',{})[0],401)
                bad=Client('https://127.0.0.1:'+str(server.server_address[1]),cert)
                bad.context=ssl.create_default_context()
                with self.assertRaises(ssl.SSLCertVerificationError):bad.request('/info',authenticated=False)
            finally:
                server.shutdown();server.server_close();thread.join(timeout=5)
            self.assertFalse(thread.is_alive())


class DecoderBoundsTests(unittest.TestCase):
    def test_untrusted_dimensions_and_envelope_rejected_before_native_decoder(self):
        from streaming.media import decode_jpeg
        for data in (b'', b'x'*262145, bytes.fromhex('ffd8ffc0001108ffffffff03011100021100031100'),
                     bytes.fromhex('ffd8ffda0008'), bytes.fromhex('ffd8ffe10000'),
                     bytes.fromhex('ffd8ffc000ff0800c80140')):
            with self.subTest(data_length=len(data)), patch('streaming.media.ffmpeg') as codec:
                with self.assertRaises(ValueError):decode_jpeg(data)
                codec.assert_not_called()

    def test_duplicate_frame_header_cannot_override_checked_dimensions(self):
        from streaming.media import decode_jpeg
        first=bytes.fromhex('ffd8ffc000110800c8014003011100021100031100')
        duplicate=bytes.fromhex('ffc0001108ffffffff03011100021100031100ffda000c03010002110311003f00')
        with patch('streaming.media.ffmpeg') as codec:
            with self.assertRaises(ValueError):decode_jpeg(first+duplicate)
            codec.assert_not_called()

    def test_fixed_metadata_only_admits_expected_raw_output_size(self):
        from streaming.media import decode_jpeg
        metadata=bytes.fromhex('ffd8ffc000110800c8014003011100021100031100ffda000c03010002110311003f00')
        with patch('streaming.media.ffmpeg',return_value=bytes(320*200*3)):
            self.assertEqual(len(decode_jpeg(metadata)),320*200*3)
        with patch('streaming.media.ffmpeg',return_value=b'wrong'):
            with self.assertRaises(ValueError):decode_jpeg(metadata)
