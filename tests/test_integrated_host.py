# SPDX-License-Identifier: Apache-2.0
"""Save validation and commit ordering regressions without a privileged host."""
import base64
import gzip
import unittest
from unittest.mock import Mock

from platforms.linux.host.freeciv_save import inspect_save
from platforms.linux.host.integrated import IntegratedHost


class IntegratedSaveTests(unittest.TestCase):
    def test_save_requires_native_sections_player_and_complete_compression(self):
        snapshot = gzip.compress(b'[savefile]\n[game]\nturn=2\n[map]\n[player0]\nname="adp_alice"\n')
        self.assertEqual(inspect_save(snapshot), {'turn': 2, 'owned_players': ['adp_alice']})
        for invalid in (snapshot[:-4], snapshot + snapshot, gzip.compress(b'[savefile]\nturn=2\n')):
            with self.subTest(invalid=invalid), self.assertRaises(RuntimeError):
                inspect_save(invalid)

    def test_worker_checksum_mismatch_preserves_last_committed_game_save(self):
        host = IntegratedHost.__new__(IntegratedHost)
        host.saves = Mock()
        host.command = Mock(return_value={'save': base64.b64encode(b'unexpected').decode(),
                                         'save_sha256': '0' * 64})
        with self.assertRaisesRegex(RuntimeError, 'checksum mismatch'):
            host.create_game_save(Mock(), '0', 'adp_alice')
        host.saves.write.assert_not_called()
