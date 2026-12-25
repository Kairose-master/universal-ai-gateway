"""C16 제안과 확인 봉투를 로컬 디렉터리에 둔다.

본문은 확인 봉투에 이미 있는 공개 필드와 서명 값이다. 키 원문과 서명 비밀 필드는 거부한다.
디렉터리 모드는 소유자 전용이고 상태 파일 모드는 소유자 읽기·쓰기다.
"""

from __future__ import annotations

import fcntl
import json
import os
import stat
from pathlib import Path
from uuid import uuid4

from .jcs import dumps

_STATE_NAME = "confirm-state.json"
_SECRET_FIELDS = frozenset({
    "private_key", "private_key_hex", "private_key_pem", "seed", "signing_key", "secret_key",
})


class ConfirmStoreError(ValueError):
    """확인 상태 파일을 읽거나 쓰지 못한다."""


def _reject_secret_fields(value: object, *, in_ir: bool = False) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if not in_ir and key in _SECRET_FIELDS:
                raise ConfirmStoreError("confirm snapshot contains a secret field")
            _reject_secret_fields(child, in_ir=in_ir or key == "ir")
    elif isinstance(value, list):
        for child in value:
            _reject_secret_fields(child, in_ir=in_ir)


class ConfirmStore:
    """한 디렉터리의 확인 스냅샷을 원자적으로 교체한다."""

    def __init__(self, directory: str | Path) -> None:
        self._directory = Path(directory)
        # 생성과 모드 고정을 기동 시점에 끝낸다. 파일이 없어도 빈 상태로 연다.
        fd = self._open_directory()
        os.close(fd)

    def _open_directory(self) -> int:
        path = self._directory
        if path.is_symlink():
            raise ConfirmStoreError("confirm state path must be a directory")
        try:
            path.mkdir(mode=0o700)
        except FileExistsError:
            pass
        except OSError as exc:
            raise ConfirmStoreError("confirm state path must be a directory") from exc
        try:
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except OSError as exc:
            raise ConfirmStoreError("confirm state path must be a directory") from exc
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
            os.close(fd)
            raise ConfirmStoreError("confirm state directory owner mismatch")
        os.fchmod(fd, 0o700)
        return fd

    def load(self) -> dict | None:
        """상태 파일이 없으면 None을 돌려준다."""
        directory = self._open_directory()
        try:
            fcntl.flock(directory, fcntl.LOCK_SH)
            return self._read(directory)
        finally:
            os.close(directory)

    def save(self, snapshot: dict) -> None:
        """스냅샷 전체를 임시 파일에 쓴 뒤 상태 파일 이름으로 바꾼다."""
        if not isinstance(snapshot, dict):
            raise ConfirmStoreError("confirm snapshot must be an object")
        _reject_secret_fields(snapshot)
        body = dumps(snapshot) + b"\n"
        directory = self._open_directory()
        try:
            fcntl.flock(directory, fcntl.LOCK_EX)
            self._replace(directory, body)
            os.fsync(directory)
        finally:
            os.close(directory)

    def _read(self, directory: int) -> dict | None:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        try:
            fd = os.open(_STATE_NAME, flags, dir_fd=directory)
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise ConfirmStoreError("confirm state file must be a regular file") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
                raise ConfirmStoreError("confirm state file must be a regular file")
            if stat.S_IMODE(info.st_mode) != 0o600:
                raise ConfirmStoreError("confirm state file mode must be owner read and write")
            chunks: list[bytes] = []
            while True:
                block = os.read(fd, 1024 * 1024)
                if not block:
                    break
                chunks.append(block)
        finally:
            os.close(fd)
        try:
            value = json.loads(b"".join(chunks))
        except json.JSONDecodeError as exc:
            raise ConfirmStoreError("confirm state file is not JSON") from exc
        if not isinstance(value, dict):
            raise ConfirmStoreError("confirm snapshot must be an object")
        return value

    def _replace(self, directory: int, body: bytes) -> None:
        temporary = ".confirm-" + uuid4().hex
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        fd = os.open(temporary, flags, 0o600, dir_fd=directory)
        try:
            os.fchmod(fd, 0o600)
            view = memoryview(body)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError("short confirm state write")
                view = view[written:]
            os.fsync(fd)
            os.replace(temporary, _STATE_NAME, src_dir_fd=directory, dst_dir_fd=directory)
        except Exception:
            try:
                os.unlink(temporary, dir_fd=directory)
            except FileNotFoundError:
                pass
            raise
        finally:
            os.close(fd)
