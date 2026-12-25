"""LIVE-P471 문서의 서버 없는 명령을 임시 입력으로 실행한다."""

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
README = "README.md"
MESH = "mesh/README.md"
BUILDER = "docs/builder-endpoint-runbook.md"
FREEZE = "docs/freeze-checklist.md"
FREEZE_PY = "/home/box/gate-venv-t/bin/python"

# 여러 줄의 셸 예시는 줄 연결을 푼 형태로 적는다.
COMMANDS = [
    pytest.param(README, 'python gateway/scripts/judge_setup.py --out "$JUDGE_DIR"', "judge", id="judge-setup"),
    pytest.param(README, 'python -m mesh.launch init --out "$D/owner-c" --owner-c', "", id="readme-owner-c"),
    pytest.param(MESH, "python -m mesh.launch init --out <새 묶음 디렉터리> --owner-c", "", id="mesh-owner-c"),
    pytest.param(MESH, "$PY -m mesh.launch init --out /tmp/mesh", "", id="mesh-init"),
    pytest.param(
        MESH,
        "$PY -m mesh.launch init --out /tmp/mesh --host-hub hub.example.ts.net "
        "--host-a a.example.ts.net --host-b b.example.ts.net --scheme https",
        "",
        id="mesh-init-https",
    ),
    pytest.param(
        MESH, "$PY -m mesh.verify_audit /tmp/mesh-demo --expect /tmp/mesh-demo/mesh-run.json",
        "audit", id="mesh-verify-audit",
    ),
    pytest.param(
        MESH, "$PY -m mesh.owner_cli sign-declass --bundle /tmp/mesh/owner-A --proposal /tmp/p.json --out /tmp/a.json",
        "sign-a", id="mesh-sign-a",
    ),
    pytest.param(
        MESH, "$PY -m mesh.owner_cli sign-declass --bundle /tmp/mesh/owner-B --proposal /tmp/pb.json "
        "--out /tmp/ab.json --rule meeting-reply.v1 --slot tue-1500",
        "sign-b", id="mesh-sign-b",
    ),
    pytest.param(BUILDER, r"""rc=$?; printf 'exit=%s\n' "$rc" """.strip(), "status", id="builder-record-status"),
    pytest.param(
        FREEZE, f"{FREEZE_PY} -m pytest gateway/tests/test_docs_property_ids_defined.py "
        "gateway/tests/test_design_docs_property_refs.py -q -n 4", "", id="freeze-property-references",
    ),
    pytest.param(
        FREEZE, f"{FREEZE_PY} -c "
        "'import re, sys; "
        'from collections import Counter, defaultdict; '
        'from pathlib import Path; '
        'lines = Path("security/properties.md").read_text().splitlines(); '
        'cells = [line.split(chr(124), 2)[1].strip().strip("`*") for line in lines if line.startswith(chr(124))] + re.findall(r"^\\*\\*([^*]+)\\*\\*", "\\n".join(lines), re.M); '
        'pattern = re.compile(r"((?:[A-Z][A-Z0-9]*-)*P)([0-9]+)[a-z]?(?:-lite)?"); '
        'matches = [(label, pattern.fullmatch(label)) for cell in cells for label in cell.split("/")]; '
        'counts = Counter(label for label, match in matches if match); '
        'groups = defaultdict(set); '
        '[groups[match[1]].add(int(match[2])) for _, match in matches if match]; '
        'duplicates = {label: count for label, count in sorted(counts.items()) if count > 1}; '
        'gaps = {prefix: [(a + 1, b - 1) for a, b in zip(values, values[1:]) if b - a > 1] for prefix, nums in sorted(groups.items()) if (values := sorted(nums)) and values[-1] - values[0] + 1 != len(values)}; '
        'print("중복", duplicates, "\\n건너뜀", gaps); '
        "sys.exit(bool(duplicates))'",
        "", id='freeze-property-ids',
    ),
    pytest.param(
        FREEZE, f"{FREEZE_PY} -c "
        "'from mesh.common import KEY_RE, RULES, rule_key; "
        'from mesh.shared_node import RESERVED_PREFIXES; '
        'assert RESERVED_PREFIXES == tuple(rule["key_prefix"] for rule in RULES.values()); '
        'assert all(KEY_RE.fullmatch(prefix) for prefix in RESERVED_PREFIXES); '
        'assert all(KEY_RE.fullmatch(slot) and KEY_RE.fullmatch(rule_key(name, slot)) for name, rule in RULES.items() for slot in rule["slots"]); '
        "print(RESERVED_PREFIXES)'",
        "", id='freeze-rule-keys',
    ),
]

# 제외 목록
# README.md
# - cd, venv, source, export, 변수 대입은 성공 시 출력이 없다.
# - pip install은 설치 환경을 바꾸고 패키지 인덱스 또는 미러가 필요하다.
# - repro_10x.sh, M3~M9, B3 x402, ci_scenario_roots.py는 시나리오 본 실행이다.
# - web/*/server.py는 리스너를 열고, endpoint_check.py mcp/demo는 기동한 빌더가 필요하다.
# mesh/README.md
# - cd, export와 PY 대입은 성공 시 출력이 없다.
# - mesh.run_demo와 mesh/tests 전체는 노드를 띄워 실행한다.
# - mesh.node와 launch run의 허브·A 노드는 리스너를 연다.
# - assistant 명령과 launch run의 step/snap/finalize는 실행 중인 노드에 요청한다.
# - launch collect는 M1 전체 18단계 결과와 허브 스냅샷·최종 상태를 모은다.
# - claude mcp add는 로컬 설정을 바꾸고, mcp_adapter는 stdio 서버로 대기한다.
# - Codex TOML은 설정 예시다.
# docs/builder-endpoint-runbook.md
# - endpoint_check.py mcp/demo는 기동한 빌더가 필요하고 demo는 S1을 실행한다.
# docs/freeze-checklist.md
# - FREEZE_BASE·FREEZE_LOG 설정과 제품 경로 비교·git diff --check는 성공 시 출력이 없다.
# - p23은 동결 후보의 커밋 트리 핀을 검사한다. 시험 파일을 커밋하면 그 트리가 바뀐다.
# - RULES 등록 시험은 공용 노드 리스너를 연다.
# - M1, roots, ci_scenario_roots.py, 전체 pytest 및 final4는 시나리오를 실행한다.
# - gitleaks는 별도 실행 파일을 사용하며 이력·작업 트리 크기에 실행 시간이 좌우된다.


def _audit_fixture(root):
    from mesh.common import AuditChain
    from mesh.verify_audit import NODE_DIRS

    nodes = []
    for node, directory in NODE_DIRS.items():
        path = root / directory / "audit.jsonl"
        path.parent.mkdir(parents=True)
        chain = AuditChain(node, "doc-dryrun", path)
        chain.append(op="read", actor=None, decision="allow", reason_code="ok")
        nodes.append({"id": node, "audit_root": chain.root})
    (root / "mesh-run.json").write_text(json.dumps({"nodes": nodes}), encoding="utf-8")


def _sign_fixture(root, owner, rule, slot, filename):
    from mesh.common import RULES, proposal_hash
    from mesh.launch import init

    init(root / "mesh")
    proposal = {
        "owner": f"owner-{owner}", "node": f"private-{owner}", "run_id": "m1",
        "rule_id": rule, "slot": slot, "output_text": next(iter(RULES[rule]["phrases"][slot])), "seq": 1,
    }
    proposal["proposal_hash"] = proposal_hash(proposal)
    (root / filename).write_text(json.dumps({"proposal": proposal}), encoding="utf-8")


@pytest.mark.parametrize(("document", "command", "fixture"), COMMANDS)
def test_live_p471_doc_command(document, command, fixture, tmp_path, monkeypatch):
    source = (REPO / document).read_text(encoding="utf-8")
    source = re.sub(r"\\\n[ \t]*", " ", source)
    cases = re.findall(r"(?P<fence>`+)(?!`)(?P<text>[^\n]+?)(?P=fence)(?!`)", source)
    snippets = [text for _, text in cases]
    snippets.extend(line.split(" #", 1)[0] for line in source.splitlines())
    assert " ".join(command.split()) in {" ".join(item.split()) for item in snippets}, (
        f"{document} 명령이 바뀌었다. {command}"
    )

    cwd = REPO
    monkeypatch.syspath_prepend(str(REPO))
    if fixture == "audit":
        _audit_fixture(tmp_path / "mesh-demo")
    elif fixture == "sign-a":
        _sign_fixture(tmp_path, "A", "slot-availability.v1", "tue-pm", "p.json")
    elif fixture == "sign-b":
        _sign_fixture(tmp_path, "B", "meeting-reply.v1", "tue-1500", "pb.json")

    env = {
        "PATH": os.defpath,
        "HOME": str(tmp_path),
        "PYTHONPATH": f"{REPO / 'gateway'}{os.pathsep}{REPO}",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if fixture == "status":
        argv = ["bash", "-c", f"true\n{command}"]
    else:
        interpreter, *args = shlex.split(command.replace("<새 묶음 디렉터리>", '"$D/owner-c"'))
        assert interpreter in {"python", "$PY", FREEZE_PY, ".venv/bin/python"}
        replacements = {"$D/owner-c": str(tmp_path / "owner-c"), "$JUDGE_DIR": str(tmp_path / "judge")}
        if args[:2] == ["-m", "pytest"]:
            env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_PLUGINS="xdist.plugin")
        argv = [sys.executable]
        for arg in args:
            if arg.startswith("/tmp/"):
                arg = str(tmp_path / arg.removeprefix("/tmp/"))
            argv.append(replacements.get(arg, arg))
    result = subprocess.run(
        argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, timeout=30,
    )
    assert result.returncode == 0, f"{document} {command}\n{result.stdout}"
    assert result.stdout.strip(), f"{document} {command}"
