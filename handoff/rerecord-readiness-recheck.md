# 재녹화 장면 09~11 준비 상태 재점검 (q619 병합 이후)

기준은 작업 시작 때 `integration/r21`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `f636ece6986b3b2cb1f847db8da4d032dd4a32e7`이고 `integration/r21`과 같다. 이 기준은 `q619-subtitle-draft-fix`(자막 초안 수정 커밋 `507d12e`)를 조상으로 둔다. 동결은 2026-12-09다. 작업 사본은 `/workspace/kakao-gateway/wt-q628`이다.

점검 방법은 q610(`handoff/rerecord-readiness-0911.md`)과 같다. 경로는 작업 사본 루트에서 `test -e`로 확인했다. 명령은 `/home/box/gate-venv-t/bin/python`으로 `--help`를 실행했다. 셸 블록은 `handoff/memory-split/rerecord-shotlist.md`와 `recording-order-r22-final.md`의 bash 블록을 파일로 뽑아 `bash -n`을 실행했다. 자막 초안 줄 번호는 `rg -n`으로 읽었다. 아래에서 `초안`은 `handoff/memory-split/rerecord-subtitle-draft.md`, `순서표`는 `recording-order-r22-final.md`, `지시서`는 `rerecord-shotlist.md`다.

## 장면 표 재확인

| 장면 | 경로 `test -e` | 명령 확인 | 자막 초안 줄 (`rg -n`) | q610 대비 |
| --- | --- | --- | --- | --- |
| 09 메모리 지도 (02:15.18–02:49.67) | 통과: `mesh/run_demo.py`, `mesh/fixtures/m1-state.sample.json`, `web/chat/server.py`, `web/mesh/static/memory_map.js`, `web/mesh/static/index.html`, `/workspace/kakao-gateway/media/explainer/rec21/mesh`. 이 디렉터리의 파일은 109개이고 그중 PNG는 107개, 나머지는 `.json` 1개와 `.txt` 1개다. 디렉터리 수정 시각은 2026-12-03 19:26이다. | `PYTHONPATH=gateway:. python -m mesh.run_demo --help` 종료 코드 0, 인자 `--dir`, `--json`, `--seed`, `--run-id`. 지시서 09 블록(`:31-37`) `bash -n` 종료 코드 0. `web/chat/server.py`는 `--help`를 읽지 않고 서버를 띄우므로 이번에는 실행하지 않았다. 포트는 `web/chat/server.py:531`의 `CHAT_PORT` 기본값 8766이다. 클립은 `scenes_v2.py:38`의 `("clip", "mesh", 0, 73, None)`이다. | `:13-22`, 10줄. | 줄 범위와 줄 수가 같다. 디렉터리 파일은 109개이고 PNG는 107개다. |
| 10 나란히 보기 (02:49.67–03:06.58) | 09와 같다. | `web/mesh/static/memory_map.js:39`가 `view=split`을 읽는다. 클립은 `scenes_v2.py:45`의 `("clip", "mesh", 73, 106, None)`이다. 서버와 블록은 09와 같다. | `:23-28`, 6줄. `:25`에 `?view=split&step=8`, `:26`에 `?view=split&step=16`이 근거로 붙었다. | 줄 범위와 줄 수가 같다. `:25`, `:26`의 근거 칸이 q619에서 늘었다. |
| 11 루프백 비교 (03:06.58–03:24.79) | 통과: `mesh/verify_audit.py`, `runs/kmesh-vm-20261203/mesh-run.json`, `media/explainer/scenes-v2/mesh-term-0`~`3`과 `mesh-compare`의 `.html`·`.png` 10개(작업 사본과 `/workspace/kakao-gateway/media/explainer/scenes-v2/` 양쪽), `media/explainer/subtitles-v2.srt`, `media/explainer/script-v2.md`, `/workspace/kakao-gateway/media/explainer/tools/scenes_v2.py`, `scripts/scenario_roots.json`, `gateway/scripts/scenario_b3_copurchase.py`. 실패: `media/explainer/tools/scenes_v2.py`(작업 사본 안). | `mesh.verify_audit --help` 종료 코드 0, 인자 `dir`, `--expect`. `mesh.run_demo --help` 종료 코드 0. `gateway/`에서 `PYTHONPATH` 없이 `python -m scripts.scenario_b3_copurchase --help` 종료 코드 0, 인자 `--json`, `--seed`, `--payment {mock,x402}`, `--x402-version`, `--x402-network`. 지시서 11 블록(`:41-50`)과 term-1 블록(`:54-60`) `bash -n` 종료 코드 0. 순서표 bash 블록 5개(`:62-69`, `:73-76`, `:82-85`, `:89-99`, `:103-106`) `bash -n` 종료 코드 0. 조립은 `scenes_v2.py:49`이고 부품은 `mesh-term-0.png`(2.0초), `mesh-term-1.png`(3.0초), `mesh-term-3.png`, `mesh-compare.png`다. | 장면 11 `:29-36`, 8줄. mesh-compare `:37-42`, 6줄. | 자막 줄 범위는 장면 11 `:29-36` 8줄, mesh-compare `:37-42` 6줄로 준비 문서와 같다. `scenes_v2.py`는 저장소 밖에만 있다. |

q610 장면 09의 막힘 2(기존 녹화의 포트 18861과 지시서의 8766 차이)는 이번 점검 범위의 파일이 바뀌지 않아 그대로다.

## q610 어긋남 3건

| 어긋남 | 판정 | 근거 |
| --- | --- | --- |
| 장면 10 단계 번호 | 해소 | `0967cf2`가 순서표 `:11` 명령 칸을 `?view=split&step=8`, `step=13`, `step=16`, `step=18`으로 고쳤다. 괄호는 자막이 이름을 적은 단계 8·16을 가리킨다. 초안 `:25`·`:26`과 지시서 `:14`의 네 단계와 같다. q652가 `a403576`에서 네 주소를 HTTP 200으로 열었고 제목은 지시서와 같다. |
| mesh-term PNG 배정 | 해소 | `0967cf2` 이후 순서표 `:11` 재녹화 칸은 "PNG `scenes-v2/mesh-term-0.png`, `mesh-term-1.png`, `mesh-term-3.png`는 장면 11에 둔다(`media/explainer/tools/scenes_v2.py:49`)."이다. 감사 행 `:27`은 `mesh-compare.png`를 적는다. 초안 `:29-36`, 지시서 `:16-18`, `scenes_v2.py:49`와 배정 장면이 같다. `mesh-term-2.png`는 그 문장과 조립 목록에 없다. |
| 장면 11의 B3 감사 루트 줄 | 해소 | 초안 `:35`가 "두 B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`으로 같다."를 장면 11(03:08.58–03:18.19)에 둔다. 이 값은 순서표 `:27`의 기대 판정, `scripts/scenario_roots.json:43-48`의 `B3`·`B3-x402` `gateway` 핀과 같다. 이번 기준에서 `python scripts/ci_scenario_roots.py B3 B3-x402`의 출력은 `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`이고 종료 코드는 0이다. 초안 `:68-75`의 실행 출력 절에도 두 런의 값이 있다. 남는 조건: 이 줄을 화면에 넣으려면 순서표 `:89-99`의 B3 리허설을 먼저 돌려 `$TAKES/b3-mock.json`, `$TAKES/b3-x402.json`을 만들어야 한다. 줄의 시작 초는 초안에 정해져 있지 않다. |

## rerecord 게이트

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord`의 종료 코드는 0이다. 출력은 `rerecord | PASS`, 나머지 단계(pytest, mutants, roots, gitleaks, p23, diffcheck)는 `SKIP`, `OVERALL: PASS`다. 이 단계는 `media/explainer`만 본다. q652의 같은 명령도 종료 코드 0, `OVERALL: PASS`다.

## 촬영 전 남은 일

1. 순서표 `:11` 명령 칸은 `0967cf2`에서 단계 8·13·16·18로 맞춰져 있다.
2. 순서표 `:11` 재녹화 칸은 `mesh-term-0.png`, `mesh-term-1.png`, `mesh-term-3.png`를 장면 11에 둔다고 적는다. `scenes_v2.py:49`와 같다. `mesh-term-2.png`는 그 문장과 조립 목록에 없다.
3. 장면 11에 B3 줄을 넣으려면 감사 행 촬영 전에 B3 리허설을 실행한다.

1과 2는 `0967cf2`에 반영되어 있다. 3은 촬영 조건으로 남는다. q652가 `/tmp/q652-run`에서 B3 두 런을 실행했을 때 두 `audit_root`는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이었다.
