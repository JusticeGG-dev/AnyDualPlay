# SPDX-License-Identifier: Apache-2.0
"""Policy contract tests. Real cgroup and media checks run on Linux CI."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.session_budget import AdmissionError
from platforms.linux.host.safety import SafetyPressure, check_headroom
from platforms.linux.slots import MAX_LAB_SESSIONS, session_slots
from streaming.media import tone_frequency


class Phase5PolicyTests(unittest.TestCase):
    def test_slot_names_expand_without_aliases_or_unbounded_capacity(self):
        self.assertEqual(session_slots(2), ('alpha', 'beta'))
        self.assertEqual(len(set(session_slots(4))), 4)
        frequencies = sorted(map(tone_frequency, session_slots(MAX_LAB_SESSIONS)))
        self.assertTrue(all(right - left >= 70 for left, right in zip(frequencies, frequencies[1:])))
        for invalid in (0, 17, True, '4'):
            with self.assertRaises(ValueError):
                session_slots(invalid)

    def test_experimental_and_overheating_reject_without_changing_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            zone = root / 'thermal/thermal_zone0'
            pressure = root / 'pressure'
            pressure.mkdir()
            for name in ('io', 'memory'):
                (pressure / name).write_text('full avg10=0.00 avg60=0.00 avg300=0.00 total=0\n')
            with patch('platforms.linux.host.safety.THERMAL_ROOT', zone.parent), patch(
                'platforms.linux.host.safety.PRESSURE_ROOT', pressure
            ):
                with self.assertRaisesRegex(AdmissionError, 'requires verified'):
                    check_headroom(experimental=True)
                zone.mkdir(parents=True)
                (zone / 'type').write_text('cpu-thermal\n')
                (zone / 'temp').write_text('65000\n')
                (zone / 'trip_point_0_type').write_text('critical\n')
                (zone / 'trip_point_0_temp').write_text('95000\n')
                self.assertEqual(check_headroom(experimental=True)['cpu_thermal'][0]['trip_millic'], 95000)
                (pressure / 'io').write_text('full avg10=3.00 avg60=0.00 avg300=0.00 total=0\n')
                with self.assertRaises(SafetyPressure):
                    check_headroom()
                (zone / 'temp').write_text('85000\n')
                with self.assertRaisesRegex(AdmissionError, 'kernel trip point'):
                    check_headroom()
                self.assertEqual((zone / 'trip_point_0_temp').read_text(), '95000\n')
