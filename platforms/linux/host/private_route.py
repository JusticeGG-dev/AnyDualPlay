# SPDX-License-Identifier: Apache-2.0
"""Disposable CI veth pair and a pinned OpenSSH local-forwarding route."""
from contextlib import ExitStack, suppress
import ipaddress
from pathlib import Path
import re
import secrets
import subprocess
from urllib.parse import urlparse

from platforms.linux.poc.session import wait_for

HOST = ipaddress.IPv4Address('192.0.2.1')
CLIENT = ipaddress.IPv4Address('192.0.2.2')
PORT = 2204
SSHD_CANDIDATES = (Path('/usr/sbin/sshd'), Path('/opt/anydualplay-phase7c-ssh/usr/sbin/sshd'))


def run(*args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=8, **kwargs)


def stop_process(process):
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=4)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=4)


class PrivateRoute:
    def __init__(self, root, client_user):
        if not re.fullmatch(r'[a-z_][a-z0-9_-]{0,30}', client_user):
            raise ValueError('unsupported scoped SSH account')
        self.client_user = client_user
        self.root = root / 'ssh'
        self.root.mkdir(mode=0o755)
        label = 'adp-' + secrets.token_hex(4)
        self.host = label + '-host'
        self.client = label + '-client'
        self.host_path = Path('/run/netns') / self.host
        self.client_prefix = ['ip', 'netns', 'exec', self.client]
        self.host_prefix = ['ip', 'netns', 'exec', self.host]
        self.cleanup = ExitStack()
        self.target_ports = set()
        self.next_port = 24440
        self.server = None

    def __enter__(self):
        try:
            for name in (self.host, self.client):
                run('ip', 'netns', 'add', name)
                self.cleanup.callback(run, 'ip', 'netns', 'delete', name)
                run('ip', '-n', name, 'link', 'set', 'lo', 'up')
            run('ip', 'link', 'add', 'adp-host', 'netns', self.host, 'type',
                'veth', 'peer', 'name', 'adp-client', 'netns', self.client)
            for name, interface, address in ((self.host, 'adp-host', HOST), (self.client, 'adp-client', CLIENT)):
                run('ip', '-n', name, 'address', 'add', f'{address}/30', 'dev', interface)
                run('ip', '-n', name, 'link', 'set', interface, 'up')
                if run('ip', '-n', name, 'route', 'show', 'default').stdout.strip():
                    raise RuntimeError('private namespace unexpectedly has a default route')
            return self
        except BaseException:
            self.cleanup.close()
            raise

    def __exit__(self, *exc):
        self.cleanup.close()
        if self.host_path.exists() or (Path('/run/netns') / self.client).exists():
            raise RuntimeError('private software network namespace was not reclaimed')

    def allow(self, endpoints):
        if self.server is not None or not endpoints:
            raise RuntimeError('private forward allowlist may be set only once')
        for endpoint in endpoints:
            url = urlparse(endpoint)
            if url.scheme != 'https' or url.hostname != '127.0.0.1' or not url.port:
                raise ValueError('SSH routes require existing TLS loopback endpoints')
            self.target_ports.add(url.port)
        key = self.root / 'host-key'
        client_key = self.root / 'client-key'
        for path in (key, client_key):
            run('ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(path))
        (self.root / 'known-hosts').write_text(f'[{HOST}]:{PORT} ' + key.with_suffix('.pub').read_text())
        config = self.root / 'sshd.conf'
        allowed = ' '.join(f'127.0.0.1:{port}' for port in sorted(self.target_ports))
        config.write_text('\n'.join((
            f'ListenAddress {HOST}', f'Port {PORT}', f'HostKey {key}',
            f'AuthorizedKeysFile {client_key.with_suffix(".pub")}', f'AllowUsers {self.client_user}',
            f'PidFile {self.root / "sshd.pid"}', f'PermitOpen {allowed}',
            'AuthenticationMethods publickey', 'PasswordAuthentication no',
            'KbdInteractiveAuthentication no', 'PermitRootLogin no', 'UsePAM yes',
            'AllowTcpForwarding local', 'GatewayPorts no', 'PermitTTY no',
            'X11Forwarding no', 'AllowAgentForwarding no', 'MaxSessions 0', 'LogLevel ERROR',
        )) + '\n')
        sshd = next((str(path) for path in SSHD_CANDIDATES if path.is_file()), None)
        if sshd is None:
            raise RuntimeError('OpenSSH server is missing on the disposable runner')
        run(sshd, '-t', '-f', str(config))
        ssh_log = (self.root / 'sshd.log').open('wb')
        self.cleanup.callback(ssh_log.close)
        self.server = subprocess.Popen([*self.host_prefix, sshd, '-D', '-e', '-f', str(config)],
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=ssh_log)
        self.cleanup.callback(stop_process, self.server)
        wait_for(lambda: self._listening(self.host_prefix, PORT, self.server), timeout=5)

    @staticmethod
    def _listening(prefix, port, process):
        if process.poll() is not None:
            raise RuntimeError(f'private SSH process exited with status {process.returncode}')
        sockets = run(*prefix, 'ss', '-Hln', 'sport', '=', f':{port}').stdout
        return bool(sockets.strip())

    def forward(self, endpoint):
        target = urlparse(endpoint).port
        if self.server is None or target not in self.target_ports:
            raise PermissionError('forward is outside the approved session endpoints')
        local = self.next_port
        self.next_port += 1
        tunnel_log = (self.root / f'forward-{local}.log').open('wb')
        self.cleanup.callback(tunnel_log.close)
        tunnel = subprocess.Popen([
            *self.client_prefix, 'ssh', '-F', '/dev/null', '-NT', '-p', str(PORT),
            '-o', 'BatchMode=yes', '-o', 'ExitOnForwardFailure=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'GlobalKnownHostsFile=/dev/null', '-o', f'UserKnownHostsFile={self.root / "known-hosts"}',
            '-o', 'IdentitiesOnly=yes', '-i', str(self.root / 'client-key'),
            '-L', f'127.0.0.1:{local}:127.0.0.1:{target}', f'{self.client_user}@{HOST}',
        ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=tunnel_log)
        self.cleanup.callback(stop_process, tunnel)
        try:
            wait_for(lambda: self._listening(self.client_prefix, local, tunnel), timeout=7)
        except (RuntimeError, TimeoutError) as exc:
            with suppress(OSError):
                detail = (self.root / f'forward-{local}.log').read_text(errors='replace')[-350:]
                # Return an error class, never ephemeral filenames or SSH material.
                for message in ('Permission denied', 'Connection refused', 'Host key verification failed'):
                    if message in detail:
                        raise RuntimeError(f'private SSH forward failed: {message}') from exc
            raise
        return f'https://127.0.0.1:{local}'

    def verify_certificate_separation(self, local_url, wrong_certificate):
        script = """
import ssl, sys, urllib.error, urllib.request
context = ssl.create_default_context(cafile=sys.argv[2])
try:
    urllib.request.urlopen(sys.argv[1] + '/info', context=context, timeout=4)
except urllib.error.URLError as error:
    if isinstance(error.reason, ssl.SSLCertVerificationError):
        sys.exit(0)
    raise
raise SystemExit('wrong session certificate was accepted')
"""
        run(*self.client_prefix, 'python3', '-c', script, local_url, str(wrong_certificate))
