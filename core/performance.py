# SPDX-License-Identifier: Apache-2.0
"""Conservative profiles for the owned Linux workload experiment."""
from dataclasses import dataclass
from enum import Enum

from core.session_budget import Budget


@dataclass(frozen=True)
class PerformanceSettings:
    budget: Budget
    cpu_weight: int


class Profile(Enum):
    ECO = PerformanceSettings(Budget(15, 192, 0), 60)
    BALANCED = PerformanceSettings(Budget(20, 256, 0), 100)
    PERFORMANCE = PerformanceSettings(Budget(40, 320, 0), 200)
    EXPERIMENTAL = PerformanceSettings(Budget(50, 384, 0), 200)


def apply_profile(engine, access, profile, *, experimental_opt_in=False):
    if not isinstance(profile, Profile):
        raise ValueError('unknown performance profile')
    experimental = profile is Profile.EXPERIMENTAL
    if experimental and experimental_opt_in is not True:
        raise PermissionError('Experimental requires explicit operator opt-in')
    settings = profile.value
    engine.reconfigure(access, settings.budget, cpu_weight=settings.cpu_weight, experimental=experimental)
