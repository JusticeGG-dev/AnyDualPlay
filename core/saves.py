# SPDX-License-Identifier: Apache-2.0
"""Atomic bounded local save slots; no cloud sync or game-format integration."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import stat
import threading


class SaveStore:
    """Trusted local service storage, separated by authenticated engine owner.

    Private directories and dir-relative no-follow opens protect file selection.
    This is not protection against another process running as the service UID.
    Fixed slot count and payload size bound disk use per owner.
    """
    def __init__(self, engine, root):
        self.engine = engine
        self.root = Path(root)
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self._validate_directory(self.root)

    @staticmethod
    def _validate_directory(path):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise PermissionError('save directory must be private and owned by service')

    def _open_owner(self, access, slot):
        self.engine.authorize(access)
        if not isinstance(slot, str) or not re.fullmatch(r'[0-7]', slot):
            raise ValueError('only slots 0..7 are supported')
        root_fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        name = hashlib.sha256(access.owner.encode()).hexdigest()
        try:
            try:
                os.mkdir(name, mode=0o700, dir_fd=root_fd)
            except FileExistsError:
                pass
            owner_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd)
        finally:
            os.close(root_fd)
        info = os.fstat(owner_fd)
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            os.close(owner_fd)
            raise PermissionError('owner save directory is not private')
        return owner_fd

    def write(self, access, slot, payload):
        if not isinstance(payload, bytes) or len(payload) > 1024 * 1024:
            raise ValueError('save must contain at most 1 MiB')
        # Hold engine lock so revocation cannot race a filesystem mutation.
        with self.engine.lock, self.lock:
            fd = self._open_owner(access, slot)
            temporary = '.pending-' + secrets.token_hex(16)
            try:
                out = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
                with os.fdopen(out, 'wb') as stream:
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, slot, src_dir_fd=fd, dst_dir_fd=fd)
                os.fsync(fd)
            finally:
                try:
                    os.unlink(temporary, dir_fd=fd)
                except FileNotFoundError:
                    pass
                os.close(fd)
        return hashlib.sha256(payload).hexdigest()

    def read(self, access, slot):
        with self.engine.lock, self.lock:
            fd = self._open_owner(access, slot)
            try:
                source = os.open(slot, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
                with os.fdopen(source, 'rb') as stream:
                    info = os.fstat(stream.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 * 1024:
                        raise ValueError('invalid save object')
                    data = stream.read(1024 * 1024 + 1)
                    if len(data) > 1024 * 1024:
                        raise ValueError('save exceeds size limit')
                    return data
            finally:
                os.close(fd)
