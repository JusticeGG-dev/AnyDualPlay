# SPDX-License-Identifier: Apache-2.0
"""Validate the proposed access matrix; this does not prove live Discord settings."""
import copy
import json
from pathlib import Path
import unittest

BLUEPRINT = Path('community/discord-blueprint.json')


def validate(plan):
    assert plan['status'] == 'approved-baseline'
    assert plan['target'] is None
    assert not any(plan[key] for key in ('create_invites', 'publish_discovery', 'install_bots', 'assign_new_people'))
    forbidden = {'ADMINISTRATOR', 'MANAGE_GUILD', 'MANAGE_ROLES', 'MANAGE_WEBHOOKS',
                 'MENTION_EVERYONE', 'CREATE_INSTANT_INVITE'}
    for role in plan['roles'].values():
        assert not forbidden.intersection(role['permissions'])
    categories = {category['name']: category for category in plan['categories']}
    names = [channel['name'] for channel in plan['channels']]
    assert len(names) == len(set(names))
    for channel in plan['channels']:
        assert channel['category'] in categories
        assert set(channel['staff_send']).issubset(plan['roles'])
        if categories[channel['category']]['private']:
            assert not channel['public_read'] and not channel['public_send'] and not channel['default']
        if channel['name'] in ('welcome', 'rules', 'announcements'):
            assert channel['public_read'] and not channel['public_send']
    defaults = [channel for channel in plan['channels'] if channel['default']]
    assert len(defaults) >= 7
    assert sum(channel['public_read'] and channel['public_send'] for channel in defaults) >= 5


class DiscordBlueprintTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(BLUEPRINT.read_text())

    def test_proposed_permissions_and_onboarding_constraints(self):
        validate(self.plan)

    def test_private_channel_exposure_is_detected(self):
        plan = copy.deepcopy(self.plan)
        plan['channels'][-1]['public_read'] = True
        with self.assertRaises(AssertionError):
            validate(plan)

    def test_admin_or_invite_scope_expansion_is_detected(self):
        plan = copy.deepcopy(self.plan)
        plan['roles']['member']['permissions'].append('ADMINISTRATOR')
        with self.assertRaises(AssertionError):
            validate(plan)

    def test_duplicate_channel_names_are_detected(self):
        plan = copy.deepcopy(self.plan)
        plan['channels'][1]['name'] = plan['channels'][0]['name']
        with self.assertRaises(AssertionError):
            validate(plan)

    def test_recorded_live_readback_matches_baseline(self):
        # This checks consistency of retained observations, not live Discord itself.
        record = json.loads(Path('community/live-verification.json').read_text())['checks']
        self.assertEqual(set(record['categories']), {item['name'] for item in self.plan['categories']})
        self.assertEqual(record['channel_count'], len(self.plan['channels']))
        self.assertEqual(set(record['roles_including_builtin']), set(self.plan['roles']))
        self.assertTrue(record['everyone_staff_hidden'])
        self.assertTrue(record['maintainer_moderation_hidden'])
        self.assertTrue(record['moderator_log_visible'])
        self.assertTrue(record['no_active_invites'] and record['no_apps'] and record['no_webhooks'])
        self.assertEqual(set(record['created_role_member_counts'].values()), {0})
