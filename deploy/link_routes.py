"""확인 화면과 감사 조회의 읽기 전용 ASGI 경로.

GET /link/confirm/<id>와 GET /link/audit를 다룬다.
확인과 서명은 기존 CLI가 맡는다. 이 모듈은 저장소에 쓰지 않는다.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from html import escape
from typing import Any

from starlette.types import Receive, Scope, Send

from deploy.builder_messages import LINK_LABELS, LINK_MESSAGES

CONFIRM_PREFIX = "/link/confirm/"
AUDIT_PATH = "/link/audit"
_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
_ACTION_HASH = re.compile(r"^sha256:([0-9a-f]{64})$")
_SAFE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
_NODE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
_PREFIX_VALUE = re.compile(r"^[a-z0-9:]{16}$")
_STATUSES = frozenset({"대기", "확인됨", "거부됨"})
_REJECT_REASONS = frozenset({
    "approval_not_owner",
    "bad_approval_signature",
    "approval_action_hash_mismatch",
    "demo_key_rejected",
})
_HTML = "text/html; charset=utf-8"
_JSON = "application/json; charset=utf-8"
_PREFIX = 16


@dataclass(frozen=True)
class PublicConfirm:
    status: str
    owner: str
    tool: str
    step: str
    hash8: str
    reason: str


def public_id(action_hash: str) -> str | None:
    """행동 해시의 16진수 앞 16자. 본문에는 앞 8자만 싣는다."""
    match = _ACTION_HASH.fullmatch(action_hash)
    if match is None:
        return None
    return match.group(1)[:_PREFIX]


def audit_summary_for_seed(seed: int) -> dict[str, Any]:
    """공식 S1·S2·S3를 읽어 행 수, 체인 검증, 노드별 루트 앞 16자를 만든다."""
    from gateway.audit import verify_chain
    from gateway.demo import SCENARIOS, run

    nodes: dict[str, str] = {}
    rows = 0
    for scenario in SCENARIOS:
        response, gateway = run(scenario, seed, demo_mode=True)
        records = list(gateway.audit.records)
        try:
            root = verify_chain(records)
        except (TypeError, ValueError):
            return {"rows": 0, "ok": False, "nodes": {}}
        if root != gateway.audit.audit_root or response.get("audit_root") != root:
            return {"rows": 0, "ok": False, "nodes": {}}
        nodes[scenario] = root[:_PREFIX]
        rows += len(records)
    return {"rows": rows, "ok": True, "nodes": dict(sorted(nodes.items()))}


def summarize_log(records: list[Mapping[str, Any]], audit_root: str, node: str) -> dict[str, Any]:
    """한 감사 로그의 공개 요약. 체인 검증이 깨지면 행과 루트를 비운다."""
    from gateway.audit import verify_chain

    copied = [dict(record) for record in records]
    try:
        root = verify_chain(copied)
    except (TypeError, ValueError):
        return {"rows": 0, "ok": False, "nodes": {}}
    if root != audit_root:
        return {"rows": 0, "ok": False, "nodes": {}}
    name = node if _NODE.fullmatch(node) else "gateway"
    return {"rows": len(copied), "ok": True, "nodes": {name: root[:_PREFIX]}}


class MemoryReader:
    """시험용 고정 스냅샷. confirm과 audit는 복사만 돌려준다."""

    def __init__(self, confirms: Mapping[str, PublicConfirm], audit: Mapping[str, Any]) -> None:
        self._confirms = dict(confirms)
        self._audit = _audit_copy(audit)

    def confirm(self, public_id_: str) -> PublicConfirm | None:
        return self._confirms.get(public_id_)

    def audit(self) -> dict[str, Any]:
        return _audit_copy(self._audit)


class OfficialReader:
    """데모 표면의 공식 시드 42 감사 요약. 확인 목록은 비어 있다."""

    def confirm(self, public_id_: str) -> PublicConfirm | None:
        del public_id_
        return None

    def audit(self) -> dict[str, Any]:
        from gateway.types import SEED_ONLY

        return audit_summary_for_seed(SEED_ONLY)


class GatewayReader:
    """프로세스 게이트웨이의 대기 저장소와 감사 로그를 읽는다."""

    def __init__(self, gateway: Any) -> None:
        self._gateway = gateway

    def confirm(self, public_id_: str) -> PublicConfirm | None:
        return _index(self._gateway).get(public_id_)

    def audit(self) -> dict[str, Any]:
        log = self._gateway.audit
        node = getattr(self._gateway, "scenario_id", "gateway")
        return summarize_log(list(log.records), log.audit_root, str(node))


def gateway_reader(gateway: Any) -> GatewayReader:
    return GatewayReader(gateway)


def official_reader() -> OfficialReader:
    return OfficialReader()


class LinkApp:
    def __init__(self, reader: Any) -> None:
        self.reader = reader

    def matches(self, path: str) -> bool:
        if path == AUDIT_PATH:
            return True
        if not path.startswith(CONFIRM_PREFIX):
            return False
        ident = path[len(CONFIRM_PREFIX):]
        return bool(ident) and "/" not in ident

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        del receive
        if scope.get("type") != "http":
            return
        path = scope.get("path", "")
        if scope.get("method") != "GET":
            title = LINK_LABELS["audit" if path == AUDIT_PATH else "confirm"]
            body = _page(title, f'<p>{LINK_MESSAGES["get_only"]}</p>')
            await _send(send, 405, body, _HTML, allow=True)
            return
        if path == AUDIT_PATH:
            summary = _audit_copy(self.reader.audit())
            if _wants_json(scope):
                await _send(send, 200, _json(summary), _JSON)
            else:
                await _send(send, 200, render_audit(summary), _HTML)
            return
        if path.startswith(CONFIRM_PREFIX):
            ident = path[len(CONFIRM_PREFIX):]
            if not _ID.fullmatch(ident):
                await _send(send, 404, render_bad_id(), _HTML)
                return
            item = self.reader.confirm(ident)
            status = 200 if item is not None and item.status in _STATUSES else 404
            await _send(send, status, render_confirm(item), _HTML)
            return
        await _send(send, 404, render_bad_id(), _HTML)


def render_confirm(item: PublicConfirm | None) -> bytes:
    title = LINK_LABELS["confirm"]
    outside_chat = LINK_MESSAGES["outside_chat"]
    if item is None or item.status not in _STATUSES:
        body = (
            f"<h1>{title}</h1>"
            f'<p>{LINK_LABELS["status_empty"]}</p>'
            f'<dl><dt>{LINK_LABELS["status"]}</dt><dd>{LINK_LABELS["empty"]}</dd></dl>'
            f'<p>{LINK_MESSAGES["missing"]}</p>'
            f"<p>{outside_chat}</p>"
        )
        return _page(title, body)
    sentence = LINK_MESSAGES[{"대기": "waiting", "확인됨": "confirmed", "거부됨": "rejected"}[item.status]]
    rows = "".join(
        f"<dt>{LINK_LABELS[label]}</dt><dd>{escape(value)}</dd>"
        for label, value in (
            ("status", item.status),
            ("owner", item.owner),
            ("tool", item.tool),
            ("step", item.step),
            ("hash", item.hash8),
            ("reason", item.reason),
        )
    )
    body = f"<h1>{title}</h1><p>{sentence}</p><dl>{rows}</dl><p>{outside_chat}</p>"
    return _page(title, body)


def render_bad_id() -> bytes:
    title = LINK_LABELS["confirm"]
    body = (
        f"<h1>{title}</h1>"
        f'<p>{LINK_MESSAGES["bad_id"]}</p>'
        f'<p>{LINK_MESSAGES["outside_chat"]}</p>'
    )
    return _page(title, body)


def render_audit(summary: Mapping[str, Any]) -> bytes:
    copied = _audit_copy(summary)
    title = LINK_LABELS["audit"]
    chain = LINK_MESSAGES["audit_ok" if copied["ok"] else "audit_failed"]
    count = LINK_MESSAGES["audit_count"].format(count=copied["rows"])
    items = "".join(
        f"<li>{escape(name)} {escape(prefix)}</li>"
        for name, prefix in copied["nodes"].items()
    )
    body = f"<h1>{title}</h1><p>{count}</p><p>{chain}</p><ul>{items}</ul>"
    return _page(title, body)


def _index(gateway: Any) -> dict[str, PublicConfirm]:
    found: dict[str, PublicConfirm] = {}
    ambiguous: set[str] = set()
    for row in gateway.approvals.pending.pending_snapshot():
        item = _from_pending(row)
        if item is not None:
            _put(found, ambiguous, public_id(str(row.get("action_hash"))), item)
    for cap in gateway.approvals.capabilities.all():
        action_hash = getattr(cap, "action_hash", "")
        ident = public_id(action_hash) if isinstance(action_hash, str) else None
        item = _public(
            "확인됨",
            getattr(cap, "approver_id", None),
            getattr(cap, "action", None),
            getattr(cap, "transition_id", None),
            action_hash if isinstance(action_hash, str) else "",
            "ok",
        )
        if ident is not None and item is not None and ident not in found:
            _put(found, ambiguous, ident, item)
    for record in gateway.audit.records:
        if not isinstance(record, Mapping) or record.get("decision") != "deny":
            continue
        reason = record.get("reason_code")
        action_hash = record.get("approval_action_hash")
        if reason not in _REJECT_REASONS or not isinstance(action_hash, str):
            continue
        ident = public_id(action_hash)
        item = _public(
            "거부됨", record.get("owner_id"), record.get("tool"),
            record.get("transition_id"), action_hash, str(reason),
        )
        if ident is not None and item is not None and ident not in found:
            _put(found, ambiguous, ident, item)
    return found


def _from_pending(row: object) -> PublicConfirm | None:
    if not isinstance(row, Mapping):
        return None
    kind = row.get("kind")
    if kind == "t2":
        reason = "pending_owner_approval"
    elif kind == "declassify":
        reason = "held_pending_declassification"
    else:
        return None
    action_hash = row.get("action_hash")
    if not isinstance(action_hash, str):
        return None
    return _public(
        "대기", row.get("resource_owner"), row.get("tool"),
        row.get("transition_id"), action_hash, reason,
    )


def _public(status: str, owner: object, tool: object, step: object,
            action_hash: str, reason: str) -> PublicConfirm | None:
    if public_id(action_hash) is None:
        return None
    if not all(isinstance(value, str) and _SAFE.fullmatch(value) for value in (owner, tool, step)):
        return None
    if reason not in {"pending_owner_approval", "held_pending_declassification", "ok"} | _REJECT_REASONS:
        return None
    return PublicConfirm(status, owner, tool, step, action_hash.removeprefix("sha256:")[:8], reason)


def _put(found: dict[str, PublicConfirm], ambiguous: set[str],
         ident: str | None, item: PublicConfirm) -> None:
    if ident is None or ident in ambiguous:
        return
    if ident in found:
        ambiguous.add(ident)
        del found[ident]
        return
    found[ident] = item


def _audit_copy(summary: Mapping[str, Any]) -> dict[str, Any]:
    nodes = summary.get("nodes")
    copied = dict(nodes) if isinstance(nodes, Mapping) else {}
    safe = {
        name: prefix
        for name, prefix in copied.items()
        if isinstance(name, str) and _NODE.fullmatch(name)
        and isinstance(prefix, str) and _PREFIX_VALUE.fullmatch(prefix)
    }
    rows = summary.get("rows")
    return {
        "rows": rows if type(rows) is int and rows >= 0 else 0,
        "ok": summary.get("ok") is True,
        "nodes": dict(sorted(safe.items())),
    }


def _page(title: str, body: str) -> bytes:
    document = (
        "<!doctype html>\n"
        '<html lang="ko">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        f"<title>{escape(title)}</title>\n"
        "</head>\n"
        "<body>\n"
        f"{body}\n"
        "</body>\n"
        "</html>\n"
    )
    return document.encode("utf-8")


def _json(summary: Mapping[str, Any]) -> bytes:
    return json.dumps(
        _audit_copy(summary), ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")


def _wants_json(scope: Scope) -> bool:
    for name, value in scope.get("headers") or ():
        if name.lower() != b"accept":
            continue
        text = value.decode("latin-1", "replace")
        for part in text.split(","):
            if part.split(";", 1)[0].strip().lower() == "application/json":
                return True
    return False


async def _send(send: Send, status: int, body: bytes, content_type: str, *, allow: bool = False) -> None:
    headers = [
        (b"content-type", content_type.encode("ascii")),
        (b"content-length", str(len(body)).encode("ascii")),
        (b"cache-control", b"no-store"),
        (b"x-content-type-options", b"nosniff"),
    ]
    if allow:
        headers.append((b"allow", b"GET"))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


def _usage() -> str:
    return "usage: python -m deploy.link_routes\n확인 화면과 감사 조회는 빌더 프로세스가 연결한다.\n"


def main() -> None:
    if sys.argv[1:] == ["--help"]:
        print(_usage(), end="")
        return
    raise SystemExit(_usage())


if __name__ == "__main__":
    main()
