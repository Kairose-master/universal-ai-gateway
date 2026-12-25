#!/usr/bin/env python3
"""광장 실제 AI 19단계를 실행하고 판정을 표에 기록한다."""

from __future__ import annotations

import argparse
from contextlib import contextmanager, nullcontext
import json
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mesh.harness_plaza import _AUTO_ADAPTERS, _steps
from sdk.assistant_adapters import live_transport
from web.harness.api import RunStore
from web.harness.server import HOST, Server

UNAVAILABLE = "실제 AI 환경 설정을 사용할 수 없다."
KEY_PATTERN = re.compile(r"(?i)\bbearer[ \t]+[^\s|,;]+|\b(?:sk|or)[-_][a-z0-9_-]+")
EXPECTED = {spec[0]: spec[7:9] for spec in _steps(3)}


class SmokeError(Exception):
    """출력 가능한 고정 안내를 담는다."""


class SmokeParser(argparse.ArgumentParser):
    def error(self, message):
        super().error("명령행 옵션과 인수 형식을 확인한다.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TimedStore(RunStore):
    def __init__(self, directory):
        super().__init__(directory)
        self.elapsed = {}

    def advance(self):
        if self.state()["next"] is not None and not any(
            step["confirm_by"] for step in self.state()["steps"]
        ):
            self.started = monotonic()
        return super().advance()

    def _record_step(self, result):
        super()._record_step(result)
        finished = monotonic()
        self.elapsed[result["n"]] = finished - self.started
        self.started = finished


@contextmanager
def local_harness():
    with TemporaryDirectory(prefix="plaza-full-smoke-") as directory:
        store = TimedStore(Path(directory))
        try:
            with Server(0, store) as server:
                worker = Thread(target=server.serve_forever)
                worker.start()
                try:
                    yield f"http://{HOST}:{server.server_port}", store.elapsed
                finally:
                    server.shutdown()
                    worker.join()
        finally:
            store.close()


def redact(text, key):
    return KEY_PATTERN.sub("[마스킹]", text.replace(key, "[마스킹]"))


def cell(text):
    return str(text).replace("\r", " ").replace("\n", " ").replace("|", "&#124;")


def request_api(base, path, timeout, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    call = Request(base + "/plaza/api/" + path, data=body, headers={"Content-Type": "application/json"})
    opener = build_opener(NoRedirect(), ProxyHandler({}))
    try:
        with opener.open(call, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        with error:
            if path == "run" and error.code == 409:
                raise SmokeError(UNAVAILABLE) from None
        raise SmokeError("하네스 API가 요청을 거부했다.") from None


def run(base, elapsed, timeout):
    state = request_api(base, "run", timeout, {"assistant_mode": "live", "owners": 3})
    if state["assistant_mode"] != "live" or not state["live_ai"]["enabled"]:
        raise SmokeError(UNAVAILABLE)
    labels = {step["n"]: step["label"] for step in state["steps"]}
    if list(labels) != list(EXPECTED):
        raise SmokeError("하네스의 19단계 목록을 확인한다.")
    for owner, adapter in zip(state["owners"], _AUTO_ADAPTERS, strict=True):
        request_api(base, "attach", timeout, {"owner": owner, "adapter": adapter})
    results = {}
    remote_elapsed = {}
    started = monotonic()
    # 세 주인의 확인 요청과 빈 advance 응답을 포함해 진행 횟수를 제한한다.
    for _ in range(4 * len(labels)):
        if state["done"]:
            break
        current = next(step for step in state["steps"] if step["n"] == state["next"])
        owner = current["confirm_by"]
        if owner:
            update = request_api(base, "confirm", timeout, {"owner": owner})
        else:
            update = request_api(base, "advance", timeout, {})
        if not update["ok"]:
            raise SmokeError("하네스 단계 진행이 중단됐다.")
        state = update["state"]
        if update["steps"]:
            finished = monotonic()
            timing = f"{finished - started:.3f}"
            if len(update["steps"]) > 1:
                timing = "묶음 " + timing
            for step in update["steps"]:
                number = step["n"]
                if number in results:
                    raise SmokeError("하네스가 같은 단계 결과를 다시 반환했다.")
                results[number] = step
                remote_elapsed[number] = timing
            started = finished
    if not state["done"] or results.keys() != labels.keys():
        raise SmokeError("하네스가 19단계 결과를 모두 반환하지 않았다.")
    return labels, results, elapsed, remote_elapsed


def report(labels, results, elapsed, remote_elapsed, key):
    lines = [
        live_transport.NOTICE, "",
        "| 번호 | 이름 | AI 제안 일치 | 판정 배지 | 시도 횟수 | 소요 초 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    exit_code = 0
    for number, label in labels.items():
        step = results[number]
        decision, reason = step["decision"], step["reason_code"]
        expected = EXPECTED[number]
        if expected[0] == "deny" and decision == "allow":
            exit_code = 4
        elif (decision, reason) != expected and exit_code == 0:
            exit_code = 1

        proposal = "일치"
        badge = {"allow": "허용", "deny": "거부", "pending": "대기"}.get(decision, "알 수 없음")
        if reason == "live_ai_unavailable":
            proposal, badge = "확인 불가", "실패(제공자 오류)"
        elif reason == "invalid_ai_proposal":
            proposal = "불일치"
        if reason and reason != "live_ai_unavailable":
            badge += f" ({reason})"
        timing = f"{elapsed[number]:.3f}" if elapsed is not None else remote_elapsed[number]
        fields = (number, label, proposal, badge, step["live_ai_attempts"]["count"], timing)
        lines.append("| " + " | ".join(cell(redact(str(field), key)) for field in fields) + " |")
    return exit_code, "\n".join(lines) + "\n"


def main(argv=None):
    parser = SmokeParser(description=__doc__)
    parser.add_argument("--base-url")
    parser.add_argument("--models")
    parser.add_argument("--step-timeout", type=float, default=live_transport.DEFAULT_TIMEOUT)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    key = os.environ.get(live_transport.KEY_ENV, "").strip()
    if not key:
        print(UNAVAILABLE, file=sys.stderr)
        return 3
    if not math.isfinite(args.step_timeout) or args.step_timeout <= 0:
        parser.error("시간 제한은 양의 유한값이어야 한다.")
    models = [model.strip() for model in args.models.split(",") if model.strip()] if args.models else []
    if args.models is not None and (not models or args.base_url):
        parser.error("모델 목록은 자체 서버에서 사용할 때 지정한다.")
    if models:
        os.environ["GATEWAY_LLM_MODEL"], *fallback = models
        os.environ["GATEWAY_LLM_MODELS"] = ",".join(fallback)

    try:
        if args.base_url:
            base = args.base_url.rstrip("/")
            parts = urlsplit(base)
            if (parts.scheme not in {"http", "https"} or not parts.hostname
                    or parts.username is not None or parts.query or parts.fragment or key in base):
                raise SmokeError("하네스 기준 주소를 확인한다.")
            harness = nullcontext((base, None))
            timeout = args.step_timeout
        else:
            live_transport.DEFAULT_TIMEOUT = args.step_timeout
            fallback_count = len(live_transport.live_models(os.environ.get("GATEWAY_LLM_MODEL", ""))) - 1
            timeout = len(EXPECTED) * (3 + fallback_count) * (args.step_timeout + 5) + 60
            harness = local_harness()
        with harness as (base, elapsed):
            code, markdown = report(*run(base, elapsed, timeout), key)
        if args.out:
            args.out.write_text(markdown, encoding="utf-8")
        print(markdown, end="")
        return code
    except SmokeError as error:
        print(redact(str(error), key), file=sys.stderr)
        return 3 if str(error) == UNAVAILABLE else 1
    except Exception:
        print("하네스 응답, 시간 제한 또는 보고서 경로를 확인한다.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
