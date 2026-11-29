# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import unittest
from unittest.mock import patch

from core.engine import UnsupportedCapability
from core.hybrid import HostSlot, HybridCoordinator, Workload
from core.session_budget import AdmissionError, Budget


class HybridCoordinatorTests(unittest.TestCase):
    def setUp(self):
        client_patch = patch('core.hybrid.Client')
        self.client_class = client_patch.start()
        self.addCleanup(client_patch.stop)
        self.client = self.client_class.return_value
        self.client.port = 9443
        self.coordinator = HybridCoordinator()
        self.slot = HostSlot('authorized-host', 'https://127.0.0.1:9443', Path('public.pem'),
                             Workload.GAME_BOY_MGBA, 'local-owner')
        self.coordinator.approve_slot(self.slot, 'owned-test-code')

    def test_declines_unsupported_routes_without_consuming_approved_slot(self):
        for requirements in ({'required': {'gpu-encoding'}}, {'budget': Budget(2, 640, 0)}):
            with self.assertRaises(UnsupportedCapability):
                self.coordinator.claim('local-owner', self.slot.workload, **requirements)
        with self.assertRaises(UnsupportedCapability):
            self.coordinator.claim('local-owner', Workload.PS5_NATIVE)
        with self.assertRaises(AdmissionError):
            self.coordinator.claim('unapproved-owner', self.slot.workload)
        pairing = self.coordinator.claim('local-owner', self.slot.workload, required={'software-video'})
        self.assertNotIn('owned-test-code', repr(pairing))
        self.assertEqual(pairing.client_settings()['code'], 'owned-test-code')
        self.client.pair.assert_not_called()
        with self.assertRaises(AdmissionError):
            self.coordinator.claim('local-owner', self.slot.workload)

    def test_failed_pairing_consumes_offer_and_cannot_be_registered_again(self):
        self.client.pair.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.coordinator.place('local-owner', self.slot.workload)
        with self.assertRaises(AdmissionError):
            self.coordinator.place('local-owner', self.slot.workload)
        with self.assertRaisesRegex(ValueError, 'already registered'):
            self.coordinator.approve_slot(self.slot, 'owned-test-code')
        self.client.pair.assert_called_once_with('owned-test-code')
