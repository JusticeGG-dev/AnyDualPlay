# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import unittest

class Phase4ScopeTests(unittest.TestCase):
    def test_current_authorization_preserves_prior_gates_and_stops_before_phase5(self):
        previous=json.loads(Path('docs/phase-3/acceptance.json').read_text())
        self.assertTrue(previous['phase_4_authorized'])
        auth=json.loads((Path('docs/phase-3')/previous['authorization_record']).read_text())
        self.assertTrue(auth['phase_4_authorized']);self.assertFalse(auth['phase_5_authorized'])
        self.assertEqual(auth['missions'],[f'M{n:03}' for n in range(24,33)])
        phase1=json.loads(Path('docs/phase-1/acceptance.json').read_text())
        self.assertEqual(phase1['missions'][0]['status'],'partial')
        self.assertEqual({c['id'] for c in phase1['missions'][0]['criteria']},
                         {'headless_routes','host_limits_recovery','physical_interactive_routes','media_and_measurement_gate'})
        self.assertFalse(all(c['result']=='passed' for c in phase1['missions'][0]['criteria']))
