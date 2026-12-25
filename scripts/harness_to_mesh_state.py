"""하네스 실행 내보내기를 광장 지도 상태로 변환한다."""

import argparse
from collections import Counter, defaultdict, deque
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "gateway"), str(ROOT)]


HASH8 = re.compile(r"[0-9a-f]{8}")
ROOT_PREFIX = re.compile(r"sha256:[0-9a-f]{9}")
STATUS = ("done", "ready", "waiting_confirm", "blocked")
REASONS = ("ok", "pending_owner_approval", "missing_owner_signature", "no_write_down", "not_owner")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def convert(export):
    """완료 단계의 경로와 공개 감사 판정을 지도 이벤트로 옮긴다."""
    from mesh.common import DECISIONS
    from mesh.harness_plaza import _steps
    from mesh.scenarios.m9_plaza import NODE_ORDER, OWNERS, RUN_ID, TWO_OWNER_RUN_ID

    require(isinstance(export, dict), "내보내기가 JSON 객체 형식에 맞지 않는다.")
    state, audit, seed = (export.get(key) for key in ("state", "audit", "seed"))
    require(isinstance(state, dict) and isinstance(audit, dict),
            "내보내기에 실행 상태 또는 감사 객체가 없다.")
    require(type(seed) is int and type(state.get("seed")) is int and seed == state["seed"],
            "내보내기의 두 시드가 같은 정수가 아니다.")
    owners = state.get("owners")
    require(owners in (list(OWNERS[:2]), list(OWNERS)), "주인 목록이 M9 구성과 다르다.")
    run_id = RUN_ID if len(owners) == 3 else TWO_OWNER_RUN_ID
    require(state.get("run_id") == run_id, "실행 ID가 M9 구성과 다르다.")

    nodes = [node for node in NODE_ORDER if node != "private-C" or len(owners) == 3]
    rows, summary = audit.get("rows"), audit.get("summary")
    require(isinstance(rows, list) and isinstance(summary, dict),
            "감사 행 목록 또는 요약 객체가 없다.")
    roots = summary.get("nodes")
    require(isinstance(roots, dict) and all(
        node in nodes and isinstance(prefix, str) and ROOT_PREFIX.fullmatch(prefix)
        for node, prefix in roots.items()
    ), "감사 루트 요약 형식이 올바르지 않다.")
    links, count, ok = (summary.get(key) for key in ("links", "rows", "ok"))
    require(type(links) is int and links >= 0 and type(count) is int
            and count == len(rows) and type(ok) is bool, "감사 요약값이 올바르지 않다.")

    records = Counter()
    by_operation = defaultdict(deque)
    for row in rows:
        require(isinstance(row, dict), "감사 행이 JSON 객체 형식에 맞지 않는다.")
        node, seq, actor, op = (row.get(key) for key in ("node", "seq", "actor", "op"))
        require(node in nodes and type(seq) is int and seq == records[node]
                and isinstance(actor, str) and isinstance(op, str),
                "감사 행의 노드나 순번 또는 작업 식별자가 올바르지 않다.")
        records[node] += 1
        by_operation[node, actor, op].append(row)

    steps = state.get("steps")
    specs = _steps(len(owners))
    require(isinstance(steps, list) and len(steps) == len(specs),
            "단계 목록이 M9 구성과 다르다.")
    events = []
    pending = []
    for step, spec in zip(steps, specs, strict=True):
        number, machine, actor, origin, target, op, kind, _, _, _, label = spec
        require(isinstance(step, dict) and type(step.get("n")) is int
                and step["n"] == number and step.get("kind") == kind
                and step.get("label") == label and step.get("status") in STATUS,
                "단계 번호나 공개 설명 또는 진행 상태가 올바르지 않다.")
        if step["status"] != "done":
            pending.append(number)
            continue
        require(not pending, "대기 단계 뒤에 완료 단계가 있다.")

        # 개인 노드에는 전달·오염도 보고의 중간 행 뒤에 최종 행이 있다.
        audit_node = target
        audit_actor = actor
        lookup_op = op
        take_last = False
        if op == "declassify.commit":
            audit_node, audit_actor = origin, f"assistant-{machine}"
        elif op == "meetup.propose":
            audit_node = "gateway"
        elif op == "shared.revoke":
            audit_node, audit_actor, lookup_op = "shared", "gateway", "shared.commit"
            take_last = True
        if audit_node.startswith("private-"):
            take_last = True
        matches = by_operation[audit_node, audit_actor, lookup_op]
        row = None
        if matches:
            row = matches.pop() if take_last else matches.popleft()
        event = {
            "step": number, "machine": machine, "actor": actor, "from": origin,
            "to": target, "op": op, "kind": kind, "summary_ko": label,
        }
        if row is not None:
            decision, reason, digest = (row.get(key) for key in ("decision", "reason", "hash8"))
            require(decision in DECISIONS and reason in REASONS
                    and isinstance(digest, str) and HASH8.fullmatch(digest),
                    "단계에 대응하는 공개 감사 판정 형식이 올바르지 않다.")
            event.update(decision=decision, reason_code=reason, node_record_hash=f"sha256:{digest}")
        events.append(event)

    expected_next = pending[0] if pending else None
    require(
        state.get("done") is (not pending) and "next" in state
        and type(state["next"]) is type(expected_next) and state["next"] == expected_next,
        "완료 단계 목록과 다음 단계가 일치하지 않는다.",
    )

    map_nodes = []
    for node in nodes:
        private = node.startswith("private-")
        machine = node[-1] if private else "hub"
        kind = "private" if private else node
        map_nodes.append({
            "id": node, "kind": kind, "machine": machine,
            "owner": f"owner-{machine}" if private else None,
            "label": {"private": "L3_PRIVATE", "shared": "L1_TEAM"}.get(kind),
            "audit_root": roots.get(node), "audit_known": node in roots,
            "records": records[node],
        })

    return {
        "run_id": run_id, "seed": seed, "owners": owners, "nodes": map_nodes,
        "steps": events, "taint": {}, "shared_entries": [],
        "checks": {
            "chains_ok": ok, "links": links, "private_b_records_nonzero": records["private-B"] > 0,
            "hospital_in_shared": "미확인", "hospital_in_audit": "미확인",
        },
    }


def reject_constant(_value):
    raise ValueError("JSON 상수 형식이 올바르지 않다.")


class HelpParser(argparse.ArgumentParser):
    def format_help(self):
        return super().format_help().replace("usage:", "Usage:", 1)


def main():
    parser = HelpParser(usage="%(prog)s --in EXPORT.json --out STATE.json")
    parser.add_argument("--in", dest="source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    def fail(cause, action):
        parser.exit(2, f"{cause}\n{action}\n")

    try:
        raw = args.source.read_text(encoding="utf-8")
    except (OSError, ValueError):
        fail("입력 파일을 UTF-8로 읽을 수 없다.", "내보내기 파일의 경로와 인코딩을 확인한다.")
    try:
        export = json.loads(raw, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        fail("입력 JSON 형식이 올바르지 않다.", "광장 API에서 실행을 다시 내보낸다.")
    try:
        state = convert(export)
    except ValueError as exc:
        fail(str(exc), "광장 API에서 실행을 다시 내보낸다.")

    data = (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    try:
        with NamedTemporaryFile(dir=args.out.parent) as output:
            output.write(data)
            output.flush()
            os.link(output.name, args.out)
    except FileExistsError:
        fail("출력 파일이 이미 있다.", "새 출력 경로를 지정한다.")
    except (OSError, ValueError):
        fail("출력 파일을 쓸 수 없다.", "출력 경로와 쓰기 권한을 확인한다.")


if __name__ == "__main__":
    sys.exit(main())
