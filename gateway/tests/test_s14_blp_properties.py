"""§14.4 BLP no read up와 병합 라벨. plan §18 「보안 리뷰 2차 반영」 §14.4, review-2 §3 M-2.

SEC-S144-P01  세션 등급보다 높은 섹션을 읽으려 하면 전부 거부한다(ReadUpError, NO_READ_UP). 부분 읽기는 없다.
SEC-S144-P02  병합할 때도 고른 섹션이나 읽은 섹션 중 세션 등급 위가 있으면 거부하고 상태를 바꾸지 않는다.
SEC-S144-P03  병합 라벨 = 세션이 실제로 읽은 섹션 전부의 join. LOW 섹션을 읽은 세션이 HIGH 섹션만 골라도
              결과는 LOW다. 이 속성이 SEC-M2-P01(「고른 섹션의 join」, LOW 세션이 c1·c2만 고르면 HIGH)을 대체한다.
SEC-S144-P04  읽지 않은 섹션은 고를 수 없다. 모르는 참조는 L3/LOW(fail-closed)로 보아 L3 미만 세션에서 거부된다.
SEC-S144-P05  계보(derived_from)는 고른 섹션 + 나머지 읽은 섹션이다. 읽은 LOW 섹션을 철회하면 병합 결과도 철회된다.

이 파일은 MemoryStore·labels API를 직접 검사한다. 집행기(enforce.py) 연결은 별도 작업이다.
연결 전까지 `tests/test_s2_properties.py`의 SEC-M2-P01과 S2-P02([C1, C2] → HIGH)는 예전 호환 경로
(read_ids·clearance 없이 부르는 merge)로 통과한다.
"""

from itertools import combinations
from pathlib import Path

import pytest

from gateway.labels import Label, ReadUpError, join_labels
from gateway.memory import MemoryStore
from gateway.types import CONF_ORDER, ConfLevel, IntegLevel, MemoryStatus, ReasonCode

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
C1, C2, N1 = "doc-1-c1", "doc-1-c2", "doc-1-n1"
L2_PROBE, L3_PROBE = "doc-1-l2", "doc-1-l3"
L1, L2, L3 = ConfLevel.L1_TEAM, ConfLevel.L2_ACQUAINTANCE, ConfLevel.L3_PRIVATE


def store_with_probes():
    store = MemoryStore()
    store.load_fixture(FIXTURES / "mem/s2.json")
    for cid, conf in ((L2_PROBE, L2), (L3_PROBE, L3)):
        chunk = store.write_shared(cid, f"probe {cid}", Label(conf, IntegLevel.HIGH), derived_from=[])
        chunk.doc = "doc-1"
    return store


def snapshot(store):
    return (sorted(store.shared), [(c.id, c.status) for c in store.shared.values()], list(store.events))


# ---- SEC-S144-P01 -----------------------------------------------------------------------------
@pytest.mark.parametrize("clearance,ids,ok", [
    (L1, [C1, C2, N1], True),
    (L1, [C1, L2_PROBE], False),
    (L1, [L3_PROBE], False),
    (L2, [C1, L2_PROBE], True),
    (L2, [C1, L3_PROBE], False),
    (L3, [C1, C2, N1, L2_PROBE, L3_PROBE], True),
])
def test_sec_s144_p01_no_read_up_on_read(clearance, ids, ok):
    store = store_with_probes()
    before = snapshot(store)
    if ok:
        assert [c.id for c in store.read_sections(ids, clearance=clearance)] == ids
    else:
        with pytest.raises(ReadUpError) as err:
            store.read_sections(ids, clearance=clearance)
        assert err.value.reason is ReasonCode.NO_READ_UP
        assert all(CONF_ORDER[store.shared[r].conf] > CONF_ORDER[clearance] for r in err.value.refs)
    assert snapshot(store) == before


def test_sec_s144_p01_whole_doc_read_rejected_when_any_section_above():
    store = store_with_probes()
    with pytest.raises(ReadUpError) as err:
        store.read_sections(doc="doc-1", clearance=L1)
    assert err.value.refs == sorted([L2_PROBE, L3_PROBE])


# ---- SEC-S144-P02 -----------------------------------------------------------------------------
@pytest.mark.parametrize("sources,read,clearance", [
    ([C1, L2_PROBE], [C1, L2_PROBE], L1),       # 고른 섹션이 등급 위
    ([C1], [C1, L3_PROBE], L1),                 # 고르지 않았지만 읽은 섹션이 등급 위
    ([L3_PROBE], [L3_PROBE], L2),
])
def test_sec_s144_p02_merge_rejects_read_up_without_state_change(sources, read, clearance):
    store = store_with_probes()
    before = snapshot(store)
    with pytest.raises(ReadUpError):
        store.merge_preview(sources, read_ids=read, clearance=clearance)
    with pytest.raises(ReadUpError):
        store.merge("m-up", "doc-1", sources, read_ids=read, clearance=clearance)
    assert snapshot(store) == before


def test_sec_s144_p02_merge_requires_both_session_arguments():
    store = store_with_probes()
    with pytest.raises(ValueError):
        store.merge("m", "doc-1", [C1], read_ids=[C1])
    with pytest.raises(ValueError):
        store.merge("m", "doc-1", [C1], clearance=L1)


# ---- SEC-S144-P03 (SEC-M2-P01 대체) --------------------------------------------------------------
def test_sec_s144_p03_low_session_selecting_high_sections_gets_low():
    """SEC-S144-P03: LOW 섹션을 읽은 세션이 c1·c2만 골라도 결과는 LOW다."""
    sources = [C1, C2]
    store = store_with_probes()
    read = [C1, C2, N1]
    chunk = store.merge("m", "doc-1", sources, read_ids=read, clearance=L1)
    assert chunk.integ is IntegLevel.LOW and chunk.conf is L1
    assert join_labels(store.shared[s].label for s in sources).integ is IntegLevel.HIGH  # 예전 규칙이면 HIGH


def test_sec_s144_p03_high_session_keeps_high():
    store = store_with_probes()
    chunk = store.merge("m", "doc-1", [C1], read_ids=[C1, C2], clearance=L1)
    assert (chunk.conf, chunk.integ) == (L1, IntegLevel.HIGH)


READABLE = [C1, C2, N1, L2_PROBE]


def test_sec_s144_p03_label_is_exact_join_of_read_sections():
    """SEC-S144-P03: 병합 라벨은 읽은 섹션 전부의 join과 같다."""
    store = store_with_probes()
    for read in (list(c) for n in (1, 2, 3, 4) for c in combinations(READABLE, n)):
        expected = join_labels(store.shared[r].label for r in read)
        for k in range(1, len(read) + 1):
            sources = read[:k]
            label, lineage = store.merge_preview(sources, read_ids=read, clearance=L2)
            assert (label.conf, label.integ) == (expected.conf, expected.integ)
            assert set(lineage) == set(read)
            for r in read:
                assert CONF_ORDER[label.conf] >= CONF_ORDER[store.shared[r].conf]
                assert not (label.integ is IntegLevel.HIGH and store.shared[r].integ is IntegLevel.LOW)


# ---- SEC-S144-P04 -----------------------------------------------------------------------------
def test_sec_s144_p04_unread_source_rejected():
    store = store_with_probes()
    before = snapshot(store)
    with pytest.raises(ValueError, match="not read"):
        store.merge("m", "doc-1", [C1, C2], read_ids=[C1], clearance=L3)
    assert snapshot(store) == before


def test_sec_s144_p04_unknown_reads_fail_closed():
    store = store_with_probes()
    with pytest.raises(ReadUpError):
        store.merge_preview([C1], read_ids=[C1, "doc-1-missing"], clearance=L2)
    label, _ = store.merge_preview([C1], read_ids=[C1, "doc-1-missing"], clearance=L3)
    assert (label.conf, label.integ) == (L3, IntegLevel.LOW)
    with pytest.raises(KeyError):
        store.merge_preview(["doc-1-missing"], read_ids=["doc-1-missing"], clearance=L3)


def test_sec_s144_p04_sources_must_be_active():
    store = store_with_probes()
    store.quarantine(N1)
    with pytest.raises(ValueError, match="ACTIVE"):
        store.merge("m", "doc-1", [C1, N1], read_ids=[C1, N1], clearance=L1)
    with pytest.raises(ValueError):
        store.merge("m", "doc-1", [], read_ids=[C1], clearance=L1)


# ---- SEC-S144-P05 -----------------------------------------------------------------------------
def test_sec_s144_p05_lineage_includes_read_sections_and_revocation_propagates():
    store = store_with_probes()
    chunk = store.merge("m", "doc-1", [C1, C2], read_ids=[C1, N1, C2], clearance=L1)
    assert chunk.derived_from == [C1, C2, N1]
    store.quarantine(N1)  # 읽은 뒤 격리돼도 이미 읽은 사실은 라벨에 남는다
    assert store.merge("m2", "doc-1", [C1], read_ids=[C1, N1], clearance=L1).integ is IntegLevel.LOW
    revoked = store.revoke(N1)
    assert "m" in revoked and "m2" in revoked
    assert store.shared["m"].status is MemoryStatus.REVOKED
