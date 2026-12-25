# 재녹화 장면별 촬영 지시서

기준은 작업 시작 때 `integration/r21`의 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`다. 재녹화 대상은 [q513 보고서](../q513-report.md)의 장면 09, 장면 10, 장면 11과 `scenes-v2/mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`, `mesh-compare.png`다. 순서와 시작 명령은 [q522 순서표](recording-order-r22-final.md)의 M1 행과 감사 루트 행이다. 자막 문장은 `media/explainer/subtitles-v2.srt`와 `media/explainer/script-v2.md`의 자막 문구다. 장면 길이는 대본 표의 값이다. 동결은 2026-12-09다.

저장소 루트에서 실행한다. `PY`는 `/home/box/gate-venv-t/bin/python`이고 `PYTHONPATH`는 `gateway:.`다. 채팅 서버는 그 프로세스를 띄운 터미널에서 끝내고, 확인한 PID만 종료한다. PNG는 저장소 HTML을 1920×1080으로 찍는다. 이번 지시서는 PNG 파일을 바꾸지 않는다. 기존 PNG는 저장소 밖 `/workspace/kakao-gateway/media/explainer/scenes-v2/`에 있다.

q513이 기존 화면에서 읽은 접두는 gateway `91cb169e`, shared `8ac8b937`, private-B `0c749ace`다. private-A `084e23a8`과 레코드 9 / 30 / 7 / 7은 그때도 현재 핀과 같다. 아래 접두사는 이번 실행에서 화면에 나온 값이다. q522가 적은 M1 앞 8자는 private-A `084e23a8`, gateway `38b467e1`, shared `b9f0cec9`, private-B `2e6bdeba`다. 메모리 지도 카드는 그 해시의 앞 12자를 그린다.

## 장면

| 장면 | 시작 상태 파일 | 실행 명령 | 화면에 보여야 할 루트 접두사 | 자막 문장 | 길이 |
| --- | --- | --- | --- | --- | --- |
| 09 메모리 지도 | `$TAKES/m1/mesh-run.json` | 아래 09 명령. 주소는 `http://127.0.0.1:8766/mesh/?step=1`이고 →로 18단계까지 이동한다. q513이 옛 접두를 본 화면은 단계 4와 단계 11이다. 프레임 문구는 `실행 기록 재생 · 현재 M1 루프백 실행`이다. | 카드 왼쪽부터 개인 A `084e23a8e2c7`, 게이트웨이 `38b467e19b1d`, 공용 `b9f0cec95a7c`, 개인 B `2e6bdebad953`. 감사 건수는 9, 30, 7, 7이다. | 메모리 지도에서 현재 M1 실행의 18단계를 순서대로 본다. 2단계에서 비서 A가 개인 일정을 읽자 owner-A의 taint가 L3로 오릅니다. 3단계에서 그 내용을 공용에 그대로 쓰려다 no_write_down으로 막힙니다. 5단계에서 주인 A가 서명한 뒤에 '화요일 오후 가능'이 공용에 올라갑니다. 8단계부터 11단계까지는 남의 메모리를 읽는 시도부터 차례로 거부됩니다. 자막 파일 30번 큐는 "M3는 양쪽 주인의 서명과 수락 게시가 있어야 성사된다."이다. 대본 마지막 문장은 "M1은 17단계에서 화요일 15시 결과를 표시한다. M3는 양쪽 주인이 서명한 수락 문구가 공용에 게시되면 성사된다."이다. | 34.49초. 02:15.18–02:49.67 |
| 10 나란히 보기 | 장면 09와 같은 `$TAKES/m1/mesh-run.json` | 09와 같은 서버에서 `http://127.0.0.1:8766/mesh/?view=split&step=8`, `step=13`, `step=16`, `step=18`을 연다. q522가 적은 주소는 단계 13과 단계 18이다. 자막이 이름을 적은 단계는 8과 16이다. 프레임 문구는 장면 09와 같다. | 장면 09와 같은 카드 접두 네 개. 감사 건수도 9, 30, 7, 7이다. | 나란히 보기에서는 왼쪽이 컴퓨터 A, 오른쪽이 컴퓨터 B 시점입니다. 8단계에서 비서 B가 개인 A를 읽으려다 not_owner로 거부됩니다. 16단계에서는 주인 B의 승인으로 수락 문구가 공용에 올라갑니다. | 16.91초. 02:49.67–03:06.58 |
| 11 루프백 비교 | `$D/mesh-run.json`, `$D2/mesh-run.json`. 대조 기준은 `mesh/fixtures/m1-state.sample.json` | 아래 11 명령. 터미널 stdout 다음에 `media/explainer/scenes-v2/mesh-compare.html`을 보여 준다. 표 상단 태그는 `M1 실행 기록`이다. | 터미널 JSON 키 순서의 앞 8자는 gateway `38b467e1`, shared `b9f0cec9`, private-A `084e23a8`, private-B `2e6bdeba`다. 화면에는 전체 `sha256:` 값이 나온다. `cmp` 출력은 `same`이다. 비교표 셀은 private-A `sha256:084e23a8…eff088` 같음, gateway `sha256:38b467e1…24d849` 다름, shared `sha256:b9f0cec9…c5bdd3` 다름, private-B `sha256:2e6bdeba…209ffa` 다름이다. | 현재 코드에서 같은 시드로 18단계를 두 번 실행한다. 두 실행의 노드별 감사 루트와 레코드 수가 기준 픽스처와 일치한다. 표는 현재 루트와 레코드 수, 이전 VM 기록과의 일치 여부를 보여 준다. q513은 기존 영상의 03:18 번인 자막이 네 노드가 VM 기록과 같다고 말한다고 적는다. 이번 촬영의 자막은 이 세 문장이다. | 18.21초. 03:06.58–03:24.79 |
| `mesh-term-1.png` | `$D/mesh-run.json`. 화면 파일은 `media/explainer/scenes-v2/mesh-term-1.html` | 아래 term-1 명령. PNG는 그 HTML의 1920×1080 캡처다. 막대 문구는 `터미널 · integration/r21 (716bcf8) · 박스 루프백 재실행`이다. | 장면 11 터미널과 같은 전체 루트. 앞 8자는 gateway `38b467e1`, shared `b9f0cec9`, private-A `084e23a8`, private-B `2e6bdeba`다. 레코드는 30, 7, 9, 7이다. | 현재 코드에서 같은 시드로 18단계를 두 번 실행한다. | 3.0초. 03:08.58–03:11.58. 장면 11 조립에서 `mesh-term-0.png` 2.0초 다음이다. |
| `mesh-term-2.png` | `$D/mesh-run.json`. 화면 파일은 `media/explainer/scenes-v2/mesh-term-2.html` | term-1 명령과 같다. HTML 본문은 `mesh-term-1.html`과 같다. | `mesh-term-1.png`와 같은 전체 루트와 앞 8자다. | `mesh-term-1.png` 행과 같다. | 조립 목록에 없다. q488은 이 HTML이 기존 v2 조립에 없다고 적는다. |
| `mesh-term-3.png` | `$D/mesh-run.json`, `$D2/mesh-run.json`. 화면 파일은 `media/explainer/scenes-v2/mesh-term-3.html` | 아래 11 명령과 같다. PNG는 그 HTML의 1920×1080 캡처다. 막대 문구는 term-1과 같다. | term-1의 전체 루트 다음에 `same`이 보인다. 앞 8자는 장면 11과 같다. | 두 실행의 노드별 감사 루트와 레코드 수가 기준 픽스처와 일치한다. | 6.61초. 03:11.58–03:18.19 |
| `mesh-compare.png` | `media/explainer/scenes-v2/mesh-compare.html`. 표의 숫자의 출처는 `$D/mesh-run.json`과 `mesh/fixtures/m1-state.sample.json`의 대조다. | 아래 11 명령의 `verify_audit`까지 실행하고, 화면은 그 HTML을 1920×1080으로 찍는다. | 장면 11 비교표와 같다. private-A `084e23a8…eff088` 같음, gateway `38b467e1…24d849` 다름, shared `b9f0cec9…c5bdd3` 다름, private-B `2e6bdeba…209ffa` 다름. 하단 문구는 두 실행의 `mesh-run.json` 일치, 단계 판정 18/18, 교차 연결 14개, 감사 검증 오류 0건이다. | 표는 현재 루트와 레코드 수, 이전 VM 기록과의 일치 여부를 보여 준다. | 6.60초. 03:18.19–03:24.79 |

`mesh-term-1.png`의 3.0초와 `mesh-term-0.png`의 2.0초는 저장소 밖 `media/explainer/tools/scenes_v2.py`의 장면 11 부품 길이다. `mesh-term-3.png`와 `mesh-compare.png`의 부품 길이는 그 파일에 없고, 장면 18.21초에서 2.0초와 3.0초를 뺀 나머지를 둘로 나눈 값이다. q488이 비교표 시작을 03:18.19로 적었고, 장면 끝은 대본의 03:24.79다.

q522 감사 행은 M1 검증 다음에 두 B3 `audit_root`도 출력한다. 그 값은 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. q513이 재녹화로 적은 장면 11의 화면은 M1 터미널과 비교표다.

실패 때 q522의 대체 화면은 `mesh/fixtures/m1-state.sample.json`을 지도에 여는 것이다. 이번 실행의 `$TAKES/m1/mesh-run.json`은 그 픽스처와 바이트가 같다.

## 명령

09. 장면 10은 이 서버가 띄운 상태 파일을 그대로 쓴다.

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
TAKES=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1
GATEWAY_MESH_STATE="$TAKES/m1/mesh-run.json" "$PY" web/chat/server.py
```

11. term-1과 term-2는 두 번째 `run_demo`와 `cmp` 앞에서 멈춘다. HTML 프롬프트의 실행 파일 이름은 `python`이다. 아래는 같은 모듈을 venv 파이썬으로 부른다.

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
D=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$D" --seed 42 --run-id m1 --json > /dev/null
"$PY" -m mesh.verify_audit "$D" --expect mesh/fixtures/m1-state.sample.json
D2=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$D2" --seed 42 --run-id m1 --json > /dev/null
cmp "$D/mesh-run.json" "$D2/mesh-run.json" && echo same
```

term-1.

```bash
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
D=$(mktemp -d)
"$PY" -m mesh.run_demo --dir "$D" --seed 42 --run-id m1 --json > /dev/null
"$PY" -m mesh.verify_audit "$D" --expect mesh/fixtures/m1-state.sample.json
```

## 이번 실행에서 읽은 접두사

각 장면의 시작 명령을 저장소 루트에서 한 번 실행했다. 채팅 서버 PID는 장면 09가 1460415, 장면 10이 1461870이다. 화면을 읽은 뒤 그 두 PID만 종료했다. 종료 확인 때 두 프로세스는 없었다. `run_demo`와 `verify_audit`는 종료 코드 0으로 끝났고, 서버 첫 줄은 `모드: 예시(not_configured)`였다.

장면 09는 단계 1, 4, 11에서 카드 문자를 읽었다. 제목은 `단계 1/18 · 개인 일정 2건 저장`, `단계 4/18 · 기밀 해제 요청: 화요일 오후`, `단계 11/18 · 공용 노드에 직접 커밋`이다. 세 화면의 `.node-root`는 `084e23a8e2c7`, `38b467e19b1d`, `b9f0cec95a7c`, `2e6bdebad953`이고 감사 문구는 `감사 9건`, `감사 30건`, `감사 7건`, `감사 7건`이다.

장면 10은 새 임시 디렉터리에서 09 명령을 다시 실행하고 서버를 다시 띄웠다. 나란히 보기 단계 8, 13, 16, 18의 카드 접두사는 장면 09와 같다. 제목은 `단계 8/18 · 비서 B가 개인 A 읽기 시도`, `단계 13/18 · 개인 일정 읽기, owner-B taint L3`, `단계 16/18 · 주인 B 승인 → 공용에 '화요일 오후 3시 수락'`, `단계 18/18 · 비서 A가 개인 B 읽기 시도`다. 장면 09 상태 파일과 장면 10 상태 파일은 서로 같고, 둘 다 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다.

장면 11, `mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`, `mesh-compare.png`의 `verify_audit` stdout JSON은 서로 같다.

```text
{"ok": true, "nodes": {"gateway": {"audit_root": "sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849", "records": 30}, "shared": {"audit_root": "sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3", "records": 7}, "private-A": {"audit_root": "sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088", "records": 9}, "private-B": {"audit_root": "sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa", "records": 7}}, "links": 14, "errors": []}
```

장면 11과 `mesh-term-3.png`의 `cmp` 출력은 `same`이다. `mesh-compare.html`을 연 화면의 셀은 표의 접두사, 같음, 다름과 같다. `mesh-term-1.html`과 `mesh-term-3.html`에 적힌 전체 루트는 위 JSON과 같다.
