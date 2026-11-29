# SPDX-License-Identifier: Apache-2.0
"""Read kernel safety telemetry without changing thermal or power controls."""
from pathlib import Path

from core.session_budget import AdmissionError

CPU_THERMAL_TYPES = {'x86_pkg_temp', 'cpu-thermal', 'cpu_thermal'}
THERMAL_ROOT = Path('/sys/class/thermal')
PRESSURE_ROOT = Path('/proc/pressure')


class SafetyPressure(AdmissionError):
    def __init__(self, message, telemetry):
        super().__init__(message)
        self.telemetry = telemetry


def thermal_readings():
    readings = []
    for zone in sorted(THERMAL_ROOT.glob('thermal_zone*')):
        try:
            kind = (zone / 'type').read_text().strip()
            if kind not in CPU_THERMAL_TYPES:
                continue
            temperature = int((zone / 'temp').read_text())
            limits = [int(path.with_name(path.name.replace('_type', '_temp')).read_text())
                      for path in zone.glob('trip_point_*_type')
                      if path.read_text().strip() in ('hot', 'critical')]
        except (OSError, ValueError):
            continue
        if 0 <= temperature <= 150_000 and limits and all(35_000 <= limit <= 150_000 for limit in limits):
            readings.append({'type': kind, 'temperature_millic': temperature, 'trip_millic': min(limits)})
    return readings


def full_pressure(resource):
    try:
        lines = (PRESSURE_ROOT / resource).read_text().splitlines()
        field = next(line.split()[1] for line in lines if line.startswith('full '))
        name, value = field.split('=', 1)
        result = float(value)
        if name == 'avg10' and 0 <= result <= 100:
            return result
    except (OSError, ValueError, StopIteration, IndexError):
        pass
    return None


def check_headroom(*, experimental=False):
    thermal = thermal_readings()
    pressure = {resource: full_pressure(resource) for resource in ('memory', 'io')}
    telemetry = {'cpu_thermal': thermal, 'host_full_avg10_percent': pressure}
    if any(reading['temperature_millic'] >= reading['trip_millic'] - 10_000 for reading in thermal):
        raise AdmissionError('CPU temperature is within 10 C of a kernel trip point')
    if any(value is not None and value >= 2.0 for value in pressure.values()):
        raise SafetyPressure('host memory or IO pressure exceeds admission threshold', telemetry)
    if experimental and (not thermal or None in pressure.values()):
        raise AdmissionError('Experimental requires verified CPU thermal and host pressure telemetry')
    return telemetry
