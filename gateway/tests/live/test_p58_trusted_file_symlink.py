"""LIVE-P58: 외부 MCP 신뢰 파일 검사의 심볼릭 링크 처리.

변이 재측정(r14 V-M1 수정 뒤)의 TF-1(끈끈이 예외의 strict 조건), TF-5(링크 대상을 strict 집합에 넣기),
TF-6(링크 대상 재검사)을 직접 검증한다. 같은 사례의 공격 시험은 security/live-regression/attacks/test_attacks18.py
T 묶음에 있고, 변이 러너는 그 묶음을 돌리지 않는다.
"""

import os
import stat
import tempfile
from pathlib import Path

import pytest

from gateway.external_mcp import _check_trusted_file


def _accepts(path: Path) -> bool:
    try:
        _check_trusted_file(path)
    except ValueError:
        return False
    return True


@pytest.fixture
def private_tmp():
    meta = os.stat("/tmp")
    if meta.st_uid != 0 or not meta.st_mode & stat.S_ISVTX or not meta.st_mode & 0o002:
        pytest.skip("/tmp이 root 소유 끈끈이 디렉터리가 아니다")
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="p58-link-") as directory:
        yield Path(directory)


def test_live_p58_symlink_target_in_writable_directory_is_rejected(private_tmp):
    """LIVE-P58: 링크 대상의 부모가 그룹 쓰기이거나 대상이 쓰기 가능이면 링크 경로도 거부한다(TF-5, TF-6)."""
    open_dir = private_tmp / "open"
    open_dir.mkdir(mode=0o700)
    target = open_dir / "real.py"
    target.write_text("")
    target.chmod(0o700)
    link = private_tmp / "link.py"
    link.symlink_to(target)
    assert _accepts(link)
    open_dir.chmod(0o770)
    assert not _accepts(link)
    open_dir.chmod(0o700)
    target.chmod(0o722)
    assert not _accepts(link)


@pytest.mark.parametrize("kind", ["relative", "absolute"])
def test_live_p58_symlink_to_direct_sticky_child_is_rejected(private_tmp, kind):
    """LIVE-P58: /tmp 바로 아래 파일을 가리키는 링크는 대상 부모 /tmp를 엄격 규칙으로 다시 검사해 거부한다.
    링크 경로의 조상으로 끈끈이 예외를 받은 /tmp도 대상 부모가 되면 엄격하다(TF-1, TF-5)."""
    direct = Path("/tmp") / f"{private_tmp.name}-{kind}.py"
    direct.write_text("")
    try:
        direct.chmod(0o700)
        link = private_tmp / f"{kind}.py"
        link.symlink_to(direct if kind == "absolute" else "../" + direct.name)
        assert not _accepts(link)
    finally:
        direct.unlink()
