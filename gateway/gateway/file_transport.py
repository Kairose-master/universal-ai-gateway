"""Local storage for SHA-256-verified request bodies."""

import os
import stat
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from uuid import uuid4


class FileTransport:
    """Store request bytes under an existing directory."""

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        self._directory = Path(directory).absolute()

    @contextmanager
    def _parent(self, name: str | os.PathLike[str]):
        path = Path(name)
        if path.is_absolute() or not path.parts or ".." in path.parts:
            raise ValueError("expected a relative path within the transport directory")

        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        directory = os.open(self._directory, flags)
        try:
            # Resolve each component relative to the open directory without following links.
            for component in path.parts[:-1]:
                child = os.open(component, flags, dir_fd=directory)
                os.close(directory)
                directory = child
            yield directory, path.name
        finally:
            os.close(directory)

    @staticmethod
    def _verify(body: bytes, expected_hash: str) -> None:
        if sha256(body).hexdigest() != expected_hash:
            raise ValueError("request body SHA-256 mismatch")

    def write(self, name: str | os.PathLike[str], body: bytes, expected_hash: str) -> None:
        """Verify and atomically store a body using a lowercase SHA-256 hex digest."""
        self._verify(body, expected_hash)
        with self._parent(name) as (directory, target):
            try:
                mode = os.stat(target, dir_fd=directory, follow_symlinks=False).st_mode
            except FileNotFoundError:
                pass
            else:
                if not stat.S_ISREG(mode):
                    raise ValueError("transport target must be a regular file")

            temporary = f".file-transport-{uuid4().hex}"
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            fd = os.open(temporary, flags, 0o600, dir_fd=directory)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(body)
                os.replace(temporary, target, src_dir_fd=directory, dst_dir_fd=directory)
            finally:
                try:
                    os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass

    def read(self, name: str | os.PathLike[str], expected_hash: str) -> bytes:
        """Return the stored body after verifying its SHA-256 hex digest."""
        with self._parent(name) as (directory, target):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            fd = os.open(target, flags, dir_fd=directory)
            with os.fdopen(fd, "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError("transport target must be a regular file")
                body = stream.read()
        self._verify(body, expected_hash)
        return body
