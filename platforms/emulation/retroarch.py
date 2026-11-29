# SPDX-License-Identifier: Apache-2.0
"""Run an owned Game Boy probe through an allowlisted distro emulator core."""
from pathlib import Path
import subprocess
import sys

from core.hybrid import Workload
from platforms.emulation.game_boy_probe import build_rom
from platforms.linux.poc.session import wait_for
from streaming.backend import LocalX11Backend

CORES = {
    Workload.GAME_BOY_MGBA: 'mgba_libretro.so',
    Workload.GAME_BOY_GAMBATTE: 'gambatte_libretro.so',
}
CORE_DIRECTORY = Path('/usr/lib/x86_64-linux-gnu/libretro')
RETROARCH = Path('/usr/bin/retroarch')
XDOTOOL = Path('/usr/bin/xdotool')


class GameBoyBackend(LocalX11Backend):
    """Use owned X11, PulseAudio and child cleanup with actual emulated code."""
    def __init__(self, root, probe, audio, workload, variant):
        super().__init__(root, probe, max_sessions=1)
        self.audio = audio
        self.core = CORE_DIRECTORY / CORES[workload]
        self.rom = build_rom(variant)
        self.inputs = 0
        self.process = None
        if not all(path.is_file() for path in (self.core, RETROARCH, XDOTOOL)):
            raise RuntimeError('reviewed Ubuntu x86-64 emulator packages are required')

    def start(self, sid, budget):
        super().start(sid, budget)
        self.inputs = 0
        session = self.sessions[sid]
        rom = session.directory / 'route.gb'
        rom.write_bytes(self.rom)
        config = session.directory / 'retroarch.cfg'
        config.write_text(
            'video_driver = "sdl2"\nvideo_fullscreen = "true"\nvideo_threaded = "false"\n'
            'video_fullscreen_x = "320"\nvideo_fullscreen_y = "200"\n'
            'video_font_enable = "false"\nvideo_smooth = "false"\n'
            'video_gpu_screenshot = "false"\naudio_driver = "pulse"\naudio_enable = "true"\n'
            'pause_nonactive = "false"\n'
            'input_driver = "sdl2"\ninput_player1_a = "space"\nmenu_driver = "rgui"\n'
            'input_enable_hotkey = "nul"\ninput_menu_toggle = "nul"\n'
            'config_save_on_exit = "false"\ncheevos_enable = "false"\n'
            'load_dummy_on_core_shutdown = "false"\n'
        )
        env = {
            **self.audio.env, **session.env, 'HOME': str(session.directory),
            'XDG_CONFIG_HOME': str(session.directory), 'PULSE_SINK': session.identity,
            'SDL_RENDER_DRIVER': 'software', 'SDL_VIDEODRIVER': 'x11',
        }
        log_path = session.directory / 'emulator.log'
        with log_path.open('wb') as log:
            process = session.spawn([str(RETROARCH), '--verbose', '--config', str(config), '--libretro',
                                     str(self.core), str(rom)], memory=1536, cwd=session.directory,
                                    environment=env, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT)

        def diagnostic():
            with log_path.open('rb') as log:
                output = log.read(8192).decode(errors='replace')
            categories = ('[ERROR]', '[Audio]', '[SDL2]', '[Content]', 'Game Boy')
            retained = [line.replace(str(session.directory), '<private-lab>')
                        for line in output.splitlines() if any(key in line for key in categories)]
            return ' | '.join(retained[-10:])

        self.process = process
        try:
            self.focus(session, wait_for(lambda: self.visible_window(session), timeout=10))
            # A mapped window can precede guest execution. Wait for the guest's own
            # audio before publishing a pairable health endpoint.
            wait_for(lambda: any(self.audio.capture(session.identity)), timeout=6)
        except (TimeoutError, RuntimeError) as exc:
            raise RuntimeError(f'emulator did not reach readiness: {diagnostic()}') from exc

    def alive(self, sid):
        return self.process is not None and self.process.poll() is None and super().alive(sid)

    def visible_window(self, session):
        if self.process.poll() is not None:
            raise RuntimeError(f'emulator exited with status {self.process.returncode}')
        windows = subprocess.run([str(XDOTOOL), 'search', '--onlyvisible', '--pid', str(self.process.pid)],
                                 env=session.env, capture_output=True, text=True, timeout=2)
        return windows.stdout.splitlines()[-1] if windows.returncode == 0 and windows.stdout else None

    @staticmethod
    def focus(session, window):
        subprocess.run([str(XDOTOOL), 'windowfocus', window], env=session.env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)

    def input(self, sid):
        session = self.sessions[sid]
        try:
            window = wait_for(lambda: self.visible_window(session), timeout=2)
            self.focus(session, window)
            session.command('key-hold')
        except subprocess.CalledProcessError as exc:
            operation = 'focus' if exc.cmd[0] == str(XDOTOOL) else 'XTEST'
            print(f'Emulator input {operation} failed (status {exc.returncode}).', file=sys.stderr)
            raise
        self.inputs += 1
        return self.inputs
