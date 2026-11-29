# SPDX-License-Identifier: Apache-2.0
"""Names shared by the owned Linux display, service and audio experiments."""

MAX_LAB_SESSIONS = 16
SLOTS = ('alpha', 'beta', *(f'session-{index}' for index in range(3, MAX_LAB_SESSIONS + 1)))


def session_slots(count):
    if type(count) is not int or not 1 <= count <= MAX_LAB_SESSIONS:
        raise ValueError(f'session count must be between 1 and {MAX_LAB_SESSIONS}')
    return SLOTS[:count]
