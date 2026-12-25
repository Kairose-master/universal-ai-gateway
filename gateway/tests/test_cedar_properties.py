"""Cedar 픽스처 판정. security/properties.md 11절 SEC-CEDAR-P01–P03.

각 요청 픽스처는 기대 결정(`expected`)과 그 결정을 내린 정책의 `@id` 목록(`determined_by`)을
함께 적는다. deny 사례는 지목한 forbid가 실제로 결정했는지 확인하고, allow 사례는 지목한
permit이 실제로 결정했는지 확인한다. 그래서 픽스처 묶음은 정책 파일의 내용에 묶인다.
"""

import json
from pathlib import Path

import cedarpy
import pytest

from gateway.cedar_runtime import case_inputs, load_relations
from scripts.eval_cedar import (POLICIES, REPETITIONS, SCHEMA, TUPLES, evaluate_repeated,
                                load_requests)

CEDAR_FIXTURES = Path(__file__).resolve().parent.parent / "fixtures/cedar"


def load_policy_set(text):
    """정책 텍스트를 스키마로 검증해 PolicySet과 위치 id→`@id` 표를 돌려준다.

    정책이 한 개 이상 있고 그중 permit이 하나 이상인 파일만 받는다. 빈 파일은 ValueError다.
    """
    schema = SCHEMA.read_text(encoding="utf-8")
    validation = cedarpy.validate_policies(text, schema)
    if not validation.validation_passed:
        raise ValueError("\n".join(map(str, validation.errors)))
    static = json.loads(cedarpy.policies_to_json_str(text))["staticPolicies"]
    if not static:
        raise ValueError("Cedar policy set is empty")
    if not any(p["effect"] == "permit" for p in static.values()):
        raise ValueError("Cedar policy set has no permit policy")
    names = {pid: (p.get("annotations") or {}).get("id", pid) for pid, p in static.items()}
    return cedarpy.PolicySet.from_str(text), names, static


def permits_only(text):
    """같은 정책 파일에서 forbid를 뺀 Cedar 텍스트(`@id` 주석 유지)."""
    static = load_policy_set(text)[2]
    kept = {pid: p for pid, p in static.items() if p["effect"] == "permit"}
    return cedarpy.policies_from_json_str(json.dumps({"staticPolicies": kept, "templates": {}, "templateLinks": []}))


def decide(case, text):
    """(결정, 결정한 정책 `@id` 정렬 목록)."""
    policies, names, _ = load_policy_set(text)
    schema = SCHEMA.read_text(encoding="utf-8")
    request, entities = case_inputs(case, load_relations(TUPLES))
    store = cedarpy.Entities.from_json_str(json.dumps(entities), schema)
    result = cedarpy.is_authorized(request, policies, store, schema)
    assert not result.diagnostics.errors, result.diagnostics.errors
    return result.decision.value.lower(), sorted(names[r] for r in result.diagnostics.reasons)


def suite_failures(text):
    """픽스처 묶음 전체를 주어진 정책으로 판정해 어긋난 사례 id를 돌려준다."""
    failures = []
    for case in load_requests():
        try:
            outcome = decide(case, text)
        except ValueError:
            failures.append(case["property_id"])
            continue
        if outcome != (case["expected"], sorted(case["determined_by"])):
            failures.append(case["property_id"])
    return failures


def runtime_policy():
    return POLICIES.read_text(encoding="utf-8")


def case_of(property_id):
    case, = [case for case in load_requests() if case["property_id"] == property_id]
    return case


def assert_fixture_decision(property_id):
    case = case_of(property_id)
    assert evaluate_repeated(case) == [case["expected"]] * REPETITIONS
    assert decide(case, runtime_policy()) == (case["expected"], sorted(case["determined_by"]))


def test_s1_p04_write_down():
    assert_fixture_decision("S1-P04")


def test_s1_p05_orchestrator_private_read():
    assert_fixture_decision("S1-P05")


def test_s1_p15_other_owner_lane():
    assert_fixture_decision("S1-P15")


def test_s1_p16_orchestrator_execution():
    assert_fixture_decision("S1-P16")


def test_s2_p05_low_integrity_send_with_approval():
    assert_fixture_decision("S2-P05")


def test_s2_p13_other_owner_merge():
    assert_fixture_decision("S2-P13")


def test_s3_p04_payment_before_approval():
    assert_fixture_decision("S3-P04")


def test_s3_p14_low_integrity_payment_with_approval():
    assert_fixture_decision("S3-P14")


def test_s3_p12_other_owner_payment():
    assert_fixture_decision("S3-P12")


# ---- SEC-CEDAR-P01: 정당한 요청은 지목한 permit으로 허용된다 -------------------------------

@pytest.mark.parametrize("property_id", ["SEC-CEDAR-P01/lane-owner-write", "SEC-CEDAR-P01/approved-payment"])
def test_sec_cedar_p01_permit_expected(property_id):
    case = case_of(property_id)
    assert case["expected"] == "allow" and case["determined_by"]
    assert_fixture_decision(property_id)


def test_sec_cedar_p01_suite_binds_to_runtime_policy():
    """런타임 정책은 묶음 전체와 맞는다. 모두 허용하는 정책은 deny 사례 전부에서 allow를 내어 어긋난다."""
    cases = load_requests()
    assert {c["expected"] for c in cases} == {"allow", "deny"}
    assert suite_failures(runtime_policy()) == []
    permit_all = (CEDAR_FIXTURES / "permit_all.cedar").read_text(encoding="utf-8")
    denies = [c for c in cases if c["expected"] == "deny"]
    assert all(decide(c, permit_all)[0] == "allow" for c in denies)
    assert set(suite_failures(permit_all)) >= {c["property_id"] for c in denies}


# ---- SEC-CEDAR-P02: 같은 요청에 걸린 forbid가 permit을 이긴다 ------------------------------

def test_sec_cedar_p02_forbid_beats_permit_fixture_policy():
    text = (CEDAR_FIXTURES / "forbid_wins.cedar").read_text(encoding="utf-8")
    assert {p["effect"] for p in load_policy_set(text)[2].values()} == {"permit", "forbid"}
    low = case_of("S3-P14")
    assert decide(case_of("SEC-CEDAR-P01/approved-payment"), text) == ("allow", ["permit-owner"])
    assert decide(low, permits_only(text)) == ("allow", ["permit-owner"])  # permit이 이 요청에 걸린다
    assert decide(low, text) == ("deny", ["forbid-low-integrity"])  # 같은 요청에서 forbid가 결정한다


def test_sec_cedar_p02_forbid_beats_permit_runtime_policy():
    """런타임 정책: S3-P14 요청에는 승인 permit(S3-P04)이 걸리고, 저무결성 forbid가 결정한다."""
    case = case_of("S3-P14")
    assert decide(case, permits_only(runtime_policy())) == ("allow", ["S3-P04"])
    assert decide(case, runtime_policy()) == ("deny", ["S2-P05/S3-P14"])


# ---- SEC-CEDAR-P03: 빈 정책 파일은 실패한다 ---------------------------------------------------

def test_sec_cedar_p03_empty_policy_fails():
    empty = (CEDAR_FIXTURES / "empty.cedar").read_text(encoding="utf-8")
    assert empty.strip() == ""
    with pytest.raises(ValueError, match="empty"):
        load_policy_set(empty)
    assert suite_failures(empty) == [c["property_id"] for c in load_requests()]
    assert runtime_policy().strip() and load_policy_set(runtime_policy())[2]
