# SPDX-License-Identifier: Apache-2.0
"""Targeted startup, capture provenance and transport regressions."""
from contextlib import closing, contextmanager
from http.client import HTTPSConnection
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from platforms.linux.host.diagnostics import codec_inventory
from platforms.linux.poc.session import Session
from streaming.server import LabServer
from streaming.tls import make_certificate


class StartupTests(unittest.TestCase):
    def test_only_failed_x_connection_retries_while_owned_server_is_alive(self):
        session = Session('alpha', Mock(), '/unused', '/unused')
        session.server = Mock()
        session.server.poll.return_value = None
        with patch('platforms.linux.poc.session.subprocess.run') as probe:
            probe.side_effect = [subprocess.CompletedProcess([], 2), subprocess.CompletedProcess([], 0),
                                 subprocess.CompletedProcess([], 6)]
            self.assertFalse(session.display_ready())
            self.assertTrue(session.display_ready())
            with self.assertRaisesRegex(RuntimeError, 'unexpected X11'):
                session.display_ready()
        session.server.poll.return_value = 1
        with self.assertRaisesRegex(RuntimeError, 'exited'):
            session.display_ready()

    def test_lists_compiled_codec_candidates_without_claiming_support(self):
        with patch('platforms.linux.host.diagnostics.observed', side_effect=[
            'ffmpeg version example\n', ' V..... libx264 media\n A..... aac media\n',
            ' V..... h264 media\n A..... aac media\n', 'Hardware acceleration methods:\nvaapi\n',
        ]):
            result = codec_inventory('ffmpeg')
        self.assertEqual(result['encoders'], ['libx264', 'aac'])
        self.assertEqual(result['decoders'], ['h264', 'aac'])
        self.assertEqual(result['compiled_acceleration_methods'], ['vaapi'])


class StreamGuardTests(unittest.TestCase):
    def test_revocation_prevents_later_parts_and_completion_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            cert, key = make_certificate(Path(directory))
            grants = Mock()
            actions = 0

            def authorize(token, epoch, callback):
                nonlocal actions
                self.assertEqual((token, epoch), ('owned', 1))
                actions += 1
                if actions == 4:
                    raise PermissionError
                return callback({'access': 1})

            grants.action.side_effect = authorize
            capture = Mock()

            @contextmanager
            def segment(access, stopped):
                self.assertEqual(access, 1)
                yield iter([b'a' * 188, b'b' * 188])

            capture.open = segment
            with LabServer(('127.0.0.1', 0), cert, key, grants, Mock(), Mock(), live_h264=capture) as server:
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    context = ssl.create_default_context(cafile=str(cert))
                    with closing(HTTPSConnection('127.0.0.1', server.server_port, context=context, timeout=4)) as connection:
                        connection.request('GET', '/avstream-h264', headers={'Authorization': 'Bearer owned', 'X-Connection-Epoch': '1'})
                        body = connection.getresponse().read()
                    self.assertIn(b'a' * 188, body)
                    self.assertNotIn(b'b' * 188, body)
                    self.assertNotIn(b'--adp-frame--', body)
                finally:
                    server.shutdown()
                    thread.join(timeout=3)
                self.assertFalse(thread.is_alive())
