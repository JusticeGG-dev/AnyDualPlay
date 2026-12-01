# SPDX-License-Identifier: Apache-2.0
"""Local trusted-workload supervisor. Each instance owns one X server and app."""
import os
from pathlib import Path
import secrets
import select
import signal
import subprocess
import sys
import time

from core.session_budget import Budget
from platforms.linux.slots import SLOTS

HERE = Path(__file__).resolve().parent


def wait_for(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(0.02)
    raise TimeoutError("condition was not met before deadline")


class Session:
    def __init__(self, identity, budgets, directory, probe, backend="xvfb", parent_environment=None, screen_size=(320,200), *, motion=False):
        if identity not in SLOTS:
            raise ValueError("only owned test workloads are allowed")
        if backend not in ("xvfb", "xephyr"):
            raise ValueError("unsupported display backend")
        if not isinstance(screen_size,tuple) or len(screen_size)!=2 or any(type(n) is not int for n in screen_size) or not (320<=screen_size[0]<=1920 and 200<=screen_size[1]<=1080):
            raise ValueError('unsupported bounded display size')
        self.screen_size=screen_size
        self.motion = motion
        self.backend = backend
        self.parent_environment = {"PATH": os.defpath, "LANG": "C"}
        if backend == "xephyr":
            parent = os.environ if parent_environment is None else parent_environment
            if not parent.get("DISPLAY"):
                raise ValueError("Xephyr requires an authorized parent X display")
            for key in ("DISPLAY", "XAUTHORITY"):
                if key in parent:
                    self.parent_environment[key] = parent[key]
        self.identity = identity
        self.budgets = budgets
        self.directory = Path(directory)
        self.probe = str(Path(probe).resolve())
        self.children = []
        self.state = "requested"
        self.reserved = False
        self.owns_directory = False
        self.env = {"PATH": os.defpath, "LANG": "C"}

    def spawn(self, args, memory=512, environment=None, **kwargs):
        p = subprocess.Popen([sys.executable, str(HERE / "limited_exec.py"),
                              str(memory), *args], env=self.env if environment is None else environment,
                             start_new_session=True, **kwargs)
        self.children.append(p)
        return p

    def start(self):
        if self.state != "requested":
            raise RuntimeError("session cannot be restarted")
        try:
            self.budgets.reserve(self.identity, Budget(1, 640, 0))
            self.reserved = True
            self.state = "reserved"
            self.directory.mkdir(mode=0o700)
            self.owns_directory = True
            auth = self.directory / "authority"
            auth.touch(mode=0o600)
            self.env["XAUTHORITY"] = str(auth.resolve())
            # Cookie passes via stdin and is never written to logs/artifacts.
            cookie = secrets.token_hex(16)
            subprocess.run(["xauth", "-f", str(auth), "source", "-"],
                           input=f"add :0 MIT-MAGIC-COOKIE-1 {cookie}\n",
                           text=True, check=True, capture_output=True, timeout=5)
            r, w = os.pipe()
            try:
                display_args = (["Xvfb", "-screen", "0", f"{self.screen_size[0]}x{self.screen_size[1]}x24"]
                                if self.backend == "xvfb" else ["Xephyr", "-screen", f"{self.screen_size[0]}x{self.screen_size[1]}"])
                self.server = self.spawn([*display_args, "-displayfd", str(w),
                                          "-nolisten", "tcp", "-extension", "GLX", "-auth", str(auth.resolve()), "-noreset"],
                                         environment=self.parent_environment if self.backend == "xephyr" else None,
                                         pass_fds=(w,), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                os.close(w)
                w = None
                if not select.select([r], [], [], 10)[0]:
                    raise TimeoutError("X server did not announce a display before the deadline")
                display = os.read(r, 32).decode().strip()
                if not display.isdigit():
                    raise RuntimeError(f"X server did not allocate a display (status {self.server.poll()})")
            finally:
                os.close(r)
                if w is not None:
                    os.close(w)
            self.env["DISPLAY"] = ":" + display
            subprocess.run(["xauth", "-f", str(auth), "source", "-"],
                           input=f"add {self.env['DISPLAY']} MIT-MAGIC-COOKIE-1 {cookie}\n",
                           text=True, check=True, capture_output=True, timeout=5)
            del cookie
            try:
                wait_for(self.display_ready, timeout=4)
            except TimeoutError as exc:
                raise TimeoutError("X server did not accept the allocated display's authorized connection") from exc
            self.log = self.directory / "events"
            with self.log.open("wb") as out:
                mode = "motion" if self.motion else "app"
                self.app = self.spawn([self.probe, mode, self.identity], memory=128,
                                      stdout=out, stderr=subprocess.DEVNULL)
            self.state = "running"
            try:
                wait_for(self.capture_ready)
            except TimeoutError as exc:
                raise TimeoutError("owned workload did not draw its readiness pixel") from exc
            return self
        except BaseException:
            self.stop()
            raise

    def display_ready(self):
        if self.server.poll() is not None:
            raise RuntimeError(f"X server exited before authenticated readiness ({self.server.returncode})")
        result = subprocess.run([self.probe, "ready"], env=self.env, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=2, check=False)
        if result.returncode not in (0, 2):
            raise RuntimeError(f"unexpected X11 readiness probe status {result.returncode}")
        return result.returncode == 0

    def capture_ready(self):
        if self.app.poll() is not None or self.server.poll() is not None:
            raise RuntimeError("workload or display exited during startup")
        path = self.directory / "ready.ppm"
        self.command("capture", str(path))
        # Probe's workload background pixel confirms map/draw, not just server readiness.
        color = bytes.fromhex("cc2244" if self.identity == "alpha" else "2255cc")
        return path.read_bytes()[15:18] == color

    def command(self, *args):
        if self.state != "running":
            raise RuntimeError("session is not authorized to route input/output")
        subprocess.run([self.probe, *args], env=self.env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)

    def events(self):
        return self.log.read_text().splitlines()

    def reap(self):
        if self.state == "running" and any(p.poll() is not None for p in self.children):
            self.stop()
            return True
        return False

    def stop(self):
        if self.state == "terminated":
            return  # Never signal a recycled process-group ID after successful teardown.
        self.state = "draining"
        for p in reversed(self.children):
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        for p in reversed(self.children):
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait(timeout=2)
        auth = self.directory / "authority"
        if self.owns_directory:
            auth.unlink(missing_ok=True)
        if self.reserved:
            self.budgets.release(self.identity)
            self.reserved = False
        self.state = "terminated"
