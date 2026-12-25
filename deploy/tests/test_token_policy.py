import json
import secrets

import pytest

from deploy.token_policy import check_tokens, main


def test_live_p766_token_strength():
    """LIVE-P766. 길이와 글자 분포 기반 두 추정치의 하한을 적용한다."""
    check_tokens({"owner-A": secrets.token_urlsafe(32)})
    # 마지막 사례는 16자 블록을 2회 반복한 토큰이다.
    for token in ("abcd" * 7, "a" * 95 + "A0-!", ("0123456789" * 4)[:38], "abcdabcdabcdabcd" * 2):
        with pytest.raises(SystemExit, match=r"^GATEWAY_CONNECTION_TOKEN token for owner-A is too weak$"):
            check_tokens({"owner-A": token})


def test_live_p766_cli_output(tmp_path, monkeypatch, capsys):
    """LIVE-P766. CLI는 행위자별 길이와 추정치와 판정만 출력한다."""
    token = secrets.token_urlsafe(32)
    path = tmp_path / "table.json"
    path.write_text(json.dumps({"owner-A": token}))
    monkeypatch.setattr("sys.argv", ["token_policy", "--table", str(path)])
    assert main() == 0
    output = capsys.readouterr().out
    assert token not in output
    row = json.loads(output)
    assert set(row) == {"actor", "length", "class_bits", "shannon_bits", "ok"}
    assert row["length"] == 43 and row["ok"]
