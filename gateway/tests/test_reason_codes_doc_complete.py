"""L501 / contract §2: the reason_code vocabulary matches the gateway enum."""

import re
from pathlib import Path

import pytest

from gateway.types import ReasonCode


CONTRACT_PATH = Path(__file__).resolve().parents[1] / "docs" / "contract.md"
IMPLEMENTED_CODES = {member.value for member in ReasonCode}
TRACKED_REASON_CODES = (
    "audit_sink_failed",
    "policy_mismatch",
    "plan_already_loaded",
    "memory_quarantine_failed",
    "approval_pending_limit",
    "approval_pending_expired",
    "approval_rate_limit",
    "external_mcp_definition_changed",
    "external_mcp_failed",
    "effect_attempt",
    "effect_failed",
)


@pytest.fixture(scope="module")
def documented_codes():
    contract = CONTRACT_PATH.read_text(encoding="utf-8")
    _, reason_code_section = contract.split("## 2. 사유 코드 (`reason_code`) enum\n", 1)
    reason_code_section = reason_code_section.split("\n## ", 1)[0]
    return set(re.findall(r"^\|\s*`([^`\n]+)`\s*\|", reason_code_section, re.MULTILINE))


def test_l501_contract_2_documented_codes_exist_in_enum(documented_codes):
    """L501 / contract §2: every documented reason_code exists in ReasonCode."""
    assert not (documented_codes - IMPLEMENTED_CODES)


def test_l501_contract_2_no_new_undocumented_codes(documented_codes):
    """L501 / contract §2: every enum value appears in the table."""
    assert not (IMPLEMENTED_CODES - documented_codes)


@pytest.mark.parametrize("code", TRACKED_REASON_CODES)
def test_l501_contract_2_known_reason_code_matches_enum(documented_codes, code):
    """L501 / contract §2: each tracked value has matching enum and table membership."""
    assert code in IMPLEMENTED_CODES
    assert code in documented_codes
