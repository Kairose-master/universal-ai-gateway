"""공개본 이력 생략 조건을 독립된 저장소에서 확인한다."""

import subprocess

import pytest

from . import _history


@pytest.mark.parametrize(
    ("message", "match_prefix", "expected"),
    [
        ("ordinary", False, False),
        ("ordinary", True, False),
        ("공개본", False, False),
        ("공개본", True, True),
        ("이력 없이", True, True),
    ],
)
def test_history_skip(tmp_path, monkeypatch, message, match_prefix, expected):
    def git(*args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
            cwd=tmp_path,
            text=True,
        ).strip()

    git("init", "-q")
    for subject in (message, "second"):
        git("commit", "--allow-empty", "--no-gpg-sign", "-qm", subject)
    root = git("rev-parse", "HEAD^")
    if match_prefix:
        monkeypatch.setattr(_history, "PUBLIC_ROOT_PREFIX", root[:7])

    assert _history.old_history_absent(tmp_path) is expected
    assert _history.object_exists(root, tmp_path)
    _history.skip_if_history_absent(root, tmp_path)
    missing = "0" * 40
    assert not _history.object_exists(missing, tmp_path)
    if expected:
        with pytest.raises(pytest.skip.Exception, match=f"인용한 커밋 {missing}"):
            _history.skip_if_history_absent(missing, tmp_path)
    else:
        _history.skip_if_history_absent(missing, tmp_path)
