# SPDX-License-Identifier: Apache-2.0
"""Run distro-provided games on owned X displays and a private Freeciv match."""
import os
from pathlib import Path
import re
import socket
import subprocess
import time

from platforms.linux.poc.session import wait_for
from platforms.linux.poc.validate import ppm_to_png

GAMES = Path('/usr/games')


def user_environment(session):
    return {**session.env, 'HOME': str(session.directory), 'SDL_AUDIODRIVER': 'dummy',
            'GDK_BACKEND': 'x11', 'GSETTINGS_BACKEND': 'memory', 'NO_AT_BRIDGE': '1',
            'LP_NUM_THREADS': '1'}


def launch_games(engine, accesses):
    processes = []
    observations = []
    # Each game has its own installed shared data. Run one client per title.
    for index, access in enumerate(accesses[:2]):
        name = ('xbill', 'xmahjongg')[index]
        session = engine.backend.sessions[access.session_id]
        baseline = engine.frame(access)['payload']
        process = session.spawn([str(GAMES / name)], memory=256, cwd=session.directory,
                                environment=user_environment(session),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        processes.append(process)
        observation = {'game': name, 'session': session.identity, 'frame_changed': False}
        observations.append(observation)
        try:
            # Use the session capture directly so an optional game exit cannot invalidate its probe.
            frame = session.directory / 'game-observation.ppm'

            def rendered():
                session.command('capture', str(frame))
                return ppm_to_png(frame.read_bytes()) != baseline

            wait_for(lambda: process.poll() is not None or rendered(), timeout=8)
            observation['frame_changed'] = rendered()
        except (TimeoutError, RuntimeError, subprocess.SubprocessError):
            observation['observation_incomplete'] = True
    return observations, processes


def run_freeciv(sessions, root):
    port_socket = socket.socket()
    with port_socket:
        port_socket.bind(('127.0.0.1', 0))
        port = port_socket.getsockname()[1]
    log_path = root / 'freeciv-console'
    with log_path.open('wb') as log:
        server = subprocess.Popen(
            [str(GAMES / 'freeciv-server'), '--bind', '127.0.0.1', '--port', str(port),
             '--Announce', 'none', '--saves', str(root)],
            cwd=root, env={'PATH': os.defpath, 'HOME': str(root), 'LANG': 'C'},
            stdin=subprocess.PIPE, stdout=log, stderr=log, text=True,
        )
        try:
            def listener_ready():
                if server.poll() is not None:
                    raise RuntimeError('Freeciv server exited before listening')
                lines = subprocess.check_output(['ss', '-H', '-ltn', f'sport = :{port}'],
                                                text=True, timeout=3).splitlines()
                if any(line.split()[3] != f'127.0.0.1:{port}' for line in lines):
                    raise RuntimeError('Freeciv listener is outside numeric loopback')
                return bool(lines)

            wait_for(listener_ready, timeout=8)
            binary = next((GAMES / name for name in ('freeciv-gtk3.22', 'freeciv-gtk3')
                           if (GAMES / name).is_file()), None)
            if binary is None:
                raise RuntimeError('Freeciv GTK client is unavailable')
            players = ('adp_one', 'adp_two')
            clients = []
            for player, session in zip(players, sessions, strict=True):
                client_log = session.directory / 'freeciv-client.log'
                with client_log.open('wb') as details:
                    client = session.spawn(
                        [str(binary), '--autoconnect', '--server', '127.0.0.1', '--port', str(port),
                         '--Announce', 'none', '--name', player],
                        memory=1024, cwd=session.directory, environment=user_environment(session),
                        stdout=details, stderr=details,
                    )
                clients.append((client, client_log))

            def command(text):
                server.stdin.write(text + '\n')
                server.stdin.flush()

            def connections_established():
                for client, log in clients:
                    if client.poll() is None:
                        continue
                    contents = log.read_text(errors='replace').lower()[:4096]
                    categories = {'unknown option': 'command line', 'cannot open display': 'X11',
                                  'cannot allocate memory': 'memory', 'failed to allocate': 'memory',
                                  'could not open tileset': 'tileset', 'error while loading': 'dependency',
                                  'invalid announce': 'announcement'}
                    category = next((kind for key, kind in categories.items() if key in contents), 'unknown')
                    raise RuntimeError(f'Freeciv client exited with {client.returncode} before joining ({category})')
                command('list connections')
                data = log_path.read_text(errors='replace')[-16_384:]
                return all(re.search(rf'{player}[^\n]*command access level', data) for player in players)

            deadline = time.monotonic() + 15
            while not connections_established():
                if time.monotonic() >= deadline:
                    raise TimeoutError('two established Freeciv connections were not observed')
                time.sleep(0.25)
            command('start')
            wait_for(lambda: 'Starting game.' in log_path.read_text(errors='replace'), timeout=10)
            if any(client.poll() is not None for client, _ in clients):
                raise RuntimeError('a Freeciv client exited during the match transition')
            return {'game': 'Freeciv', 'sessions': [session.identity for session in sessions],
                    'listener': '127.0.0.1', 'established_players': 2, 'match_started': True}
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=3)
            server.stdin.close()
