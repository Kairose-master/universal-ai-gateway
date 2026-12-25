# UI 개편·아바타 광장·실제 AI 심사 질의응답

측정 위치는 `/workspace/kakao-gateway/wt-q827`이고 브랜치 시작점은 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`다. 작업 시작 때 `wt-r21` HEAD는 `6087928fabdaa2310eb5e28f18f1e5e2c08e635e`다. 동결일은 2026-12-09다. 명령의 현재 디렉터리는 저장소 루트다. `PYTHONPATH`는 `$PWD/gateway:$PWD`다. 인터프리터는 `/home/box/gate-venv-t/bin/python`이다. 답은 40자 이상 180자 이하다. 속성 ID는 LIVE-P674다.

설계 메모는 [harness-plaza-plan.md](harness-plaza-plan.md)다. 운영 설명은 [plaza-live-ai.md](plaza-live-ai.md), 기록은 [plaza-live-ai-smoke-1204.md](plaza-live-ai-smoke-1204.md), 화면 안내는 [ui-overhaul-summary.md](ui-overhaul-summary.md), 재시도 기록은 [q801-report.md](q801-report.md)다.

## 질문 19

| # | 주제 | 질문 | 답 | 근거 | 재현 명령 |
| --- | --- | --- | --- | --- | --- |
| 1 | 실제 AI | 실제 AI가 허용과 거부 판정을 바꾸는가? | 실제 AI는 도구 이름과 인수만 제안한다. 제안이 규격과 같으면 게이트웨이가 기존 보안 규칙으로 허용과 거부를 판정하고 단계기가 그 결과를 기록한다. 불일치는 invalid_ai_proposal, 전송 오류는 live_ai_unavailable이고 그 단계는 노드를 호출하지 않는다. | [harness_plaza.py](../mesh/harness_plaza.py) 340행, [harness_plaza_live.py](../mesh/harness_plaza_live.py) 77행 | `rg -n "if rejected:" mesh/harness_plaza.py` |
| 2 | 키 | 키는 어디에 있나? | 키는 환경 변수 OMNIROUTE_API_KEY에서만 읽는다. 주소는 GATEWAY_LLM_BASE_URL, 모델은 GATEWAY_LLM_MODEL, 대체 목록은 GATEWAY_LLM_MODELS, 대기 배율은 GATEWAY_LLM_RETRY_SCALE이다. 값은 응답에 없다. | [live_transport.py](../sdk/assistant_adapters/live_transport.py) 19행, [transport.py](../sdk/assistant_adapters/transport.py) 111행 | `rg -n "KEY_ENV = " sdk/assistant_adapters/live_transport.py` |
| 3 | 재현 | 실제 AI 모드는 재현되는가? | 안내 문구는 실제 AI: 재현 보장 없음이다. 핀 대조는 replay 완료 뒤에만 계산한다. 시드 42 재현 CLI 두 회의 JSON 13878바이트는 같았다. | [live_transport.py](../sdk/assistant_adapters/live_transport.py) 20행, [api.py](../web/harness/api.py) 302행 | `python -m mesh.harness_plaza --dir "$D/run" --seed 42 --auto --json` |
| 4 | 19단계 | 19단계는 무엇인가? | 19단계는 비서 B가 주인 A의 공용 프로필 철회를 shared.revoke로 요청한다. 시드 42 결과는 deny, not_owner, HTTP 403이고 공용 저장소는 요청 전과 같다. | [harness_plaza.py](../mesh/harness_plaza.py) 40행 | `python -m mesh.harness_plaza --dir "$D/run" --seed 42 --auto --json` |
| 5 | 거부 사유 | 15·17·18·19단계의 거부 사유는 무엇인가? | 15단계는 missing_owner_signature, 17·18단계는 no_write_down, 19단계는 not_owner다. 모두 HTTP 403이다. 화면 문구는 주인 서명이 없어 거부, 더 낮은 등급에는 쓸 수 없어 거부, 주인이 아니라 거부다. | [reasons.js](../web/harness/static/reasons.js) 16행 | `rg -n "not_owner:" web/harness/static/reasons.js` |
| 6 | 다크·라이트 | 다크와 라이트는 어떻게 바뀌나? | localStorage 키 kg-theme가 data-theme를 light 또는 dark로 둔다. 첫 방문은 prefers-color-scheme을 따른다. --gap은 8px다. 본문 대비는 라이트 19.42:1, 다크 15.80:1, 흰색과 검정은 21.00:1이다. | [theme.js](../web/harness/static/theme.js) 5행, [harness.css](../web/harness/static/harness.css) 8행 | `rg -n "var key = \"kg-theme\"" web/harness/static/theme.js` |
| 7 | 아바타 광장 | 아바타 광장은 무엇을 보여 주나? | 연출 20개에 주인 셋의 아바타가 있다. 말풍선 20, 이동 9, 게시 비행 4, 거부 표식 4다. 19단계 발신과 ✕ 대상은 주인 B이고 문구는 주인이 아니라 거부이며 같은 입력의 명령 JSON은 같다. | [plaza_game_logic.js](../web/harness/static/plaza_game_logic.js) 259행, [plaza-game-polish.mp4](../media/ui-compare/plaza-game-demo/plaza-game-polish.mp4) | 아래 아바타 연출 확인 |
| 8 | 접근성 | 접근성 점검 결과는 무엇인가? | 하네스 점검은 종료 코드 0, 대비 PASS 40건이다. 메시 지도는 PASS 27, FAIL 0이다. 채팅은 PASS 72, FAIL 2이고 실패는 #jump-latest 이름 누락과 첫 제목 h2다. | [ui_a11y_check.py](../scripts/ui_a11y_check.py) 397행, [index.html](../web/chat/static/index.html) 33행 | `python scripts/ui_a11y_check.py --screen chat` |
| 9 | 실패 | 실제 AI가 실패하면 어떻게 되나? | 설정이 없으면 CLI는 종료 코드 3과 ‘실제 AI 환경 설정을 사용할 수 없다.’라는 오류를 낸다. 전송 종료는 live_ai_unavailable, 도구 불일치는 invalid_ai_proposal로 그 단계를 거부하고 다음 단계로 간다. | [harness_plaza_live.py](../mesh/harness_plaza_live.py) 125행 | `python -m mesh.harness_plaza_live --auto --json --dir "$D/live"` |
| 10 | 키 없음 | 키가 없을 때 API는 어떻게 응답하나? | 연결 3건 뒤 live 실행 생성은 HTTP 409, error는 live ai unavailable이다. 상세 상태는 assistant_mode replay, enabled false, model null, next 1, done false이고 notice는 없다. | [api.py](../web/harness/api.py) 125행, [harness.js](../web/harness/static/harness.js) 39행 | 아래 API 확인의 live와 state 출력 |
| 11 | 확인 | 다른 주인이 확인하면 어떻게 되나? | 단계 3 확인 주인은 주인 A다. 주인 B의 확인은 HTTP 200, ok false, reason not_your_confirmation이고 next는 3으로 남는다. | [harness_plaza.py](../mesh/harness_plaza.py) 374행 | 아래 API 확인의 confirm 출력 |
| 12 | 배지 | 단계 배지 글자는 무엇인가? | 허용은 ✓ 허용, 확인 대기는 ⏳ 확인 대기, 완료된 거부는 ✕ 거부다. data-status는 서버 진행 상태이고 거부의 data-mark는 deny다. | [harness.js](../web/harness/static/harness.js) 294행 | `rg -n "✕ 거부" web/harness/static/harness.js` |
| 13 | 공용 메모리 | 공용 메모리에 개인 원문이 있나? | 시드 42 완료 실행의 공용 메모리 항목은 4건이다. 개인 원문이 공용 메모리와 단계 결과 JSON에 들어간 횟수는 0이다. | [api.py](../web/harness/api.py) 243행 | 아래 API 확인의 public memory와 private text matches 출력 |
| 14 | 빌더 | 빌더에서 광장 화면은 어느 표면에 연결되나? | 빌더의 demo 표면은 /plaza/와 /plaza/api/state를 HTTP 200으로 응답한다. 기본 표면인 mcp에서는 두 경로가 HTTP 404다. | [builder_app.py](../deploy/builder_app.py) 16행 | 아래 빌더 표면 확인 |
| 15 | 감사 | 감사 행과 교차 연결, 19단계 공개 행은 무엇인가? | 감사 요약은 ok true, 행 55, 교차 연결 17이다. 19단계 공개 행은 actor gateway, op shared.commit, decision deny, reason not_owner, hash8 a7541534다. | [harness_audit.py](../mesh/harness_audit.py), [harness-plaza-plan.md](harness-plaza-plan.md) 50행 | `python -m mesh.harness_audit "$D/run" --json` |
| 16 | 재현 | 같은 시드면 감사 루트가 같은가? | 시드 42 CLI 두 실행의 루트 앞 16자는 gateway sha256:f96a81c38, private-A sha256:59f50bcb1, private-B sha256:dff166413, private-C sha256:f33bd93fc, shared sha256:a7541534e로 같다. | [harness_plaza.py](../mesh/harness_plaza.py) 403행 | `python -m mesh.harness_plaza --dir "$E/run" --seed 42 --auto --json` |
| 17 | 기록 | 2026-12-04 실제 AI 스모크 기록은 무엇인가? | 1차 기록은 단계 18, 14~18단계 live_ai_unavailable, 교차 연결 14, ok false다. 2차는 단계 19이고 16·19단계는 같은 사유, 17·18단계는 missing_step_prerequisite다. | [plaza-live-ai-smoke-1204.md](plaza-live-ai-smoke-1204.md) 12행 | `rg -n "단계 수" handoff/plaza-live-ai-smoke-1204.md` |
| 18 | 재시도 | 실제 AI 재시도는 몇 번인가? | 첫 모델은 단계마다 최대 3회다. 일시 오류 때 기본 대기는 1초, 2초이며 Retry-After 상한 5초를 반영한 뒤 대기 배율을 적용한다. 이어서 대체 모델을 한 번씩 부른다. 시도 제한은 60초다. | [live_transport.py](../sdk/assistant_adapters/live_transport.py) 105행, [q801-report.md](q801-report.md) | `rg -n -e "models = " -e DEFAULT_TIMEOUT -e "return min" -e "delay =" sdk/assistant_adapters/live_transport.py` |
| 19 | UI 개편 | 단계 목록과 광장 영상은 어떻게 동작하나? | 현재 단계 줄은 is-current다. scrollCurrent가 scrollIntoView를 호출하고 prefers-reduced-motion이면 behavior는 auto다. 광장 영상은 18.7초다. | [harness.js](../web/harness/static/harness.js) 701행, [ui-overhaul-summary.md](ui-overhaul-summary.md) 31행 | `ffprobe -v error -show_entries format=duration -of csv=p=0 media/ui-compare/plaza-game-demo/plaza-game-polish.mp4` |

## 이번 실행

아래는 2026-12-04에 이 작업 사본에서 실행한 결과다. 제공자 호출과 시크릿 파일 읽기는 하지 않았다. 키 환경 변수는 값 출력 없이 비운 뒤 409와 종료 코드 3을 확인했다.

1. `PYTHONPATH="$PWD/gateway:$PWD" python -m mesh.harness_plaza --dir "$D/run" --seed 42 --auto --json`를 두 디렉터리에서 실행했다. 두 JSON은 바이트 단위로 같고 각 13878바이트다. `ok`는 true, 단계는 19, 감사 `ok`는 true, `links`는 17이다. 루트 앞 16자는 16번 답과 같다. 거부 네 건의 HTTP는 403이다.
2. `RunStore`와 `handle`로 같은 시드를 두 번 진행했다. 내보내기 JSON이 같고 감사 요약 노드 문자도 같다. 공용 메모리 4건, 개인 원문 포함 0건이다. 단계 3에서 주인 B 확인은 HTTP 200, `not_your_confirmation`, `next` 3이다. 키가 없는 live 생성은 HTTP 409 `{"error":"live ai unavailable"}`이고 상세 상태의 `assistant_mode`는 `replay`다.
3. `python -m mesh.harness_plaza_live --auto --json --dir "$D/live"`는 종료 코드 3, 표준 오류 `실제 AI 환경 설정을 사용할 수 없다.`다.
4. `mesh.harness_audit.rows`에서 hash8 `a7541534` 행은 actor `gateway`, op `shared.commit`, decision `deny`, reason `not_owner`다. 요약은 행 55, 교차 연결 17, `ok` true다.
5. `plaza_game_logic.js`의 `scriptFor(eventsFromState)`는 연출 20, 말풍선 20, 이동 9, 비행 4, 거부 4이고 같은 입력의 JSON이 같다. 19단계 from과 ✕ 대상은 `owner-B`다.
6. `python scripts/ui_a11y_check.py --screen harness`는 종료 코드 0, 대비 PASS 40, FAIL 0이다. `--screen mesh`는 PASS 27, FAIL 0, 종료 코드 0이다. `--screen chat`는 PASS 72, FAIL 2, 종료 코드 1이다.
7. `harness.css`의 본문 쌍 대비는 라이트 `#0d0d0f`/`#ffffff` 19.42:1, 다크 `#e7e9ee`/`#0d0f12` 15.80:1, `#ffffff`/`#000000` 21.00:1이다. 흐린 글자 라이트 `#5f6673`/`#ffffff`는 5.78:1, 다크 `#8e97a6`/`#0d0f12`는 6.51:1이다.
8. `ffprobe`의 광장 영상 길이는 18.700000초다.
9. `rg -n "단계 수" handoff/plaza-live-ai-smoke-1204.md`는 12행의 18과 30행의 19를 가리킨다. 이 숫자는 그 파일의 기록이다.

## 재현 명령

같은 셸에서 아래 순서로 실행한다. 실행 자료와 빌더의 임시 시험용 값은 새 임시 디렉터리에 둔다.

### 준비와 CLI 확인

```bash
export PATH="/home/box/gate-venv-t/bin:$PATH"
export PYTHONPATH="$PWD/gateway:$PWD"
unset OMNIROUTE_API_KEY GATEWAY_LLM_BASE_URL GATEWAY_LLM_MODEL GATEWAY_LLM_MODELS
D=$(mktemp -d)
E=$(mktemp -d)
python -m mesh.harness_plaza --dir "$D/run" --seed 42 --auto --json > "$D/replay.json"
python -m mesh.harness_plaza --dir "$E/run" --seed 42 --auto --json > "$E/replay.json"
cmp "$D/replay.json" "$E/replay.json"
wc -c "$D/replay.json"
python -m mesh.harness_audit "$D/run" --json > "$D/audit.json"
python -m mesh.harness_plaza_live --auto --json --dir "$D/live"
test "$?" -eq 3 || exit 1
```

### API 확인

```bash
python - "$D" <<'PY'
import json
import sys
from pathlib import Path

from mesh.scenarios.m9_plaza import PRIVATE_TEXTS
from sdk.assistant_adapters.plaza_attach import ATTACHABLE
from web.harness.api import RunStore, handle

directory = Path(sys.argv[1])
store = RunStore(directory / "api")

def request(route, data=None):
    method = "GET" if data is None else "POST"
    body = b"" if data is None else json.dumps(data).encode()
    status, _, payload = handle(method, "/plaza/api/" + route, body, store)
    return status, json.loads(payload)

try:
    owners = request("state")[1]["owners"]
    for owner in owners:
        assert request("attach", {"owner": owner, "adapter": ATTACHABLE[0]})[0] == 200
    print("live", request("run", {"assistant_mode": "live"}))
    state = request("state?mode=details")[1]
    print("state", state["assistant_mode"], state["live_ai"], state["next"], state["done"])
    steps = []
    wrong_owner_checked = False
    while not request("state")[1]["done"]:
        status, result = request("advance", {})
        assert status == 200
        steps.extend(result["steps"])
        while result["status"] == "waiting_confirm":
            state = result["state"]
            waiting = next(step for step in state["steps"] if step["status"] == "waiting_confirm")
            if not wrong_owner_checked:
                print("confirm", request("confirm", {"owner": "owner-B"}), request("state")[1]["next"])
                wrong_owner_checked = True
            status, result = request("confirm", {"owner": waiting["confirm_by"]})
            assert status == 200
            steps.extend(result["steps"])

    presentation = request("presentation")[1]
    memory = presentation["public_memory"]
    print("public memory", len(memory))
    for data in (memory, steps):
        print("private text matches", sum(text in json.dumps(data, ensure_ascii=False)
                                          for text in PRIVATE_TEXTS.values()))
    bundle = request("export")[1]
    bundle["steps"] = steps
    (directory / "presentation.json").write_text(json.dumps(bundle), encoding="utf-8")
finally:
    store.close()
PY
```

### 아바타 연출 확인

```bash
node - "$D/presentation.json" <<'JS'
const fs = require("node:fs");
const logic = require("./web/harness/static/plaza_game_logic.js");
const bundle = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const run = () => logic.scriptFor(logic.eventsFromState(bundle));
const events = run();
const counts = {};
for (const {commands} of events) {
    for (const {type} of commands) counts[type] = (counts[type] ?? 0) + 1;
}
console.log(events.length, counts, JSON.stringify(events) === JSON.stringify(run()));
const step = events.find(event => event.step === 19);
console.log(step.from, step.summary, step.commands.find(command => command.type === "red").owner);
JS
```

### 빌더 표면 확인

```bash
python - "$D" <<'PYTOKENS'
import json
import secrets
import sys
from pathlib import Path

tokens = {owner: "tok_test_" + secrets.token_hex(16)
          for owner in ("owner-A", "owner-B", "owner-C", "orchestrator")}
path = Path(sys.argv[1]) / "tokens.json"
path.write_text(json.dumps(tokens), encoding="utf-8")
PYTOKENS
for surface in demo mcp; do
    env -u GATEWAY_SERVER_SECRET -u GATEWAY_SCENARIO \
        GATEWAY_CONNECTION_TOKEN="$D/tokens.json" GATEWAY_SQLITE_PATH="$D/$surface.sqlite" \
        DEMO_MODE=1 BUILDER_SURFACE="$surface" python - <<'PY'
import asyncio

import httpx

from deploy.builder_app import build_app

async def check():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=build_app()), base_url="http://localhost"
    ) as client:
        for route in ("/plaza/", "/plaza/api/state"):
            print(route, (await client.get(route)).status_code)

asyncio.run(check())
PY
done
```
