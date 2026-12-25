"""LIVE-P569 리허설 보고서의 출력과 종료 코드를 확인한다."""

import json
import subprocess
import sys

import pytest


def _step(number, op, *, decision="allow"):
    expected = {"decision": decision, "reason_code": "ok", "http": [200]}
    return {"step": number, "op": op, **expected, "expected": expected}


def _write(path, owners, steps, *, ok=True):
    path.write_text(json.dumps({
        "owners": ["owner-A", "owner-B", "owner-C"][:owners],
        "ok": ok,
        "steps": steps,
        "run_dir": "/tmp/do-not-print",
        "timestamp": "2026-12-04T01:23:45Z",
    }), encoding="utf-8")
    return path


def _report(*args):
    return subprocess.run([sys.executable, "-m", "mesh.rehearsal_report", *map(str, args)],
                          capture_output=True, check=False)


def test_live_p569_table_and_reproducibility(tmp_path):
    read = _step(1, "shared.read")
    request = _step(2, "declassify.request", decision="pending")
    third = _step(7, "private.write")
    three = _write(tmp_path / "z.json", 3, [read, third, request])
    two = _write(tmp_path / "a.json", 2, [request, read])

    first = _report("--in", three, two)
    assert first.returncode == 0
    assert first.stderr == b""
    assert first.stdout.decode() == (
        "| 단계 | 3주인 결과 | 2주인 결과 | 일치 여부 |\n"
        "| --- | --- | --- | --- |\n"
        "| 2 declassify.request | pending · ok · 200 | pending · ok · 200 | 일치 |\n"
        "| 7 private.write | allow · ok · 200 | 미실행 | 비교 없음 |\n"
        "| 1 shared.read | allow · ok · 200 | allow · ok · 200 | 일치 |\n\n"
        "성공 단계 수: 3\n"
        "실패 단계: 없음\n"
    )
    for ordered in ((three, two), (two, three)):
        result = _report("--in", *ordered)
        assert result.returncode == 0
        assert result.stdout == first.stdout


def test_live_p569_failed_step(tmp_path):
    step = _step(1, "private.write")
    step["http"] = [500]
    three = _write(tmp_path / "three.json", 3, [step])
    two = _write(tmp_path / "two.json", 2, [_step(1, "private.write")])
    result = _report("--in", three, two)
    assert result.returncode == 1
    assert "| allow · ok · 500 | allow · ok · 200 | 불일치 |" in result.stdout.decode()
    assert result.stdout.decode().endswith("성공 단계 수: 0\n실패 단계: 1 private.write\n")
    single = _report("--in", three)
    assert single.returncode == 1
    assert "| 미실행 | 비교 없음 |" in single.stdout.decode()


def test_live_p569_failed_run_without_steps(tmp_path):
    result = _report("--in", _write(tmp_path / "failed.json", 2, [], ok=False))
    assert result.returncode == 1
    assert result.stdout.decode().endswith("성공 단계 수: 0\n실패 단계: 없음\n리허설 실패: 2주인\n")


@pytest.mark.parametrize("contents", [None, b"\xff", b"{", b"[]", b'{"owners":2}'])
def test_live_p569_invalid_input(tmp_path, contents):
    source = tmp_path / "invalid.json"
    output = tmp_path / "report.md"
    if contents is not None:
        source.write_bytes(contents)
    result = _report("--in", source, "--out", output)
    assert result.returncode == 2
    assert result.stdout == b""
    cause, action = result.stderr.decode().splitlines()
    assert cause.endswith(".")
    assert action.endswith("다시 실행한다.")
    assert not output.exists()


@pytest.mark.parametrize("symlink", [False, True])
def test_live_p569_exclusive_output(tmp_path, symlink):
    source = _write(tmp_path / "result.json", 3, [_step(1, "private.write")])
    output = tmp_path / "report.md"
    if symlink:
        target = tmp_path / "missing.md"
        output.symlink_to(target)
    else:
        result = _report("--in", source, "--out", output)
        assert result.returncode == 0
        assert result.stdout == b""
        expected = output.read_bytes()
        assert expected == _report("--in", source).stdout

    refused = _report("--in", source, "--out", output)
    assert refused.returncode == 2
    assert refused.stdout == b""
    assert refused.stderr.decode().splitlines()[0] == "출력 경로가 이미 존재한다."
    if symlink:
        assert output.is_symlink()
        assert not target.exists()
    else:
        assert output.read_bytes() == expected
