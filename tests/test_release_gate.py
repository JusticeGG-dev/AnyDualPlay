# SPDX-License-Identifier: Apache-2.0
import copy
import json
from pathlib import Path
import unittest
from core.release_gate import evaluate


class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.ledger = json.loads(Path('docs/phase-2/gates.json').read_text())

    def test_release_preserves_every_pending_m001_physical_and_media_gate(self):
        self.assertEqual(self.ledger['m001_status'], 'partial')
        self.assertIs(self.ledger['phase_3_authorized'], True)
        authorization=json.loads((Path('docs/phase-2') / self.ledger['authorization_record']).read_text())
        self.assertIs(authorization['phase_3_authorized'], True)
        self.assertIs(authorization['phase_4_authorized'], False)
        self.assertEqual(authorization['missions'], [f'M{n:03}' for n in range(17,24)])
        self.assertEqual(set(self.ledger['features']['v0.1']), {
            'local_engine', 'physical_interactive_routes', 'gpu_hardware_enforcement',
            'physical_controller_ownership', 'physical_audio_and_sync',
            'end_to_end_video_measurements', 'game_save_integration',
        })
        self.assertEqual(set(self.ledger['features']['v0.1']), set(self.ledger['criteria']))
        for feature in self.ledger['features']:
            self.assertFalse(evaluate(self.ledger, feature)['accepted'])

    def test_software_evidence_cannot_accept_physical_features(self):
        ledger = copy.deepcopy(self.ledger)
        ledger['criteria']['local_engine'] = {'result': 'passed', 'evidence': 'owned Linux CI'}
        for feature in ('sessions','gpu','peripherals','audio','video','saves','v0.1'):
            self.assertFalse(evaluate(ledger, feature)['accepted'])

    def test_pass_requires_all_results_and_evidence_with_unknown_gate_rejected(self):
        ledger = copy.deepcopy(self.ledger)
        for item in ledger['criteria'].values():
            item.update(result='passed', evidence='test fixture only')
        self.assertTrue(evaluate(ledger, 'v0.1')['accepted'])
        ledger['criteria']['physical_audio_and_sync']['evidence'] = None
        self.assertFalse(evaluate(ledger, 'v0.1')['accepted'])
        with self.assertRaises(KeyError):
            evaluate(ledger, 'unknown')
