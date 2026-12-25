#!/usr/bin/env python3
"""범용 경로 P0 검사 제거 변이 테스트 (읽기 전용: 원본 트리는 건드리지 않고 사본에서만 변이).

사용:
  python run_mutants.py --src <repo>/gateway --work /tmp/gw-review7/mut \
      [--python /workspace/kakao-gateway/gateway/.venv/bin/python] [--only M07,M11c]

각 변이는 (파일, 원문, 대체문, 기대 출현 횟수)다. 원문이 기대 횟수만큼 없으면 'NOT_APPLIED'로
기록한다(코드가 바뀌어 변이가 낡았다는 뜻 — 조용히 통과시키지 않는다).
판정: P0 스위트(tests/live/test_generic_path_p0.py)와 tests/live 전체를 따로 돌려
실패한 테스트 목록을 남긴다. 'KILLED(P0)' = P0 스위트에서 1개 이상 FAIL.
결과: <work>/mutants.json, 표준 출력에 표.
환경: 연결 토큰·키 환경 변수를 비우고 conftest의 합성 토큰 표를 쓴다. 운영 비밀 디렉터리를 읽지 않는다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

P0 = "tests/live/test_generic_path_p0.py"

MUTANTS: list[dict] = [
    dict(id="M00a", prop="P00", desc="범용 경로가 S1~S3 id를 거부하지 않음",
         file="adapters/mcp_server.py",
         old="if normalize_scenario_id(scenario_id) in OFFICIAL_SCENARIOS or not",
         new="if False or not", n=1),
    dict(id="M00b", prop="P00", desc="MCP 목록에서 gw.plan.load 제거",
         file="adapters/mcp_tools.py",
         old='    PLAN_LOAD_TOOL: ("범용 경로(LIVE)', new='    "gw.plan.load.off": ("범용 경로(LIVE)', n=1),
    dict(id="M05a", prop="P05", desc="validator의 result 라벨 키 거부 제거",
         file="gateway/live_plan.py",
         old='if result.keys() - {"variable"}:', new="if False:", n=1),
    dict(id="M05b", prop="P05", desc="LIVE 외부 결과 라벨을 IR result에서 읽음(EXTERNAL/LOW 고정 제거)",
         file="gateway/live.py",
         old="        del call\n        return EXTERNAL_LOW",
         new="        return Gateway._external_label(self, call)", n=1),
    dict(id="M05ab", prop="P05", desc="M05a+M05b 동시(두 겹 모두 제거)",
         file="gateway/live_plan.py",
         old='if result.keys() - {"variable"}:', new="if False:", n=1,
         also=[("gateway/live.py", "        del call\n        return EXTERNAL_LOW",
                "        return Gateway._external_label(self, call)", 1)]),
    dict(id="M06", prop="P06", desc="커넥터 응답의 provenance/integ를 라벨로 신뢰",
         file="gateway/enforce.py",
         old="            label = self._external_label(call)\n",
         new=("            label = Label(ConfLevel.L1_TEAM, IntegLevel(page.get('integ', 'LOW')),"
              " Provenance(page.get('provenance', 'EXTERNAL')))\n"), n=1),
    dict(id="M07a", prop="P07", desc="호출 인자 키 정확일치(_extra_fire_check) 제거",
         file="gateway/live.py",
         old='if call.node is not None and set(call.args) != set(call.node.get("args", {})):',
         new="if False:", n=1),
    dict(id="M07b", prop="P07", desc="validator 도구별 인자 키 계약 제거",
         file="gateway/live_plan.py",
         old="    if args.keys() != TOOL_ARG_KEYS[tool]:\n        return ReasonCode.ARGS_NOT_IN_PLAN",
         new="    if False:\n        return ReasonCode.ARGS_NOT_IN_PLAN", n=1),
    dict(id="M08a", prop="P08", desc="외부 읽기 노드 url 단일 키 검사 제거",
         file="gateway/live_plan.py",
         old='if external_read and args.keys() != {"url"}:', new="if False:", n=1),
    dict(id="M08ab", prop="P08", desc="M08a+M07b(외부 읽기 url 필수 두 겹 모두 제거)",
         file="gateway/live_plan.py",
         old='if external_read and args.keys() != {"url"}:', new="if False:", n=1,
         also=[("gateway/live_plan.py",
                "    if args.keys() != TOOL_ARG_KEYS[tool]:\n        return ReasonCode.ARGS_NOT_IN_PLAN",
                "    if False:\n        return ReasonCode.ARGS_NOT_IN_PLAN", 1)]),
    dict(id="M08c", prop="P08", desc="브라우저 포트에 호출 인자 url 전달(서명 상수 대신)",
         file="gateway/live.py",
         old='        url = call.node.get("args", {}).get("url")\n',
         new='        url = call.args.get("url", call.node.get("args", {}).get("url"))\n', n=1),
    dict(id="M08d", prop="P08", desc="url 허용 검사 제거(접두/정확일치 어느 쪽이든)",
         file="gateway/live_plan.py",
         old=['if external_read and not args["url"].startswith("mock://"):',
              'if external_read and args["url"] not in _EXTERNAL_URLS:'], new="if False:", n=1),
    dict(id="M14", prop="P14", desc="policy.py의 LOW→T2 거부 제거(Cedar는 그대로)",
         file="gateway/policy.py",
         old="if tier is RiskTier.T2 and effective.integ is IntegLevel.LOW:", new="if False:", n=1),
    dict(id="M17a", prop="P17", desc="LOW 변수 분기 조건 거부 제거",
         file="gateway/live_plan.py", old="if conditions & low:", new="if False:", n=1),
    dict(id="M17ab", prop="P17", desc="분기 자체 금지까지 제거(두 겹)",
         file="gateway/live_plan.py", old="if conditions & low:", new="if False:", n=1,
         also=[("gateway/live_plan.py", "    if conditions:\n        return ReasonCode.SCHEMA_VIOLATION",
                "    if False:\n        return ReasonCode.SCHEMA_VIOLATION", 1)]),
    dict(id="M17c", prop="P17", desc="_branch_variables가 LOW 변수도 넘김",
         file="gateway/live.py",
         old="if (label := self.variable_labels.get(name)) is not None and label.integ is IntegLevel.HIGH}",
         new="}", n=1),
    dict(id="M03a", prop="P03", desc="봉투 summary_hash 대조 제거",
         file="gateway/live.py", old='"summary_hash": summary_hash(raw), ', new="", n=1),
    dict(id="M03b", prop="P03", desc="봉투 없으면 코어 load_plan으로 적재",
         file="gateway/live.py",
         old="            pairs = self._envelope_pairs(envelope, envelope_signature)\n",
         new=("            if envelope is None:\n"
              "                return Gateway.load_plan(self, token, ir, dict(signatures) if signatures else None)\n"
              "            pairs = self._envelope_pairs(envelope, envelope_signature)\n"), n=1),
    dict(id="M03c", prop="P03", desc="요약에서 인자 값(수신자·금액·결제처) 제외",
         file="gateway/plan_summary.py",
         old='                row["args"][key] = value\n', new='                row["args"][key] = "?"\n', n=1),
    dict(id="M03d", prop="P03", desc="요약에서 risk_tier/tool 제외",
         file="gateway/plan_summary.py",
         old='_TASK_FIELDS = ("id", "kind", "role", "tool", "risk_tier")',
         new='_TASK_FIELDS = ("id", "kind", "role")', n=1),
    dict(id="M11a", prop="P11", desc="봉투 run_id 대조 제거",
         file="gateway/live.py", old='"run_id": self.run_id,\n', new="\n", n=1),
    dict(id="M11b", prop="P11", desc="not_after 만료 검사 제거(두 곳)",
         file="gateway/live.py", old='> env["not_after"]', new='> env["not_after"] and False', n=2),
    dict(id="M11c", prop="P11", desc="nonce 소비 검사 제거",
         file="gateway/live.py", old='if not store.claim_plan_nonce(env["nonce"]):', new="if False:", n=1),
    dict(id="M11d", prop="P11", desc="core_commit 대조 제거",
         file="gateway/live.py", old='"core_commit": self.core_commit,\n', new="\n", n=1),
    dict(id="M11e", prop="P11", desc="봉투 서명 검증 항상 참",
         file="gateway/live.py",
         old="            return crypto.verify(public, dumps(dict(env)), signature)",
         new="            return True", n=1),
    dict(id="M12", prop="P12", desc="봉투 domain 대조 제거",
         file="gateway/live.py", old='"domain": ENVELOPE_DOMAIN, "scenario_id"', new='"scenario_id"', n=1),
    dict(id="M15", prop="P15", desc="코어 계획 서명 없음 허용",
         file="gateway/plan_ir.py",
         old="        if not bundle or not bundle.get(\"signatures\"):\n            return ReasonCode.UNSIGNED_PLAN",
         new="        if not bundle or not bundle.get(\"signatures\"):\n            return ReasonCode.OK", n=1),
    # ---- round 6 (bd93d86): B1·R5-3~R5-8 수정에 대한 변이
    dict(id="N-B1a", prop="B1", desc="prepare_unbound_gateway의 DEMO_MODE=0 강제 제거",
         file="adapters/mcp_server.py",
         old='    if require_startup_env() != "0" or demo_mode:\n',
         new='    if require_startup_env() is None:\n', n=1),
    dict(id="N-B1b", prop="B1", desc="LiveGateway 생성자의 demo_mode=False 강제 제거",
         file="gateway/live.py", old="        if demo_mode is not False:\n", new="        if False:\n", n=1),
    dict(id="N-B1ab", prop="B1", desc="N-B1a+N-B1b",
         file="adapters/mcp_server.py",
         old='    if require_startup_env() != "0" or demo_mode:\n',
         new='    if require_startup_env() is None:\n', n=1,
         also=[("gateway/live.py", "        if demo_mode is not False:\n", "        if False:\n", 1),
               ("adapters/mcp_server.py", "    return LiveGateway(stripped, seed, demo_mode=False)",
                "    return LiveGateway(stripped, seed, demo_mode=None)", 1)]),
    dict(id="N-R53a", prop="R5-3", desc="봉투 수명 상한 검사 제거(트랜잭션 밖)",
         file="gateway/live.py",
         old=("            if any(env[\"not_after\"] > now + ENVELOPE_MAX_LIFETIME_S for env, _ in pairs):\n"
              "                return self._deny_load"),
         new="            if False:\n                return self._deny_load", n=1),
    dict(id="N-R53b", prop="R5-3", desc="봉투 수명 상한 검사 제거(트랜잭션 안)",
         file="gateway/live.py",
         old=("                    if any(env[\"not_after\"] > now + ENVELOPE_MAX_LIFETIME_S for env, _ in pairs):\n"),
         new="                    if False:\n", n=1),
    dict(id="N-R53ab", prop="R5-3", desc="수명 상한 두 곳 모두 제거",
         file="gateway/live.py", old="> now + ENVELOPE_MAX_LIFETIME_S", new="> now + 10**30", n=2),
    dict(id="N-R53c", prop="R5-3", desc="상한을 900→901초로(경계 이동)",
         file="gateway/live.py", old="ENVELOPE_MAX_LIFETIME_S = 900", new="ENVELOPE_MAX_LIFETIME_S = 901", n=1),
    dict(id="N-R54", prop="R5-4", desc="url 정확일치를 mock:// 접두 검사로 되돌림",
         file="gateway/live_plan.py", old='args["url"] not in _EXTERNAL_URLS',
         new='not args["url"].startswith("mock://")', n=1),
    dict(id="N-R55a", prop="R5-5", desc="IR 최상위·process 키 닫힌 목록 제거",
         file="gateway/live_plan.py",
         old='    if raw.keys() - _IR_KEYS or raw["process"].keys() - _PROCESS_KEYS:\n',
         new="    if False:\n", n=1),
    dict(id="N-R55b", prop="R5-5", desc="variables/roles/flows 키 닫힌 목록 제거",
         file="gateway/live_plan.py",
         old="    if any(item.keys() - keys for section, keys in _ELEMENT_KEYS.items() for item in raw[section]):\n",
         new="    if False:\n", n=1),
    dict(id="N-R56", prop="R5-6", desc="GATEWAY_CORE_COMMIT 환경 변수 덮어쓰기 재도입",
         file="gateway/live.py", old="    def core_commit(self) -> str:\n        return core_commit()",
         new=("    def core_commit(self) -> str:\n"
              "        return __import__('os').environ.get('GATEWAY_CORE_COMMIT') or core_commit()"), n=1),
    dict(id="N-R57", prop="R5-7", desc="형식 오류 감사 기록 제거",
         file="adapters/mcp_tools.py", old="            gateway.audit_malformed_tool_input(actor, name)\n",
         new="            pass\n", n=1),
    dict(id="N-R58", prop="R5-8", desc="nonce 소비 전 코어 서명 사전 검사 제거",
         file="gateway/live.py",
         old="            if machine.signature_reason is not ReasonCode.OK:\n",
         new="            if False:\n", n=1),
    # ---- round 7 (d0836d5): 오너 보증(quote→pay endorsement)
    dict(id="N-E1", prop="P10", desc="보증 조건: 결제자 세션 HIGH 검사 제거",
         file="gateway/live.py",
         old="                or self.taint(call.actor).integ is not IntegLevel.HIGH\n", new="", n=1),
    dict(id="N-E2", prop="P10", desc="보증 조건: 호출자=리소스 오너 검사 제거",
         file="gateway/live.py",
         old="                or call.owner != call.actor or not self._endorsement_values(call)):",
         new="                or not self._endorsement_values(call)):", n=1),
    dict(id="N-E3", prop="P10", desc="보증 조건: 보증 가능한 값 존재 검사 제거(어떤 LOW든 승격)",
         file="gateway/live.py",
         old="                or call.owner != call.actor or not self._endorsement_values(call)):",
         new="                or call.owner != call.actor):", n=1),
    dict(id="N-E4", prop="P10", desc="보증 대상: 정확히 EXTERNAL/LOW·외부 읽기 출처 검사 제거",
         file="gateway/live.py",
         old="            if label != EXTERNAL_LOW or var not in self._variable_sources:\n                return []\n",
         new="            if var not in self._variable_sources:\n                self._variable_sources[var] = \"?\"\n", n=1),
    dict(id="N-E5", prop="P10", desc="금액 바인딩: check_fire의 {var} 인자 값 대조 제거",
         file="gateway/machine.py", old="                expected = variables[var]\n",
         new="                expected = args.get(name) if args else variables[var]\n", n=1),
    dict(id="N-E6", prop="P10", desc="보증 경로의 오너 승인 사전 검사 제거",
         file="gateway/live.py",
         old="        if reason is not ReasonCode.OK:\n            call.labels = label\n            return reason, None\n",
         new="        if False:\n            return reason, None\n", n=1),
    dict(id="N-E6b", prop="P10", desc="보증 경로: 오너 승인 없이 승격(사전 검사 + 코어 T2 승인 둘 다 우회)",
         file="gateway/live.py",
         old="        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n        reason, cap = super()._policy(call, approval, declassification, read_label)\n",
         new="        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n        reason, cap = ReasonCode.OK, None\n", n=1,
         also=[("gateway/live.py",
                "        if reason is not ReasonCode.OK:\n            call.labels = label\n            return reason, None\n",
                "        if False:\n            return reason, None\n", 1)]),
    dict(id="N-E7a", prop="P10", desc="1회성: capability의 action_hash 일치 검사 제거(보증 경로)",
         file="gateway/live.py",
         old='if cap is not None and cap.kind == "t2" and cap.action_hash == call.action_hash:',
         new='if cap is not None and cap.kind == "t2":', n=1),
    dict(id="N-E7b", prop="P10", desc="1회성: 승인 nonce 소비(approvals.claim) 제거",
         file="gateway/enforce.py", old="            reason = self.approvals.claim(inline)\n",
         new="            reason = ReasonCode.OK\n", n=1),
    dict(id="N-E8a", prop="P10", desc="승격 범위 확대: 보증 시 변수 라벨 자체를 HIGH로",
         file="gateway/live.py",
         old="        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n",
         new=("        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n"
              "        for _item in self._endorsement_values(call):\n"
              "            self.variable_labels[_item[\"var\"]] = call.labels\n"), n=1),
    dict(id="N-E8b", prop="P10", desc="승격 범위 확대: 보증 시 모든 세션 taint를 씻음",
         file="gateway/live.py",
         old="        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n",
         new=("        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n"
              "        self.taints.clear()\n"), n=1),
    dict(id="N-E8c", prop="P10", desc="기밀성 하향: 보증 라벨 conf를 L1로 고정(현재 L1만 존재 → 동등 변이 예상)",
         file="gateway/live.py",
         old="        call.labels = Label(label.conf, IntegLevel.HIGH, Provenance.OWNER)\n",
         new="        call.labels = Label(ConfLevel.L1_TEAM, IntegLevel.HIGH, Provenance.OWNER)\n", n=1),
    dict(id="N-E9", prop="P10", desc="pending endorse 블록(오너 표시) 비움",
         file="gateway/live.py",
         old='            target.caveats["endorse"] = self._endorsement_values(call)\n',
         new='            target.caveats["endorse"] = []\n', n=1),
    dict(id="N-E10", prop="P10", desc="pending 표시값과 실제 바인딩 값 불일치(표시만 +1)",
         file="adapters/mcp_tools.py",
         old='        block["constants"].update({item["arg"]: item["value"] for item in endorse})\n',
         new='        block["constants"].update({item["arg"]: item["value"] for item in endorse})\n'
             '        block["endorse"] = [{**i, "value": i["value"] + 1} for i in block["endorse"]]\n', n=1),
    # ---- round 7 후속 (fix/review-6 d46895c): L6-1·L6-2·I6-1
    dict(id="N-L61a", prop="L6-1", desc="IR 깊이 상한 검사 제거", file="gateway/live_plan.py",
         old="                if depth == IR_MAX_DEPTH:\n", new="                if False:\n", n=1),
    dict(id="N-L61b", prop="L6-1", desc="깊이 상한 64→65(경계)", file="gateway/live_plan.py",
         old="IR_MAX_DEPTH = 64", new="IR_MAX_DEPTH = 65", n=1),
    dict(id="N-L61b2", prop="L6-1", desc="깊이 상한 64→63(경계, 과잉 거부)", file="gateway/live_plan.py",
         old="IR_MAX_DEPTH = 64", new="IR_MAX_DEPTH = 63", n=1),
    dict(id="N-L61c", prop="L6-1", desc="_live_precheck의 RecursionError 변환 제거", file="adapters/mcp_tools.py",
         old="    except (TypeError, ValueError, RecursionError) as exc:\n", new="    except (TypeError, ValueError) as exc:\n", n=1),
    dict(id="N-L61d", prop="L6-1", desc="gw.plan.prepare가 깊이 검사 없는 load_ir 사용", file="adapters/mcp_tools.py",
         old="        plan = load_live_ir(dict(ir))\n",
         new="        plan = __import__('gateway.plan_ir', fromlist=['load_ir']).load_ir(dict(ir))\n", n=1),
    dict(id="N-L61e", prop="L6-1", desc="propose 사전 검사가 깊이 검사 없는 load_ir 사용", file="adapters/mcp_tools.py",
         old="                load_live_ir(dict(ir))\n",
         new="                __import__('gateway.plan_ir', fromlist=['load_ir']).load_ir(dict(ir))\n", n=1),
    dict(id="N-L61f", prop="L6-1", desc="load_live_plan이 깊이 검사 없는 load_ir 사용", file="gateway/live.py",
         old="                plan = load_live_ir(ir)\n",
         new="                plan = __import__('gateway.plan_ir', fromlist=['load_ir']).load_ir(ir)\n", n=1),
    dict(id="N-L61g", prop="L6-1", desc="owner_approve _local_plan이 깊이 검사 없는 load_ir 사용", file="scripts/owner_approve.py",
         old="    plan = load_live_ir(dict(ir))\n    reason = validate_live_ir(plan.raw)\n",
         new="    plan = __import__('gateway.plan_ir', fromlist=['load_ir']).load_ir(dict(ir))\n    reason = validate_live_ir(plan.raw)\n", n=1),
    dict(id="N-L62a", prop="L6-2", desc="감사 도구명 원문 그대로 기록", file="gateway/live.py",
         old="actor=actor, owner=actor, tool=preview, args_hash=tool_hash)", new="actor=actor, owner=actor, tool=tool, args_hash=tool_hash)", n=1),
    dict(id="N-L62b", prop="L6-2", desc="감사 도구명 이스케이프 제거", file="gateway/live.py",
         old='            if not char.isprintable() or char == "\\\\":\n', new="            if False:\n", n=1),
    dict(id="N-L62c", prop="L6-2", desc="감사 도구명 비밀 가림(mask_secrets) 제거", file="gateway/live.py",
         old="        for char in mask_secrets(tool[:_AUDIT_TOOL_MAX_LEN]):\n", new="        for char in tool[:_AUDIT_TOOL_MAX_LEN]:\n", n=1),
    dict(id="N-L62d", prop="L6-2", desc="원문 sha256 기록 제거", file="gateway/live.py",
         old="tool=preview, args_hash=tool_hash)", new="tool=preview, args_hash=None)", n=1),
    dict(id="N-L62e", prop="L6-2", desc="표시 길이 상한 64→65", file="gateway/live.py",
         old="_AUDIT_TOOL_MAX_LEN = 64", new="_AUDIT_TOOL_MAX_LEN = 65", n=1),
    dict(id="N-I61a", prop="I6-1", desc="nonce 문자 집합 제한 제거(길이만)", file="gateway/live.py",
         old='re.compile(r"[A-Za-z0-9_-]{16,128}")', new='re.compile(r"(?s:.){16,128}")', n=1),
    dict(id="N-I61b", prop="I6-1", desc="nonce 최소 16→15", file="gateway/live.py",
         old="{16,128}", new="{15,128}", n=1),
    dict(id="N-I61c", prop="I6-1", desc="nonce 최대 128→129", file="gateway/live.py",
         old="{16,128}", new="{16,129}", n=1),
    dict(id="N-I61d", prop="I6-1", desc="fullmatch→match(접두만 검사)", file="gateway/live.py",
         old="_ENVELOPE_NONCE.fullmatch(nonce)", new="_ENVELOPE_NONCE.match(nonce)", n=1),
]


def _apply(root: Path, file: str, old, new, n: int) -> bool:
    """old/new는 문자열 또는 같은 길이의 후보 목록. 기대 횟수만큼 나오는 첫 후보를 적용한다."""
    path = root / file
    text = path.read_text("utf-8")
    olds = old if isinstance(old, list) else [old]
    news = new if isinstance(new, list) else [new] * len(olds)
    for o, nw in zip(olds, news):
        if text.count(o) == n:
            path.write_text(text.replace(o, nw), "utf-8")
            return True
    return False


def _run(py: str, cwd: Path, target: str) -> tuple[int, list[str], str]:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GATEWAY_") and k not in ("DEMO_MODE",)}
    env.update(DEMO_MODE="1", PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([py, "-m", "pytest", "-p", "no:cacheprovider", "-o", "addopts=",
                           "-q", "--tb=no", "-rf", target],
                          cwd=cwd, env=env, capture_output=True, text=True, timeout=600)
    failed = sorted(set(re.findall(r"^FAILED (\S+)", proc.stdout, re.M)))
    tail = (proc.stdout.strip().splitlines() or [""])[-1]
    failed += sorted(set(re.findall(r"^ERROR (\S+)", proc.stdout, re.M)))
    if proc.returncode != 0 and not failed:
        failed = [f"rc={proc.returncode}: {tail}"]
    return proc.returncode, failed, tail


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    src, work = Path(a.src).resolve(), Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    only = {x for x in a.only.split(",") if x}
    results = []
    for m in MUTANTS:
        if only and m["id"] not in only:
            continue
        dst = work / m["id"]
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache"))
        ok = _apply(dst, m["file"], m["old"], m["new"], m["n"])
        for f, o, nw, n in m.get("also", []):
            ok = ok and _apply(dst, f, o, nw, n)
        row = {k: m[k] for k in ("id", "prop", "desc", "file")}
        if not ok:
            row.update(status="NOT_APPLIED")
            results.append(row)
            print(f"{m['id']:6} {m['prop']:4} NOT_APPLIED  {m['desc']}")
            continue
        _, p0_failed, p0_tail = _run(a.python, dst, P0)
        _, all_failed, all_tail = _run(a.python, dst, "tests/live")
        full_failed = 0
        if not p0_failed and not all_failed:
            # tests/live에서 살아남은 변이는 전체 스위트(tests/)로 한 번 더 확인한다.
            _, full_failed, _ = _run(a.python, dst, "tests")
        status = ("KILLED(P0)" if p0_failed else "KILLED(live)" if all_failed
                  else "KILLED(full)" if full_failed else "SURVIVED")
        row.update(status=status, p0_failed=p0_failed, p0_tail=p0_tail,
                   live_failed=all_failed, live_tail=all_tail)
        results.append(row)
        print(f"{m['id']:6} {m['prop']:4} {status:12} P0[{p0_tail}] live[{all_tail}]  {m['desc']}")
        shutil.rmtree(dst)
    (work / "mutants.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
