# SPDX-License-Identifier: Apache-2.0
"""Real X11 headless integration tests; opt-in, never simulated on macOS."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from core.session_budget import AdmissionError, Budget, SessionBudgets
from platforms.linux.poc.session import Session, wait_for
from platforms.linux.poc.validate import validate_routes

ENABLED = os.environ.get("ANYDUALPLAY_LINUX_POC") == "1"


@unittest.skipUnless(ENABLED, "Linux/Xvfb integration requires explicit opt-in")
class LinuxProofOfConcept(unittest.TestCase):
    def setUp(self):
        self.assertEqual(platform.system(), "Linux")
        for tool in ("Xvfb", "xauth", "cc"):
            self.assertIsNotNone(shutil.which(tool), tool)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.probe = self.root / "probe"
        subprocess.run(["cc", "-Wall", "-Wextra", "-Werror", "-O2",
                        "platforms/linux/poc/probe.c", "-o", str(self.probe),
                        "-lX11", "-lXtst"], check=True)
        self.budgets = SessionBudgets(Budget(2, 1280, 0))
        self.sessions = []

    def start(self, name):
        s = Session(name, self.budgets, self.root / name, self.probe)
        self.sessions.append(s)
        self.addCleanup(s.stop)
        return s.start()

    def frame(self, s, name):
        path = self.root / name
        s.command("capture", str(path))
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def key(self, s, count):
        s.command("key")
        wait_for(lambda: len(s.events()) == count)
        # XSync in workload follows event log flush; capture waits for expected change below.

    def test_two_displays_routes_and_lifecycle(self):
        a, b = self.start("alpha"), self.start("beta")
        self.assertNotEqual(a.env["DISPLAY"], b.env["DISPLAY"])
        self.assertNotEqual(a.app.pid, b.app.pid)
        self.assertEqual(os.getpgid(a.app.pid), a.app.pid)
        self.assertNotEqual(os.getpgid(a.app.pid), os.getpgid(b.app.pid))
        limits = Path(f"/proc/{a.app.pid}/limits").read_text()
        self.assertIn("134217728", limits)
        self.assertIn("Max cpu time", limits)
        # Admission failure must not release an existing reservation.
        duplicate = Session("alpha", self.budgets, a.directory, self.probe)
        with self.assertRaises(AdmissionError):
            duplicate.start()
        self.assertEqual(len(self.budgets.snapshot()), 2)
        self.assertTrue(Path(a.env["XAUTHORITY"]).exists())
        with self.assertRaises(AdmissionError):
            self.budgets.reserve("third", Budget(1, 640, 0))
        # Cross-cookie and unauthenticated access must be rejected by the actual X server.
        for authority in (b.env["XAUTHORITY"], str(self.root / "absent")):
            result = subprocess.run([str(self.probe), "key"],
                                    env={**a.env, "XAUTHORITY": authority},
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
        trials = []
        for n in range(1, 11):
            for target, other in ((a, b), (b, a)):
                before = self.frame(target, "before.ppm")
                unchanged = self.frame(other, "other.ppm")
                self.key(target, n)
                wait_for(lambda: self.frame(target, "after.ppm") != before)
                self.assertEqual(self.frame(other, "other-after.ppm"), unchanged)
                expected_other = n - 1 if target is a else n
                self.assertEqual(len(other.events()), expected_other)
                self.assertEqual(target.events()[-1], f"{target.identity} {n}")
                trials.append({"target": target.identity, "sequence": n,
                               "other_events": expected_other, "other_frame_unchanged": True})
        # Disconnect the transient input helper; b remains usable. Crash a and reap it.
        os.kill(a.app.pid, signal.SIGKILL)
        wait_for(a.reap)
        self.assertEqual(a.state, "terminated")
        self.assertTrue(all(p.poll() is not None for p in a.children))
        self.assertNotIn("alpha", self.budgets.snapshot())
        self.key(b, 11)
        with self.assertRaises(RuntimeError):
            a.command("key")
        # Reservation can be reused after crash, with a fresh auth file/directory.
        recovered = Session("alpha", self.budgets, self.root / "recovered", self.probe)
        self.addCleanup(recovered.stop)
        recovered.start()
        self.key(recovered, 1)
        os.kill(recovered.server.pid, signal.SIGKILL)
        wait_for(recovered.reap)
        self.assertTrue(all(p.poll() is not None for p in recovered.children))
        self.key(b, 12)
        revoked = Session("alpha", self.budgets, self.root / "revoked", self.probe)
        self.addCleanup(revoked.stop)
        revoked.start()
        revoked.stop()
        self.key(b, 13)
        b.stop()  # local revocation: routing disabled, processes reaped, cookie removed
        b.stop()  # idempotent
        with self.assertRaises(RuntimeError):
            b.command("key")
        self.assertEqual(dict(self.budgets.snapshot()), {})
        self.assertTrue(all(p.poll() is not None for p in b.children))
        self.assertFalse(Path(b.env["XAUTHORITY"]).exists())
        output = Path(os.environ.get("ANYDUALPLAY_EVIDENCE", "work/linux-poc-evidence"))
        output.mkdir(parents=True, exist_ok=True)
        # Capture only owned test pixels/logs; authority files never leave temporary storage.
        for s in (a, b):
            shutil.copyfile(s.directory / "ready.ppm", output / f"{s.identity}.ppm")
        (output / "result.json").write_text(json.dumps({
            "validation": "real-X11-headless", "physical_graphical_validation": False,
            "os": platform.system(), "kernel": platform.release(),
            "machine": platform.machine(), "python": platform.python_version(),
            "trials": trials, "cross_cookie_rejected": True,
            "crash_recovery": True, "all_children_reaped": True,
            "reservations_after_teardown": {}, "rlimit_app_as_bytes": 134217728,
            "latency_ms": None, "audio": None, "gpu": None,
        }, indent=2) + "\n")

    def test_partial_startup_rolls_back(self):
        s = Session("alpha", self.budgets, self.root / "failed", "/nonexistent/probe")
        self.addCleanup(s.stop)
        with self.assertRaises((RuntimeError, FileNotFoundError)):
            s.start()
        self.assertEqual(dict(self.budgets.snapshot()), {})
        self.assertTrue(all(p.poll() is not None for p in s.children))
        self.assertFalse((s.directory / "authority").exists())

    def test_address_space_limit_is_enforced(self):
        # An actual excessive allocation must fail in the bounded child process.
        result = subprocess.run([
            __import__("sys").executable, "platforms/linux/poc/limited_exec.py", "64",
            __import__("sys").executable, "-c",
            "try:\n bytearray(256 * 1024**2)\nexcept MemoryError:\n raise SystemExit(42)"],
            capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 42, result.stderr.decode())

    def test_executable_route_observer_collects_real_frames_and_cleanup(self):
        output = self.root / 'observer'
        result = validate_routes(output)
        self.assertEqual(result['result'], 'passed-local-routes-only')
        self.assertEqual(len(result['trials']), 20)
        self.assertTrue(result['all_children_reaped'])
        self.assertEqual(result['reservations_after'], {})
        self.assertFalse(result['physical_device_ownership_validated'])
        for name in ('alpha-initial.png', 'alpha-final.png', 'beta-initial.png', 'beta-final.png'):
            self.assertTrue((output / name).read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
        with self.assertRaises(FileExistsError):
            validate_routes(output)  # Evidence is never overwritten.

    def test_nested_desktop_backend_on_headless_parent_stays_explicitly_headless(self):
        self.assertIsNotNone(shutil.which('Xephyr'), 'nested experiment needs Xephyr')
        parent = Session('alpha', SessionBudgets(Budget(1, 640, 0)), self.root / 'parent', self.probe)
        self.addCleanup(parent.stop)
        parent.start()
        with patch.dict(os.environ, {'DISPLAY': parent.env['DISPLAY'], 'XAUTHORITY': parent.env['XAUTHORITY']}):
            result = validate_routes(self.root / 'nested-observer', backend='xephyr')
        self.assertEqual(result['result'], 'passed-local-routes-only')
        self.assertEqual(result['parent_display_observation'], 'not-confirmed')
        self.assertFalse(result['physical_device_ownership_validated'])
        self.assertEqual(len(result['trials']), 20)
