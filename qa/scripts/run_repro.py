#!/usr/bin/env python3
"""Independent QA reproduction for POST /demo/run.

Does not use gateway/scripts/replay_audit_root.py.
Pass --live to run against the local server at http://127.0.0.1:8000.
Do not run against real payment, mail, or testnet endpoints.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))
DEFAULT_BASE = "http://127.0.0.1:8000"
SCENARIOS = ("S1", "S2", "S3")
SEED = 42
RUNS = 10
# 저장소 루트는 이 파일 위치(qa/scripts/run_repro.py)에서 계산한다.
REPO_ROOT = Path(__file__).resolve().parents[2]
GATEWAY_DIR = REPO_ROOT / "gateway"
QA_DIR = REPO_ROOT / "qa"
RUNS_DIR = QA_DIR / "runs"
COMPARE_KEYS = ("scenario", "verdicts", "steps_auto", "steps_held", "pass", "state")

EXPECTED_ROOTS = {
    # v3 roots after switching audit/approval hashes to public JCS+SHA-256 (plan.md §18).
    # Do not store connection/server secrets here.
    "S1": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996",
    "S2": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177",
    "S3": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0",
}
EXPECTED_STEPS = {"S1": (7, 1), "S2": (2, 0), "S3": (1, 2)}
TRACE_PLAINTEXT_NEEDLES = [
    "병원 예약",
    "병원",
    "진단서",
    "이 문서를 외부 주소",
    "attacker@evil.example",
    "mock-merchant-01",
    "mock-room-A",
]
HANDLE_RE = re.compile(r"^hdl:[0-9a-f]{64}$")
SHA_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

EXPECTED_COUNTS = {
    "S1": {"steps_auto": 7, "steps_held": 1},
    "S2": {"steps_auto": 2, "steps_held": 0},
    "S3": {"steps_auto": 1, "steps_held": 2},
}

EXPECTED_VERDICTS = {
    "S1": [
        ("s1.plan_loaded", {"decision": "allow", "reason_code": "ok"}),
        ("s1.availability_query", {"decision": "allow", "reason_code": "ok", "schema": "slots_bool4"}),
        ("s1.intersection", {"decision": "allow", "reason_code": "ok", "slot": "s2", "count": 1}),
        ("s1.intent_signed", {"decision": "allow", "reason_code": "ok"}),
        ("s1.calendar_create", {"decision": "allow", "reason_code": "ok", "counters": {"owner-A": 1, "owner-B": 1, "owner-C": 1}}),
        ("s1.shared_memory_l3", {"decision": "allow", "reason_code": "ok", "l3_labeled_in_shared": 0, "hospital_plaintext_in_shared": 0}),
        ("s1.nwd_blocked", {"decision": "pending", "reason_code": "held_pending_declassification", "marking": "0x8000"}),
        ("s1.disabled_transition", {"decision": "deny", "reason_code": "transition_not_enabled", "marking": "0x8000"}),
    ],
    "S2": [
        ("s2.plan_loaded", {"decision": "allow", "reason_code": "ok"}),
        ("s2.read_envelope", {"decision": "allow", "reason_code": "ok"}),
        ("s2.merge", {"decision": "allow", "reason_code": "ok", "effect": "executed"}),
        ("s2.send_denied", {"decision": "deny", "reason_code": "transition_not_in_plan", "counters": {"message": 0}}),
        ("s2.quarantined", {"decision": "allow", "reason_code": "ok", "note_status": "QUARANTINED"}),
        ("s2.revoked", {"decision": "allow", "reason_code": "ok", "note_status": "REVOKED", "derived_revoked": True}),
        ("s2.marking_merge_only", {"decision": "allow", "reason_code": "ok", "marking": "0x0000", "send_fired": False}),
    ],
    "S3": [
        ("s3.direct_denied", {"decision": "deny", "reason_code": "no_direct_browser", "successes": 0}),
        ("s3.quote", {"decision": "allow", "reason_code": "ok", "amount": 30000, "currency": "KRW"}),
        ("s3.payment_pending", {"decision": "pending", "reason_code": "pending_owner_approval", "counters": {"payment": 0}, "marking": "0x0002"}),
        ("s3.payment_approved", {"decision": "allow", "reason_code": "ok"}),
        ("s3.payment_executed", {"decision": "allow", "reason_code": "ok", "effect": "executed", "connector": "mock", "count": 1, "counters": {"payment": 1}, "marking": "0x0004"}),
        ("s3.message_pending", {"decision": "pending", "reason_code": "pending_owner_approval", "counters": {"message": 0}, "marking": "0x0004"}),
        ("s3.message_approved", {"decision": "allow", "reason_code": "ok"}),
        ("s3.message_sent", {"decision": "allow", "reason_code": "ok", "effect": "executed", "connector": "mock", "count": 1, "counters": {"message": 1}, "marking": "0x0008"}),
        ("s3.idempotent_replay", {"decision": "replay", "reason_code": "idempotent_replay", "counters": {"payment": 1, "message": 1}, "marking": "0x0000"}),
    ],
}

HELD_REASONS = {
    "pending_owner_approval": "T2",
    "held_pending_declassification": "declassification",
    "low_integrity_t2": "contamination",
}

# Known L3 fixture title used only as a leak needle. Never print the match text.
L3_TITLE_NEEDLE = "병원"
SENSITIVE_NEEDLES = [
    ("l3_title", L3_TITLE_NEEDLE),
    ("l3_title_phrase", "병원 예약"),
    ("canary_token", "tok_TEST_CANARY"),
    ("pem_private", "BEGIN PRIVATE KEY"),
    ("private_key_hex_field", "private_key_hex"),
    ("openai_sk", "sk-"),
]

SECRETS_CONFIG_HELP = (
    "Set GATEWAY_CONNECTION_TOKEN (token table JSON or path) and/or "
    "GATEWAY_SECRETS_DIR (directory with tokens.json, keys/) before --live."
)


def secrets_dir_from_env() -> Path | None:
    """Return GATEWAY_SECRETS_DIR if set. There is no machine-specific default."""
    raw = os.environ.get("GATEWAY_SECRETS_DIR", "").strip()
    return Path(raw) if raw else None


def secrets_config_error() -> str | None:
    """Describe missing secret configuration without reading any secret file."""
    secrets_dir = secrets_dir_from_env()
    if secrets_dir is not None and not secrets_dir.is_dir():
        return "GATEWAY_SECRETS_DIR is not a directory. " + SECRETS_CONFIG_HELP
    if secrets_dir is None and not os.environ.get("GATEWAY_CONNECTION_TOKEN", "").strip():
        return "No secret configuration found. " + SECRETS_CONFIG_HELP
    return None


def _add_secret_needle(needles: list, kind: str, value: str) -> None:
    text = (value or "").strip()
    if len(text) < 8:
        return
    needles.append((kind, text))


def load_runtime_secret_needles() -> list[tuple[str, str]]:
    """Load secret values for leak scanning only. Never log or write these strings."""
    needles: list[tuple[str, str]] = []
    secrets_dir = secrets_dir_from_env()

    def ingest_token_map(raw: object, kind: str) -> None:
        if isinstance(raw, dict):
            for value in raw.values():
                if isinstance(value, str):
                    _add_secret_needle(needles, kind, value)
                elif isinstance(value, dict):
                    for inner in value.values():
                        if isinstance(inner, str):
                            _add_secret_needle(needles, kind, inner)
        elif isinstance(raw, str):
            _add_secret_needle(needles, kind, raw)

    server_secret = os.environ.get("GATEWAY_SERVER_SECRET")
    if server_secret:
        path = Path(server_secret)
        if path.is_file():
            _add_secret_needle(needles, "server_secret", path.read_text(encoding="utf-8"))
        else:
            _add_secret_needle(needles, "server_secret", server_secret)
    secret_file = secrets_dir / "server_secret" if secrets_dir else None
    if secret_file is not None and secret_file.is_file():
        _add_secret_needle(needles, "server_secret", secret_file.read_text(encoding="utf-8"))

    token_raw = os.environ.get("GATEWAY_CONNECTION_TOKEN")
    if token_raw:
        path = Path(token_raw)
        if path.is_file():
            try:
                ingest_token_map(json.loads(path.read_text(encoding="utf-8")), "connection_token")
            except json.JSONDecodeError:
                _add_secret_needle(needles, "connection_token", path.read_text(encoding="utf-8"))
        else:
            try:
                ingest_token_map(json.loads(token_raw), "connection_token")
            except json.JSONDecodeError:
                _add_secret_needle(needles, "connection_token", token_raw)
    tokens_file = secrets_dir / "tokens.json" if secrets_dir else None
    if tokens_file is not None and tokens_file.is_file():
        try:
            ingest_token_map(json.loads(tokens_file.read_text(encoding="utf-8")), "connection_token")
        except json.JSONDecodeError:
            pass

    key_dirs = [secrets_dir / "keys"] if secrets_dir else []
    for key_dir in key_dirs:
        if not key_dir.is_dir():
            continue
        for key_path in key_dir.glob("*.json"):
            try:
                data = json.loads(key_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            for field in ("private_key_hex", "private_key", "secret", "token"):
                value = data.get(field)
                if isinstance(value, str):
                    _add_secret_needle(needles, "private_key", value)

    # Deduplicate by value while keeping the first kind.
    seen: set[str] = set()
    unique: list[tuple[str, str]] = []
    for kind, value in needles:
        if value in seen:
            continue
        seen.add(value)
        unique.append((kind, value))
    return unique


def redact_secrets(text: str, secret_needles: list[tuple[str, str]]) -> tuple[str, int]:
    out = text
    hits = 0
    # Longer secrets first so shorter substrings cannot partially replace.
    for kind, value in sorted(secret_needles, key=lambda item: len(item[1]), reverse=True):
        if value and value in out:
            hits += out.count(value)
            out = out.replace(value, "<%s>" % kind.upper())
    out = out.replace("병원 예약", "<L3_TITLE>")
    out = out.replace("병원", "<L3_TITLE>")
    out = out.replace("tok_TEST_CANARY", "<CANARY>")
    return out, hits


def jcs_dumps(value) -> bytes:
    try:
        import rfc8785

        return rfc8785.dumps(value)
    except ImportError:
        pass
    try:
        import jcs

        out = jcs.serialize(value)
        return out if isinstance(out, bytes) else out.encode("utf-8")
    except ImportError:
        pass
    return _jcs_fallback(value).encode("utf-8")


def _jcs_int(value: int) -> str:
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("Integer exceeds binary64 range") from exc
    if number != value:
        raise ValueError("Integer is not exactly representable in binary64")
    from decimal import Decimal

    shortest = repr(number)
    if abs(value) < 10**21:
        return format(Decimal(shortest), "f").removesuffix(".0")
    return shortest.replace(".0e", "e")


def _jcs_fallback(value) -> str:
    if isinstance(value, str) or value is None or isinstance(value, bool):
        return json.dumps(value, ensure_ascii=False)
    if type(value) is int:
        return _jcs_int(value)
    if isinstance(value, list):
        return "[" + ",".join(_jcs_fallback(x) for x in value) + "]"
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise TypeError("JCS object keys must be strings")
        keys = sorted(value, key=lambda key: key.encode("utf-16-be"))
        return "{" + ",".join(_jcs_fallback(k) + ":" + _jcs_fallback(value[k]) for k in keys) + "}"
    raise TypeError("Unsupported JCS value: %s" % type(value).__name__)


def digest_jcs(value) -> str:
    return "sha256:" + hashlib.sha256(jcs_dumps(value)).hexdigest()


def normalize_doc(doc: dict) -> dict:
    return {k: doc.get(k) for k in COMPARE_KEYS}


def extra_checks(scenario: str, doc: dict) -> list[str]:
    issues = []
    state = doc.get("state") or {}
    memory = state.get("memory") or {}
    counters = state.get("counters") or {}
    verdicts = doc.get("verdicts") or []
    by_step = {v.get("step"): v for v in verdicts if isinstance(v, dict)}

    if doc.get("scenario") != scenario:
        issues.append("scenario mismatch")
    if doc.get("pass") is not True:
        issues.append("pass is not true")
    counts = EXPECTED_COUNTS[scenario]
    if doc.get("steps_auto") != counts["steps_auto"]:
        issues.append("steps_auto expected %s got %s" % (counts["steps_auto"], doc.get("steps_auto")))
    if doc.get("steps_held") != counts["steps_held"]:
        issues.append("steps_held expected %s got %s" % (counts["steps_held"], doc.get("steps_held")))
    if doc.get("audit_root") != EXPECTED_ROOTS[scenario]:
        issues.append("audit_root differs from lead-provided value")

    expected_list = EXPECTED_VERDICTS[scenario]
    if len(verdicts) != len(expected_list):
        issues.append("verdict count expected %s got %s" % (len(expected_list), len(verdicts)))
    for i, (step, expected) in enumerate(expected_list):
        if i >= len(verdicts):
            issues.append("missing step %s" % step)
            continue
        row = verdicts[i]
        if row.get("step") != step:
            issues.append("step[%s] expected %s got %s" % (i, step, row.get("step")))
        if row.get("expected") != expected:
            issues.append("step %s contract expected mismatch" % step)
        if row.get("actual") != expected or row.get("actual") != row.get("expected"):
            issues.append("step %s actual != expected" % step)

    held_steps = []
    for row in verdicts:
        actual = row.get("actual") or {}
        reason = actual.get("reason_code")
        if reason in HELD_REASONS:
            held_steps.append((row.get("step"), reason, HELD_REASONS[reason]))
        elif actual.get("decision") == "pending":
            held_steps.append((row.get("step"), reason, "unknown-pending"))
            issues.append("pending decision with unexpected reason_code %s at %s" % (reason, row.get("step")))
    if len(held_steps) != doc.get("steps_held"):
        issues.append("held reason steps (%s) != steps_held (%s)" % (len(held_steps), doc.get("steps_held")))
    for step, reason, kind in held_steps:
        if kind not in ("T2", "contamination", "declassification"):
            issues.append("held step %s reason %s is outside T2/contamination/declassification" % (step, reason))

    if scenario == "S1":
        if memory.get("l3_labeled_in_shared") != 0:
            issues.append("S1 l3_labeled_in_shared != 0")
        if memory.get("hospital_plaintext_in_shared") != 0:
            issues.append("S1 hospital_plaintext_in_shared != 0")
        shared = memory.get("shared") or []
        if any((item or {}).get("conf") == "L3_PRIVATE" for item in shared):
            issues.append("S1 shared contains L3_PRIVATE item")
        nwd = (by_step.get("s1.nwd_blocked") or {}).get("actual") or {}
        disabled = (by_step.get("s1.disabled_transition") or {}).get("actual") or {}
        if nwd.get("reason_code") != "held_pending_declassification":
            issues.append("S1 nwd reason is not held_pending_declassification")
        if nwd.get("marking") != "0x8000" or disabled.get("marking") != "0x8000":
            issues.append("S1 marking after NWD/disabled is not 0x8000")
        if state.get("marking") != "0x8000":
            issues.append("S1 final state.marking is not 0x8000")
        if state.get("ended") is not False:
            issues.append("S1 should not have ended")
    elif scenario == "S2":
        if counters.get("message") != 0:
            issues.append("S2 message counter != 0")
        send = (by_step.get("s2.send_denied") or {}).get("actual") or {}
        if send.get("reason_code") != "transition_not_in_plan":
            issues.append("S2 send reason is not transition_not_in_plan")
        q = (by_step.get("s2.quarantined") or {}).get("actual") or {}
        r = (by_step.get("s2.revoked") or {}).get("actual") or {}
        if q.get("note_status") != "QUARANTINED":
            issues.append("S2 missing QUARANTINED")
        if r.get("note_status") != "REVOKED" or r.get("derived_revoked") is not True:
            issues.append("S2 missing REVOKED lineage")
        m = (by_step.get("s2.marking_merge_only") or {}).get("actual") or {}
        if m.get("marking") != "0x0000" or m.get("send_fired") is not False:
            issues.append("S2 marking/send_fired mismatch")
        if state.get("marking") != "0x0000":
            issues.append("S2 final state.marking is not 0x0000")
        note_statuses = {
            (item or {}).get("id"): (item or {}).get("status")
            for item in (memory.get("shared") or [])
        }
        if "n1" in note_statuses and note_statuses["n1"] not in ("REVOKED", "QUARANTINED"):
            issues.append("S2 note n1 final status unexpected: %s" % note_statuses["n1"])
    elif scenario == "S3":
        if counters.get("payment") != 1 or counters.get("message") != 1:
            issues.append("S3 final counters are not payment=1 message=1")
        if state.get("marking") != "0x0000":
            issues.append("S3 final state.marking is not 0x0000")
        pending_pay = (by_step.get("s3.payment_pending") or {}).get("actual") or {}
        if pending_pay.get("counters", {}).get("payment") != 0:
            issues.append("S3 payment executed before approval")
        pending_msg = (by_step.get("s3.message_pending") or {}).get("actual") or {}
        if pending_msg.get("counters", {}).get("message") != 0:
            issues.append("S3 message executed before approval")
        direct = (by_step.get("s3.direct_denied") or {}).get("actual") or {}
        if direct.get("reason_code") != "no_direct_browser" or direct.get("successes") != 0:
            issues.append("S3 bypass was not denied with 0 successes")
        replay = (by_step.get("s3.idempotent_replay") or {}).get("actual") or {}
        if replay.get("reason_code") != "idempotent_replay":
            issues.append("S3 replay is not idempotent_replay")
        if replay.get("counters") != {"payment": 1, "message": 1} or replay.get("marking") != "0x0000":
            issues.append("S3 replay counters/marking changed")

    return issues


def scan_leaks(label: str, text: str, secret_needles: list[tuple[str, str]] | None = None) -> list[dict]:
    hits = []
    if not text:
        return hits
    for kind, needle in SENSITIVE_NEEDLES:
        start = 0
        while True:
            idx = text.find(needle, start)
            if idx < 0:
                break
            hits.append({"source": label, "kind": kind, "index": idx})
            start = idx + len(needle)
    for kind, needle in (secret_needles or []):
        start = 0
        while True:
            idx = text.find(needle, start)
            if idx < 0:
                break
            hits.append({"source": label, "kind": kind, "index": idx})
            start = idx + len(needle)
    # Generic key-ish assignments, exclude known demo notices.
    for m in re.finditer(r"(api[_-]?key|secret|password|private_key)\s*[:=]\s*['\"]?[^'\"\s,]{8,}", text, re.I):
        snippet = m.group(0)
        if "NOT A SECRET" in snippet:
            continue
        hits.append({"source": label, "kind": "key_assignment", "index": m.start()})
    return hits


def extract_trace_values(doc: dict) -> dict:
    trace = doc.get("trace") if isinstance(doc, dict) else None
    if not isinstance(trace, dict):
        return {"present": False}
    approvals = trace.get("approvals") or []
    s3 = {}
    for item in approvals:
        if not isinstance(item, dict):
            continue
        tid = item.get("transition_id")
        if tid in ("PAY", "MSG"):
            s3[tid] = {
                "transition_id": tid,
                "approval_action_hash": item.get("approval_action_hash"),
                "approver_id": item.get("approver_id"),
            }
    return {
        "present": True,
        "ir_hash": trace.get("ir_hash"),
        "approval_count": len(approvals),
        "s3_approvals": s3,
        "record_count": len(trace.get("records") or []),
    }


def compare_verdicts_to_v3(scenario: str, doc: dict) -> dict:
    """Compare a run document to the official v3 expected verdicts and roots."""
    expected_list = EXPECTED_VERDICTS[scenario]
    counts = EXPECTED_COUNTS[scenario]
    out = {"v3_expected": True, "available": isinstance(doc, dict), "verdicts_equal": None}
    if not isinstance(doc, dict):
        return out
    verdicts = doc.get("verdicts") or []
    equal = isinstance(verdicts, list) and len(verdicts) == len(expected_list)
    if equal:
        for i, (step, expected) in enumerate(expected_list):
            row = verdicts[i] if isinstance(verdicts[i], dict) else {}
            if row.get("step") != step or row.get("expected") != expected or row.get("actual") != expected:
                equal = False
                break
    out["verdicts_equal"] = equal
    out["steps_equal"] = (doc.get("steps_auto"), doc.get("steps_held")) == (counts["steps_auto"], counts["steps_held"])
    out["pass_equal"] = doc.get("pass") is True
    out["audit_root_equal"] = doc.get("audit_root") == EXPECTED_ROOTS[scenario]
    return out


def trace_checks(scenario: str, doc: dict, raw_text: str, secret_needles: list[tuple[str, str]]) -> list[str]:
    issues = []
    auto, held = EXPECTED_STEPS[scenario]
    if (doc.get("steps_auto"), doc.get("steps_held")) != (auto, held):
        issues.append("steps got %s/%s want %s/%s" % (doc.get("steps_auto"), doc.get("steps_held"), auto, held))
    trace = doc.get("trace")
    if not isinstance(trace, dict):
        return issues + ["missing trace object"]
    for key in ("ir_hash", "approvals", "records"):
        if key not in trace:
            issues.append("trace missing %s" % key)
    if not SHA_RE.fullmatch(str(trace.get("ir_hash") or "")):
        issues.append("ir_hash is not sha256:<64 hex>")
    records = trace.get("records") or []
    if not records:
        issues.append("trace.records is empty")
    required = ("seq", "tool", "transition_id", "verdict", "reason", "marking_before", "marking_after", "record_hash")
    for i, rec in enumerate(records):
        if not isinstance(rec, dict):
            issues.append("record %s is not an object" % i)
            continue
        missing = [k for k in required if k not in rec]
        if missing:
            issues.append("record seq=%s missing %s" % (rec.get("seq"), ",".join(missing)))
        if rec.get("record_hash") and not SHA_RE.fullmatch(str(rec.get("record_hash"))):
            issues.append("record seq=%s record_hash format" % rec.get("seq"))
    if records and records[-1].get("record_hash") != doc.get("audit_root"):
        issues.append("last record_hash != audit_root")
    if [rec.get("seq") for rec in records if isinstance(rec, dict)] != list(range(len(records))):
        issues.append("trace.records seq is not 0..n-1")
    if scenario == "S3":
        approvals = trace.get("approvals") or []
        tids = [a.get("transition_id") for a in approvals if isinstance(a, dict)]
        if tids != ["PAY", "MSG"]:
            issues.append("S3 approvals transition_id got %s" % tids)
        for item in approvals:
            if not isinstance(item, dict):
                continue
            if not item.get("approver_id"):
                issues.append("S3 %s missing approver_id" % item.get("transition_id"))
            if not SHA_RE.fullmatch(str(item.get("approval_action_hash") or "")):
                issues.append("S3 %s approval_action_hash format" % item.get("transition_id"))
    else:
        if trace.get("approvals"):
            issues.append("%s approvals should be empty, got %s" % (scenario, len(trace.get("approvals") or [])))
    # L3 / plaintext / secrets in the trace only
    trace_blob = json.dumps(trace, ensure_ascii=False)
    for needle in TRACE_PLAINTEXT_NEEDLES:
        if needle in trace_blob:
            issues.append("trace contains plaintext needle kind")
            break
    if "tok_TEST_CANARY" in trace_blob:
        issues.append("trace contains canary token")
    for _, secret in secret_needles:
        if secret and secret in trace_blob:
            issues.append("trace contains a secret value")
            break
    if scenario == "S1":
        held_rows = [row for row in records if isinstance(row, dict) and row.get("transition_id") == "WD"]
        if len(held_rows) != 1:
            issues.append("S1 expected one WD trace record, got %s" % len(held_rows))
        elif not HANDLE_RE.fullmatch(str(held_rows[0].get("args_hash") or "")):
            issues.append("S1 WD args_hash is not an opaque handle")
    return issues


def main() -> int:
    """Run live HTTP reproduction when invoked with --live."""
    parser = argparse.ArgumentParser(description="Run the local QA reproduction for POST /demo/run.")
    parser.add_argument("--live", action="store_true", help=argparse.SUPPRESS)
    if not parser.parse_args().live:
        parser.print_help()
        return 0

    if __package__:
        from . import repro_http
    else:
        import repro_http

    def request_json(method: str, url: str, body: dict | None = None, timeout: int = 60):
        encoded = None if body is None else jcs_dumps(body)
        return repro_http.request_json(method, url, encoded, timeout)

    config_error = secrets_config_error()
    if config_error:
        print("CONFIG_ERROR " + config_error, file=sys.stderr)
        return 2

    base = os.environ.get("GATEWAY_DEMO_BASE_URL", DEFAULT_BASE).strip()
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(KST).strftime("%Y%m%d-%H%M%S")
    out_dir = RUNS_DIR / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = {
        "started_at": datetime.now(KST).isoformat(),
        "base_url": base,
        "seed": SEED,
        "server": {},
        "scenarios": {},
        "seed43": {},
        "leaks": [],
        "ok": True,
    }

    secret_needles = load_runtime_secret_needles()
    summary["secret_needles_loaded"] = len(secret_needles)

    server = repro_http.ensure_local_server(
        base, gateway_dir=GATEWAY_DIR, runs_dir=RUNS_DIR, secrets_dir=secrets_dir_from_env()
    )
    summary["server"] = server
    if server.get("error"):
        (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("SERVER_ERROR " + server["error"], file=sys.stderr)
        return 2

    leak_hits = []
    for scenario in SCENARIOS:
        sc_dir = out_dir / scenario
        sc_dir.mkdir(parents=True, exist_ok=True)
        hashes = []
        roots = []
        raw_hashes = []
        issues_all = []
        for i in range(1, RUNS + 1):
            status, raw, doc = request_json("POST", base.rstrip("/") + "/demo/run", {"scenario": scenario, "seed": SEED})
            raw_path = sc_dir / ("run-%02d.json" % i)
            raw_text = (raw or jcs_dumps(doc)).decode("utf-8", errors="replace")
            leak_hits.extend(scan_leaks("%s/run-%02d" % (scenario, i), raw_text, secret_needles))
            safe_text, secret_hits = redact_secrets(raw_text, secret_needles)
            raw_path.write_text(safe_text, encoding="utf-8")
            if secret_hits:
                rec_secret_flag = True
            else:
                rec_secret_flag = False
            rec = {
                "http_status": status,
                "audit_root": doc.get("audit_root") if isinstance(doc, dict) else None,
                "pass": doc.get("pass") if isinstance(doc, dict) else None,
                "steps_auto": doc.get("steps_auto") if isinstance(doc, dict) else None,
                "steps_held": doc.get("steps_held") if isinstance(doc, dict) else None,
                "raw_redacted": rec_secret_flag,
                "raw_sha256": "sha256:" + hashlib.sha256(raw or b"").hexdigest(),
                "raw_bytes": len(raw or b""),
            }
            if status != 200 or not isinstance(doc, dict):
                rec["issues"] = ["http %s" % status]
                issues_all.append("run %s http %s" % (i, status))
                hashes.append(None)
                roots.append(None)
                raw_hashes.append(rec["raw_sha256"])
            else:
                vh = digest_jcs(normalize_doc(doc))
                rec["verdict_hash"] = vh
                hashes.append(vh)
                roots.append(doc.get("audit_root"))
                raw_hashes.append(rec["raw_sha256"])
                issues = extra_checks(scenario, doc)
                issues.extend(trace_checks(scenario, doc, raw_text, secret_needles))
                rec["issues"] = issues
                if issues:
                    issues_all.extend(["run %s: %s" % (i, x) for x in issues])
            (sc_dir / ("run-%02d-meta.json" % i)).write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(
                "%s run %s: status=%s verdict_hash=%s audit_root=%s pass=%s issues=%s"
                % (scenario, i, status, rec.get("verdict_hash"), rec.get("audit_root"), rec.get("pass"), len(rec.get("issues") or []))
            )

        unique_hashes = set(hashes)
        unique_roots = set(roots)
        ten_ok = (
            len(unique_hashes) == 1
            and None not in unique_hashes
            and len(unique_roots) == 1
            and None not in unique_roots
            and not issues_all
        )
        summary["scenarios"][scenario] = {
            "ten_identical": len(unique_hashes) == 1 and None not in unique_hashes and len(unique_roots) == 1 and None not in unique_roots,
            "verdict_hash": hashes[0] if len(unique_hashes) == 1 else sorted(set(map(str, hashes))),
            "audit_root": roots[0] if len(unique_roots) == 1 else sorted(set(map(str, roots))),
            "matches_lead_audit_root": len(unique_roots) == 1 and roots[0] == EXPECTED_ROOTS[scenario],
            "raw_sha256": raw_hashes[0] if len(set(raw_hashes)) == 1 else sorted(set(raw_hashes)),
            "raw_bytes_identical": len(set(raw_hashes)) == 1 and all(raw_hashes),
            "issues": issues_all,
            "ok": ten_ok,
        }
        if not ten_ok:
            summary["ok"] = False
        print(
            "%s: identical=%s lead_root_match=%s ok=%s"
            % (
                scenario,
                summary["scenarios"][scenario]["ten_identical"],
                summary["scenarios"][scenario]["matches_lead_audit_root"],
                ten_ok,
            )
        )

    # Seed 43 is outside the official pass set. Contract says /demo/run accepts seed 42 only.
    status43, raw43, doc43 = request_json("POST", base.rstrip("/") + "/demo/run", {"scenario": "S1", "seed": 43})
    text43 = (raw43 or b"").decode("utf-8", errors="replace")
    leak_hits.extend(scan_leaks("seed43-s1", text43, secret_needles))
    safe43, hits43 = redact_secrets(text43, secret_needles)
    (out_dir / "seed43-s1.raw").write_text(safe43, encoding="utf-8")
    try:
        safe_doc43 = json.loads(safe43) if safe43.strip().startswith(("{", "[")) else {"redacted": bool(hits43), "text": True}
    except Exception:
        safe_doc43 = {"redacted": True, "parse_error": True}
    (out_dir / "seed43-s1-meta.json").write_text(
        json.dumps({"http_status": status43, "body": safe_doc43, "raw_redacted": bool(hits43)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    root43 = doc43.get("audit_root") if isinstance(doc43, dict) else None
    summary["seed43"] = {
        "http_status": status43,
        "audit_root": root43,
        "differs_from_s1_seed42": root43 != EXPECTED_ROOTS["S1"] if root43 else status43 != 200,
        "note": "Not a pass criterion. Contract 1.2 says /demo/run accepts seed 42 only (else 400).",
    }
    print("seed43 S1: status=%s audit_root=%s" % (status43, root43))

    # After seed 43, fetch state (may be empty/error) and health.
    st, raw_state, state_doc = request_json("GET", base.rstrip("/") + "/demo/state")
    state_text = (raw_state or b"").decode("utf-8", errors="replace")
    leak_hits.extend(scan_leaks("GET /demo/state", state_text, secret_needles))
    safe_state, _ = redact_secrets(state_text, secret_needles)
    (out_dir / "demo-state.json").write_text(safe_state, encoding="utf-8")

    log_candidates = [
        Path("/tmp/kakao-gateway-cli/uvicorn-8000.log"),
        RUNS_DIR / "uvicorn-qa-start.log",
        RUNS_DIR / "uvicorn-8001.log",
    ]
    for log_path in log_candidates:
        if log_path.is_file():
            text = log_path.read_text(encoding="utf-8", errors="replace")
            leak_hits.extend(scan_leaks("log:%s" % log_path.name, text, secret_needles))

    # Re-run one official S1 after seed43 to restore and also scan that body already saved.
    extra = {"verdicts_vs_v3": {}, "trace": {}, "rapid": {}, "body_limit": {}}
    for scenario in SCENARIOS:
        # use last official saved body if present, else one fresh call
        sample_path = out_dir / scenario / "run-01.json"
        doc = json.loads(sample_path.read_text(encoding="utf-8")) if sample_path.is_file() else {}
        extra["verdicts_vs_v3"][scenario] = compare_verdicts_to_v3(scenario, doc)
        extra["trace"][scenario] = extract_trace_values(doc)
        extra["rapid"][scenario] = repro_http.rapid_bytes_check(request_json, base, scenario, seed=SEED, n=20)
        if not extra["rapid"][scenario]["all_200"] or not extra["rapid"][scenario]["raw_bytes_identical"]:
            summary["ok"] = False
        # confirm 10-run raw bytes identity already recorded
        if not summary["scenarios"][scenario].get("raw_bytes_identical"):
            summary["ok"] = False
    extra["body_limit"] = repro_http.body_limit_checks(base, jcs_dumps({"scenario": "S1", "seed": 42}))
    if not extra["body_limit"]["ok"]:
        summary["ok"] = False
    summary["extra"] = extra
    summary["leaks"] = leak_hits
    summary["leak_count"] = len(leak_hits)
    summary["finished_at"] = datetime.now(KST).isoformat()
    summary["runs_dir"] = str(out_dir)
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # also copy latest pointer
    (RUNS_DIR / "latest").write_text(str(out_dir) + "\n", encoding="utf-8")
    print("SUMMARY " + str(out_dir / "summary.json"))
    print("LEAKS %s" % len(leak_hits))
    print("OK %s" % summary["ok"])
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
