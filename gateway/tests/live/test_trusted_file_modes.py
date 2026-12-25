"""LIVE-P58 신뢰 파일의 소유자·모드·일반 파일 경계.

attacks18 T 묶음의 TF-4·TF-8·TF-9 검출 시험과 그 보조 함수를 옮겼다.
변이 러너의 live 집합은 tests/live 디렉터리이므로 이 파일이 그 수집에 들어간다.
"""
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

import pytest

from gateway.external_mcp import _check_trusted_file

from .test_generic_path_p0 import live_p


def _root_sticky_tmp() -> Path:
    tmp = Path("/tmp")
    meta = os.stat(tmp)
    if meta.st_uid != 0 or not meta.st_mode & stat.S_ISVTX or not meta.st_mode & 0o002:
        pytest.skip("/tmp 의 root 소유·끈끈이·기타 쓰기 조건이 이 호스트와 다르다(사용자 네임스페이스 등)")
    return tmp


def _accepts(path: Path) -> bool:
    try:
        _check_trusted_file(path)
    except ValueError:
        return False
    return True


@pytest.fixture
def private_tmp():
    """/tmp 아래 0700 개인 디렉터리. 끝나면 지운다."""
    _root_sticky_tmp()
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="tfmode-") as directory:
        yield Path(directory)


def _fake_stat(monkeypatch, target: Path, *, uid=None, mode=None):
    """target의 os.stat 결과에서 st_uid·st_mode만 바꾼다(다른 사용자·root 소유를 흉내 내는 모의)."""
    real_stat = os.stat

    def fake(path, *args, **kwargs):
        result = real_stat(path, *args, **kwargs)
        if os.fspath(path) == os.fspath(target):
            fields = list(result)
            if mode is not None:
                fields[0] = mode
            if uid is not None:
                fields[4] = uid
            return os.stat_result(fields)
        return result

    monkeypatch.setattr(os, "stat", fake)


@live_p("LIVE-P58")
def test_t_regular_file_required(private_tmp):
    """LIVE-P58, 변이 TF-9: FIFO와 디렉터리를 거부한다."""
    fifo = private_tmp / "peer.fifo"
    os.mkfifo(fifo, 0o600)
    sub = private_tmp / "sub"
    sub.mkdir(mode=0o700)
    assert not _accepts(fifo) and not _accepts(sub)


@pytest.mark.parametrize("which", ["file", "parent", "ancestor"])
@live_p("LIVE-P58")
def test_t_foreign_owner_rejected(private_tmp, monkeypatch, which):
    """LIVE-P58, 변이 TF-8: 파일·부모·조상 중 root와 실행 사용자 밖 소유를 거부한다(소유자 모의)."""
    mid = private_tmp / "mid"
    (mid / "sub").mkdir(parents=True, mode=0o700)
    script = mid / "sub" / "peer.py"
    script.write_text("")
    script.chmod(0o700)
    assert _accepts(script)
    _fake_stat(monkeypatch, {"file": script, "parent": script.parent, "ancestor": mid}[which], uid=4242)
    assert not _accepts(script)


@pytest.mark.parametrize("sticky,expected", [(False, False), (True, True)])
@live_p("LIVE-P58")
def test_t_root_world_writable_ancestor_needs_sticky(private_tmp, monkeypatch, sticky, expected):
    """LIVE-P58, 변이 TF-4: root 소유 0777 조상은 끈끈이 비트가 있을 때만 받아들인다(root 소유·모드 모의)."""
    mid = private_tmp / "mid"
    (mid / "sub").mkdir(parents=True, mode=0o700)
    script = mid / "sub" / "peer.py"
    script.write_text("")
    script.chmod(0o700)
    _fake_stat(monkeypatch, mid, uid=0, mode=stat.S_IFDIR | 0o777 | (stat.S_ISVTX if sticky else 0))
    assert _accepts(script) is expected
