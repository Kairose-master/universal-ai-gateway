"""광장 단계의 도구 제안을 OmniRoute에서 받아 검사한다."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from mesh.common import rule_key
from mesh.harness_plaza import HarnessPlazaRun, _MEETUPS, _auto
from mesh.scenarios import m9_plaza as m9
from sdk.assistant_adapters.live_transport import (
    KEY_ENV, NOTICE, LiveTransport, LiveTransportError, live_configuration, live_models, live_status,
)
from sdk.assistant_adapters.plaza_attach import _create

def _inputs(spec, owners):
    n, machine, _, _, _, op, *_ = spec
    slot = m9.PROFILE_SLOTS[machine]
    if op == "meetup.propose":
        return {"slot": _MEETUPS[n][0]}
    if op == "memory.write":
        return {"key": m9.PROFILE_KEYS[0]}
    if op == "shared.read":
        keys = [rule_key(m9.MEETUP_RULE_ID, m9.MEETUP_SLOT)] if n == 14 else list(m9.PROFILE_KEYS[:owners])
        return {"keys": keys}
    return {"slot": slot}


def _request(owner, n, op, arguments):
    name = op.replace(".", "_")
    properties = {field: {"type": "array" if isinstance(value, list) else "string", "enum": [value]}
                  for field, value in arguments.items()}
    for rule in properties.values():
        if rule["type"] == "array":
            rule["items"] = {"type": "string"}
    function = {"name": name}
    return {
        "messages": [{"role": "system", "content":
                      f"{owner} 비서의 광장 {n}단계다. {name} 도구를 한 번 제안한다. "
                      f"인수는 {json.dumps(arguments, ensure_ascii=False)}다."}],
        "tools": [{"type": "function", "function": {**function, "parameters": {
            "type": "object", "properties": properties, "required": list(arguments),
            "additionalProperties": False,
        }}}],
        "tool_choice": {"type": "function", "function": function},
    }


class _ProposalCheck:
    # 앞 단계가 제안 검증에서 멈추면 필요한 개인 항목, 서명 대상 또는 오염이 없다.
    _requires = {2: 1, 3: 2, 5: 4, 6: 5, 8: 7, 9: 8, 14: 13, 16: 1, 17: 16, 18: 16}

    def __init__(self, base, model):
        self.base = base
        self.models = live_models(model)
        self.attempts = {}
        self.rejected = set()

    def __call__(self, spec, attached):
        n, machine, _, _, _, op, *_ = spec
        owner = f"owner-{machine}"
        adapter = attached[owner]["adapter"]
        arguments = _inputs(spec, len(attached))
        endpoint = LiveTransport(self.base, self.models[0], KEY_ENV, adapter=adapter)
        instance, _ = _create(owner, adapter, {}, transport=endpoint)
        request = _request(owner, n, op, arguments)
        attempts = self.attempts[n] = []
        try:
            response = endpoint.exchange_with_retry(request, self.models[1:], attempts)
            calls = instance.tool_calls(response)
            valid = len(calls) == 1 and calls[0].error is None and (
                calls[0].name, calls[0].arguments
            ) == (op, arguments)
            reason = None if valid else "invalid_ai_proposal"
            if reason:
                attempts[-1] = reason
        except LiveTransportError:
            reason = "live_ai_unavailable"
        if reason is None and self._requires.get(n) in self.rejected:
            reason = "missing_step_prerequisite"
        if reason:
            self.rejected.add(n)
        return reason


class _LivePlazaRun(HarnessPlazaRun):
    def _record_step(self, steps, result):
        attempts = self._proposal_check.attempts.pop(result["n"])
        result["live_ai_attempts"] = {
            "count": len(attempts),
            "errors": [code for code in attempts if code != "ok"],
        }
        super()._record_step(steps, result)


def new_live_run(workdir, seed=42, owners=3) -> HarnessPlazaRun:
    base, model = live_configuration()
    return _LivePlazaRun(workdir, seed, owners, proposal_check=_ProposalCheck(base, model))


def run_live(workdir) -> dict:
    run = new_live_run(workdir)
    try:
        return {**_auto(run), "assistant_mode": "live", "live_ai": live_status(), "notice": NOTICE}
    finally:
        run.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("--auto", action="store_true", required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--dir", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.dir is not None:
            result = run_live(args.dir)
        else:
            with TemporaryDirectory(prefix="harness-plaza-live-") as directory:
                result = run_live(directory)
    except LiveTransportError:
        print("실제 AI 환경 설정을 사용할 수 없다.", file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, sort_keys=True) if args.json else NOTICE)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
