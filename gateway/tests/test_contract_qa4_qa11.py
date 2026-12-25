"""QA-4·QA-10·QA-11 계약 상수와 실행 경로를 대조한다."""

import hashlib
import re
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import urlsplit

import pytest
import uvicorn

from gateway import api, crypto, jcs
from gateway.audit import AuditLog
from gateway.host_check import HostCheck
from gateway.types import AUDIT_FIELDS, LOCAL_BASE_URL
from scripts import endpoint_watch, replay_audit_root


@pytest.fixture(scope="module")
def contract():
    return (Path(__file__).resolve().parents[1] / "docs" / "contract.md").read_text(
        encoding="utf-8"
    )


def _documented_root_fields(contract, heading, count):
    section = contract.split("### 3.2 ", 1)[1].split("### 3.3 ", 1)[0]
    field_list = section.split(f"**{heading}**\n\n", 1)[1].split("\n", 1)[0]
    fields = re.findall(r"`([a-z_]+)`", field_list.split(".", 1)[0])
    assert len(fields) == len(set(fields)) == count
    return set(fields)


@pytest.fixture(scope="module")
def root_fields(contract):
    return _documented_root_fields(contract, "일반 실행의 루트 입력 필드 22개", 22)


@pytest.fixture(scope="module")
def endorsement_fields(contract):
    return _documented_root_fields(contract, "LIVE-P40 보증 실행의 추가 루트 입력 필드 3개", 3)


def test_qa4_s1_p19_audit_root_uses_rfc8785_jcs(contract):
    """QA-4 / S1-P19의 감사 루트가 공용 JCS로 정규화한 바이트를 해시한다."""
    assert "### 3.1 RFC 8785 JCS" in contract
    log = AuditLog("S1", seed=42)
    fields = log.append(tool="합성 도구")
    expected = "sha256:" + hashlib.sha256(jcs.dumps(fields)).hexdigest()

    assert log.audit_root == expected
    assert crypto.hash_json(fields) == expected


def test_qa4_logical_seq_starts_at_zero():
    """QA-4의 논리 시계는 첫 append에서 seq 0을 기록한다."""
    log = AuditLog("S1", seed=42)

    assert log.append(tool="synthetic")["seq"] == 0


def test_qa4_qa10_root_fields_match_contract(root_fields):
    """QA-4 / QA-10의 기본 감사 루트 입력은 계약 3.2절 필드 집합과 같다."""
    log = AuditLog("S1", seed=42)

    assert set(AUDIT_FIELDS) == root_fields
    assert set(log.append(tool="synthetic")) == root_fields


def test_qa4_qa10_live_p40_endorsed_root_fields_match_contract(
    root_fields, endorsement_fields
):
    """QA-4 / QA-10 / LIVE-P40의 보증 실행에도 계약 3.2절 필드 집합을 적용한다."""
    log = AuditLog("LIVE", seed=42)
    fields = log.append(
        tool="gw.payment.create",
        reason_code="ok",
        endorsed=True,
        origin="EXTERNAL",
        source_node="synthetic",
    )

    assert root_fields.isdisjoint(endorsement_fields)
    assert set(fields) == root_fields | endorsement_fields


def test_qa11_local_defaults_match_contract(contract, monkeypatch):
    """QA-11의 로컬 주소를 기동 인자와 점검 스크립트 기본값에 대조한다."""
    (address,) = re.findall(r"^\| QA-11 \|[^\n]*`(http://[^`]+)`", contract, re.MULTILINE)
    url = urlsplit(address)
    (command_bind,) = re.findall(
        r"^DEMO_MODE=1 uvicorn gateway\.api:app --host (\S+) --port (\d+)$",
        contract,
        re.MULTILINE,
    )
    assert command_bind == (url.hostname, str(url.port))

    run = Mock()
    monkeypatch.setattr(uvicorn, "run", run)
    api.main()
    run.assert_called_once()
    (served,), kwargs = run.call_args
    assert isinstance(served, HostCheck) and served.app is api.app
    assert kwargs == {"host": url.hostname, "port": url.port}

    assert LOCAL_BASE_URL == address
    assert endpoint_watch.DEFAULT_BASE == address
    assert replay_audit_root.DEFAULT_BASE == address
