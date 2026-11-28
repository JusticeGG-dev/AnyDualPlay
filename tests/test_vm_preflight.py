# SPDX-License-Identifier: Apache-2.0
import unittest
from tools.m001b_vm_preflight import assess, GIB
from platforms.linux.poc.validate import ppm_to_png


class VMPreflightTests(unittest.TestCase):
    def test_pressure_or_unknown_memory_blocks_trial_without_side_effects(self):
        for pressure in (None, 0, 2, 4):
            result = assess(pressure, 16 * GIB, 30 * GIB, True)
            self.assertFalse(result['eligible_for_bounded_trial'])
            self.assertEqual(result['actions_performed'], [])
            self.assertFalse(result['guest_created'])

    def test_normal_host_gets_only_scoped_limits_and_isolation(self):
        result = assess(1, 16 * GIB, 30 * GIB, True)
        self.assertTrue(result['eligible_for_bounded_trial'])
        args = result['proposed_create_arguments']
        self.assertIn('--isolated', args)
        self.assertIn('--isolate-network', args)
        self.assertNotIn('--forward-ssh-agent', args)
        self.assertNotIn('--mount', args)
        self.assertEqual(result['proposed_limits'], {'cpu_cores': 1, 'memory_mib': 1536, 'disk_gib': 3})

    def test_disk_and_memory_headroom_fail_closed(self):
        result = assess(1, 4 * GIB, 2 * GIB, True)
        self.assertFalse(result['eligible_for_bounded_trial'])
        self.assertEqual(len(result['blockers']), 2)

    def test_owned_frame_export_rejects_unexpected_dimensions(self):
        with self.assertRaises(ValueError):
            ppm_to_png(b'P6\n1 1\n255\n123')
