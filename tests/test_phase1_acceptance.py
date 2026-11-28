# SPDX-License-Identifier: Apache-2.0
"""Preserve partial work and require explicit evidence of next-phase authorization."""
import copy
import json
from pathlib import Path
import unittest

LEDGER = Path('docs/phase-1/acceptance.json')


def validate(ledger):
    assert ledger['phase'] == 1 and type(ledger['phase_2_authorized']) is bool
    if ledger['phase_2_authorized']:
        record = json.loads((LEDGER.parent / ledger['authorization_record']).read_text())
        assert record['phase_2_authorized'] is True
        assert record.get('phase_3_authorized') is False
        assert record['missions'] == [f'M{n:03}' for n in range(7, 17)]
    assert [mission['id'] for mission in ledger['missions']] == [f'M{n:03}' for n in range(1, 7)]
    for mission in ledger['missions']:
        assert mission['status'] in ('complete', 'partial', 'blocked')
        assert mission['criteria']
        assert all(item['result'] in ('passed', 'pending', 'blocked') for item in mission['criteria'])
        all_passed = all(item['result'] == 'passed' for item in mission['criteria'])
        assert (mission['status'] == 'complete') == all_passed
        assert (LEDGER.parent / mission['report']).is_file()
        for item in mission['criteria']:
            assert (LEDGER.parent / item['evidence']).is_file()
    all_complete = all(mission['status'] == 'complete' for mission in ledger['missions'])
    assert (ledger['status'] == 'complete') == all_complete


class Phase1AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.ledger = json.loads(LEDGER.read_text())

    def test_evidence_routes_and_completion_gates(self):
        validate(self.ledger)

    def test_blocked_linux_cannot_be_marked_complete(self):
        ledger = copy.deepcopy(self.ledger)
        ledger['missions'][0]['status'] = 'complete'
        with self.assertRaises(AssertionError):
            validate(ledger)

    def test_phase2_cannot_be_silently_authorized(self):
        ledger = copy.deepcopy(self.ledger)
        ledger['phase_2_authorized'] = True
        ledger['authorization_record'] = '../phase-1/acceptance.json'
        with self.assertRaises(AssertionError):
            validate(ledger)
