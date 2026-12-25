"""review-7 후속(fix/review-6 d46895c): L6-1 깊이 상한, L6-2 감사 도구명, I6-1 nonce 형식 점검. 결정적.

tests/live/ 사본에 넣어 실행. 원본 저장소 불변.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

from adapters.mcp_tools import ToolInputError, dispatch
from gateway.audit import verify_chain
from gateway.types import CANARY_TOKEN, DEMO_TOKENS
from tests.live.test_live_review2 import (  # noqa: F401
    LIVE_OWNER_PUBKEYS, LIVE_CLEAR_SCENARIO, _live, _chain_ir, _bundle, _envelope, _nonces_used, _not_installed, TOKEN, MSG, URL, R,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import owner_approve  # noqa: E402

OUT = {}


def rec(name, value):
    OUT[name] = value
    print(f"\nATTACK10 {name} => {value}")


def _depth(v):
    """컨테이너 깊이. 최상위 dict = 1."""
    best, stack = 0, [(v, 1)]
    while stack:
        x, d = stack.pop()
        if isinstance(x, (dict, list)):
            best = max(best, d)
            stack.extend((c, d + 1) for c in (x.values() if isinstance(x, dict) else x))
    return best


def _ir_with_depth(total, kind="list"):
    """최상위 IR 포함 총 컨테이너 깊이가 total이 되도록 process.name에 중첩을 넣는다."""
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    base = _depth(ir)  # 보통 3(nodes→node→args/in…)
    need = total - 2   # ir(1) → process(2) → name(3..)
    assert need >= 1 and base <= total
    leaf = "x"
    for i in range(need):
        if kind == "list" or (kind == "mixed" and i % 2 == 0):
            leaf = [leaf]
        else:
            leaf = {"k": leaf}
    ir["process"]["name"] = leaf
    assert _depth(ir) == total, (_depth(ir), total)
    return ir


# ================================================================ L6-1 깊이 상한
@pytest.mark.parametrize("kind", ["list", "dict", "mixed"])
@pytest.mark.parametrize("total", [63, 64, 65, 66, 1000, 100_000])
def test_l61_depth_three_gateway_entrypoints(kind, total):
    ir = _ir_with_depth(total, kind)
    res = {}
    gw = _live(); n0 = len(gw.audit.records)
    try:
        res["prepare"] = dispatch(gw, TOKEN, "gw.plan.prepare", {"ir": ir})["reason_code"]
    except BaseException as e:  # noqa: BLE001
        res["prepare"] = f"exc:{type(e).__name__}"
    res["prepare.audit+"] = len(gw.audit.records) - n0
    n1 = len(gw.audit.records)
    try:
        res["propose"] = dispatch(gw, TOKEN, "gw.plan.propose", {"ir": ir})["reason_code"]
    except ToolInputError:
        res["propose"] = "ToolInputError"
    except BaseException as e:  # noqa: BLE001
        res["propose"] = f"exc:{type(e).__name__}"
    res["propose.audit+"] = len(gw.audit.records) - n1
    gw2 = _live(); n2 = len(gw2.audit.records)
    try:
        args = {"ir": ir}
        if total <= 64:
            args.update({"signatures": _bundle(ir), "envelopes": [_envelope(gw2, ir, "depth-probe-nonce-0001")]})
        res["load"] = dispatch(gw2, TOKEN, "gw.plan.load", args)["reason_code"]
    except BaseException as e:  # noqa: BLE001
        res["load"] = f"exc:{type(e).__name__}"
    res["load.audit+"] = len(gw2.audit.records) - n2
    res["load.installed"] = not _not_installed(gw2)
    res["load.nonces"] = _nonces_used(gw2)
    rec(f"l61.{kind}.{total}", res)
    assert not any(str(v).startswith("exc:") for v in res.values()), "RecursionError 등 미변환 예외"
    if total <= 64:
        assert res["prepare"] == "ok" and res["load"] == "ok"
    else:
        assert res["prepare"] == "schema_violation" and res["prepare.audit+"] == 0
        assert res["propose"] == "ToolInputError" and res["propose.audit+"] == 1
        assert res["load"] == "schema_violation" and res["load.audit+"] == 1
        assert not res["load.installed"] and res["load.nonces"] == 0


@pytest.mark.parametrize("total", [64, 65, 100_000])
def test_l61_owner_approve_entrypoints(total):
    ir = _ir_with_depth(total)
    res = {}
    for name, fn in (("local_plan", lambda: owner_approve._local_plan(ir)),
                     ("build_load_args", lambda: owner_approve.build_load_args(ir, [])),
                     ("review_t2", lambda: owner_approve.review_t2(
                         {k: None for k in owner_approve.PENDING_KEYS} | {"ir_hash": "x"}, ir,
                         call={"tool": "gw.message.send", "transition_id": "MSG", "idempotency_key": "k", "args": MSG}))):
        try:
            fn(); res[name] = "ok"
        except ValueError as e:
            res[name] = f"ValueError:{str(e)[:40]}"
        except BaseException as e:  # noqa: BLE001
            res[name] = f"exc:{type(e).__name__}"
    rec(f"l61.owner_approve.{total}", res)
    assert not any(v.startswith("exc:") for v in res.values())
    if total > 64:
        assert all("nesting depth" in v for v in res.values())


@pytest.mark.parametrize("where", ["browser.args", "envelope", "signatures", "envelopes-list", "approval"])
def test_l61_deep_non_ir_fields(where):
    """IR 밖 필드의 10만 단계 중첩: RecursionError 재현 불가인지."""
    deep = "x"
    for _ in range(100_000):
        deep = [deep]
    gw = _live()
    ir = _chain_ir([("MSG", "gw.message.send", MSG)]) if where == "approval" else _chain_ir([("QUOTE", "gw.browser.act", URL)])
    if where in ("browser.args", "approval"):
        assert dispatch(gw, TOKEN, "gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                        "envelopes": [_envelope(gw, ir, "deep-field-nonce-0001")]})["reason_code"] == "ok"
    n0, m0 = len(gw.audit.records), gw.marking
    args = {"browser.args": ("gw.browser.act", {"transition_id": "QUOTE", "args": {"url": deep}}),
            "approval": ("gw.message.send", {"transition_id": "MSG", "args": MSG, "idempotency_key": "deep-appr",
                                             "approval": {"x": deep}}),
            "envelope": ("gw.plan.load", {"ir": ir, "signatures": _bundle(ir), "envelope": {"x": deep},
                                          "envelope_signature": {"x": deep}}),
            "signatures": ("gw.plan.load", {"ir": ir, "signatures": {"signatures": deep},
                                            "envelopes": [_envelope(gw, ir, "deep-field-nonce-0002")]}),
            "envelopes-list": ("gw.plan.load", {"ir": ir, "envelopes": deep})}[where]
    try:
        r = dispatch(gw, TOKEN, *args)["reason_code"]
    except ToolInputError:
        r = "ToolInputError"
    except BaseException as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec(f"l61.deep-field.{where}", (r, len(gw.audit.records) - n0, gw.marking == m0, gw.browser.calls,
                                     gw.connectors.message.count))
    assert not r.startswith("exc:") and gw.browser.calls == 0 and gw.connectors.message.count == 0


def test_l61_owner_cli_deep_file(tmp_path, capsys):
    """오너 CLI 입력 파일이 아주 깊을 때(파서 단계)."""
    p = tmp_path / "ir.json"; p.write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")
    try:
        owner_approve._read_json(p); r = "ok"
    except ValueError as e:
        r = f"ValueError:{type(e).__name__}"
    except BaseException as e:  # noqa: BLE001
        r = f"exc:{type(e).__name__}"
    rec("l61.owner-cli.read_json.deep", r)
    # 정보: main()은 ValueError만 잡는다. RecursionError면 서명 없이 비정상 종료(fail-closed)
    from owner_approve import main
    out = tmp_path / "o.json"
    q = tmp_path / "p.json"; q.write_text("{}", encoding="utf-8")
    k = tmp_path / "k.json"; k.write_text("{}", encoding="utf-8")
    try:
        rc = main(["plan", "--yes", "--prepare", str(q), "--ir", str(p), "--key", str(k), "--out", str(out)])
    except BaseException as e:  # noqa: BLE001
        rc = f"exc:{type(e).__name__}"
    rec("l61.owner-cli.main.deep", (rc, out.exists()))
    assert not out.exists()


# ================================================================ L6-2 감사 도구명
TOOLS = {
    "5000x": "x" * 5000,
    "newline": "gw.browser.act\n{\"decision\":\"allow\"}",
    "ctrl": "gw\x00\x07\x1b[31m\x7f",
    "korean": "결제도구" * 20,
    "rtl-zw": "gw\u202e\u200b\u2066evil",
    "ascii64": "a" * 64,
    "ascii65": "a" * 65,
    "backslash": "\\" * 40,
    "surrogate": "gw\ud800x",
    "emoji": "💳" * 70,
    "canary-at-50": "x" * 50 + CANARY_TOKEN,
    "token-at-50": "x" * 50 + DEMO_TOKENS["owner-B"],
    "token-at-0": DEMO_TOKENS["owner-B"] + "y" * 10,
}


@pytest.mark.parametrize("key", list(TOOLS))
def test_l62_tool_name_audit(key):
    tool = TOOLS[key]
    gw = _live()
    with pytest.raises(ToolInputError):
        dispatch(gw, TOKEN, tool, {})
    record, = gw.audit.records
    preview = record["tool"]
    blob = json.dumps(gw.audit.records, ensure_ascii=False)
    h = "sha256:" + hashlib.sha256(tool.encode("utf-8", "surrogatepass")).hexdigest()
    printable = all(c.isprintable() for c in preview)
    leaked_token = [t for t in DEMO_TOKENS.values() if t[:12] in blob] + ([CANARY_TOKEN[:12]] if CANARY_TOKEN[:12] in blob else [])
    raw_in_log = len(tool) > 64 and tool in blob
    rec(f"l62.{key}", {"preview": preview[:70], "len": len(preview), "printable": printable,
                       "hash_ok": record["args_hash"] == h, "raw_in_log": raw_in_log, "token_prefix_in_log": leaked_token,
                       "chain": verify_chain(gw.audit.records) if callable(verify_chain) else "?"})
    assert len(preview) <= 64 and printable and record["args_hash"] == h and not raw_in_log
    assert record["reason_code"] == "schema_violation"


def test_l62_chain_over_many_malformed():
    gw = _live()
    for key, tool in TOOLS.items():
        with pytest.raises(ToolInputError):
            dispatch(gw, TOKEN, tool, {})
    ok = verify_chain(gw.audit.records)
    rec("l62.chain-13", (len(gw.audit.records), ok, gw.audit.audit_root[:20]))
    assert ok in (True, None) or ok


def test_l62_known_tool_names_unchanged():
    """정상 도구 이름의 형식 오류는 이름 그대로(64자 이하·출력 가능)."""
    gw = _live()
    with pytest.raises(ToolInputError):
        dispatch(gw, TOKEN, "gw.browser.act", {"transition_id": 5})
    r, = gw.audit.records
    rec("l62.known-tool", (r["tool"], r["args_hash"][:15]))
    assert r["tool"] == "gw.browser.act"


# ================================================================ I6-1 nonce 형식
NONCES = {"15": "a" * 15, "16": "a" * 16, "128": "a" * 128, "129": "a" * 129, "NUL": "a" * 16 + "\x00",
          "hangul": "a" * 16 + "한", "space": "a" * 16 + " ", "dot": "a" * 16 + ".", "slash": "a" * 16 + "/",
          "plus": "a" * 16 + "+", "eq": "a" * 16 + "=", "newline": "a" * 16 + "\n", "lead-newline": "\n" + "a" * 16,
          "fullwidth": "ａ" * 16, "dash-us": "-_" * 8, "digits": "0" * 16, "tab": "a" * 16 + "\t"}


@pytest.mark.parametrize("key", list(NONCES))
def test_i61_nonce_format(key):
    gw = _live(); ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    r = dispatch(gw, TOKEN, "gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                                              "envelopes": [_envelope(gw, ir, NONCES[key])]})["reason_code"]
    rec(f"i61.{key}", (r, _nonces_used(gw), len(gw.audit.records)))
    expect_ok = key in ("16", "128", "dash-us", "digits")
    assert (r == "ok") is expect_ok and _nonces_used(gw) == int(expect_ok)


def test_i61_case_sensitive_distinct(monkeypatch, tmp_path):
    """대소문자만 다른 nonce는 다른 nonce로 취급(같은 DB). 같은 값 재사용은 거부."""
    monkeypatch.setenv("GATEWAY_SQLITE_PATH", str(tmp_path / "shared.sqlite3"))
    ir = _chain_ir([("MSG", "gw.message.send", MSG)])
    res = []
    for nonce in ("CaseNonceABCDEFGH", "casenonceabcdefgh", "CaseNonceABCDEFGH"):
        gw = _live()
        res.append(dispatch(gw, TOKEN, "gw.plan.load", {"ir": ir, "signatures": _bundle(ir),
                                                         "envelopes": [_envelope(gw, ir, nonce)]})["reason_code"])
    rec("i61.case", res)
    assert res == ["ok", "ok", "plan_nonce_reused"]
