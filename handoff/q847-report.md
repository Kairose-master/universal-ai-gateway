보안 감사 대상

- `web/harness/static/harness.js`의 `loadAll`이 `GET /plaza/api/presentation`의 `decisions`를 배지로 옮기는지 본다. 판정은 다시 계산하지 않는다. `ROUTES` 리터럴 일곱 개와 `fetch(` 한 곳은 유지한다. 발표 경로는 `PRESENTATION_PATH` 상수다.
- `doReset`이 현재 비서 모드와 주인 수를 `POST /plaza/api/reset`에 실어 보내는지 본다. 409이면 선택과 단계 기록을 지우지 않는다.
- `web/harness/api.py`의 `RunStore.reset`이 모드 생략 시 현재 모드를 유지하는지 본다. 응답은 기존 `state()`다. `LiveTransportError`는 409이며 기존 실행을 교체하기 전에 반환한다. `assistant_mode`가 `replay`나 `live`가 아니면 400이다.
- `security/properties.md`의 LIVE-P693 정의와 `web/harness/tests/test_step_badge_restart.py`의 시험 노드를 대조한다.
- `gateway/gateway`, `web/harness/static/audit_view.js`, `web/harness/static/audit_view.css`는 변경이 없다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `0e4c0f281d850a711c37a7abd4390c014c2a6c6d`다. 보고서 작성 직전 같은 명령은 `d21f5484c4df18d24967ac9e50a8ba0ba0eb07ca`다. 작업 사본은 시작 시점의 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`에서 분기했다. 로컬 `origin/integration/r21`은 `986bdd8f37527c54197c475876c04da151aee494`이고 그 기준보다 27커밋 앞이다. 패스트포워드하지 않았다. 기준은 `feat/r21-multihost` `ef76afb` 이후다. 동결은 2026-12-09다.

## 원인과 수정

완료된 화면은 `view.trace`가 있을 때만 허용과 거부를 그린다. `loadAll`은 상태와 감사만 받아 추적 값이 비었고, 완료 단계는 `ℹ 마침`이 되었다. 확인 대기 배지는 단계 상태에서 온다. `처음부터`는 모드를 생략한 `/reset`을 보냈고, `RunStore.reset`의 기본 모드는 재현이었다. 응답 `state()`에는 `assistant_mode`가 없어 화면이 재현으로 돌아갔다.

새 화면은 서버가 기록한 `presentation.decisions`의 `allow`, `deny`, `pending`만 배지로 옮긴다. `처음부터`는 `{assistant_mode, owners}`를 보낸다. 생략된 모드는 현재 `_assistant_mode`를 유지한다. 실제 AI를 만들 수 없으면 409를 반환하고 이전 실행을 남긴다. 성공한 초기화는 단계 기록과 연결을 지우고 요청한 비서 모드를 유지한다. `guide.js`와 `index.html`을 읽고 두 파일에는 이 동작이 없어 그대로 두었다.

## 변경 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `939498709a4f17cee326e533f6202d2b4e134ab0` |
| 배지 유지와 처음부터 모드 유지 | `9da30e3760bd698c1ed832c1366fa66504595291` |
| LIVE-P693 정의와 시험 | `6602210724617f51ea66df7e631b293052b649e7` |
| 결과 보고서 | `87d5f484c982b5f7ff5117bf2a75168e6d907776` |

변경 파일은 `web/harness/static/harness.js`, `web/harness/api.py`, `web/harness/tests/test_step_badge_restart.py`, `security/properties.md`, `handoff/q847-report.md`다.

## 실행 결과

명령은 `/workspace/kakao-gateway/wt-q847`에서 `/home/box/gate-venv-t/bin/python -m pytest`로 실행했다. 박스에 다른 `mesh.node`가 있어 광장 실행이 있는 시험은 `-n 1`로 돌렸다. `-n 1`은 `-n 2` 이하다. 브라우저 스모크는 그 시험 하나만 실행했다.

| 확인 | 명령 | 결과 |
| --- | --- | --- |
| LIVE-P693 배지, 모드, 감사 루트 | `web/harness/tests/test_step_badge_restart.py -k 'not browser' -q -n 1 --tb=short` | 3 passed in 17.79s |
| LIVE-P693 브라우저 | `web/harness/tests/test_step_badge_restart.py::test_live_p693_browser_reload -q -n 1 --tb=short` | 1 passed in 7.84s. 새로 연 뒤 배지가 같고, 실제 AI로 바꾼 뒤 처음부터와 재로딩에서 선택이 `live`로 남았다. 키를 뺀 초기화는 409이며 선택과 막힌 배지가 남았다. |
| 화면 경로와 API 위임 | `web/harness/tests/test_ui.py web/harness/tests/test_ui_overhaul.py web/harness/tests/test_api.py -q -n 2 --tb=line` | 29 passed in 3.59s |
| 초기화 입력과 두 주인 | `web/harness/tests/test_api_robust.py web/harness/tests/test_reset_owners.py -q -n 2 --tb=line` | 52 passed, 2 xfailed in 6.02s. xfail은 기존 `test_live_p604_str_body_contained`, `test_live_p604_none_body_contained`다. |
| 광장 API 계약 | `web/harness/tests/test_plaza_api_contract.py -q -n 1 --tb=line` | 1 passed, 1 xfailed in 28.94s. 통과는 `test_live_p657_contract_and_reproducibility`다. xfail은 기존 `test_live_p657_step_text_excludes_profile_keys`다. |
| 속성 ID 정의 | `gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 2 --tb=line` | 종료 코드 0. 진행 표시의 통과 점은 117개이고 F, E, x는 없다. 같은 명령을 한 번 더 실행해도 종료 코드 0이었다. |

시드 42의 재현 두 번은 `store.verify()["pin"] == {"owners": 3, "matches": True}`이고 노드 다섯 개의 감사 루트가 같았다. 기존 핀 기대값은 바꾸지 않았다. `gateway/gateway` 변경이 없어 변이 검사가 필요 없다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 범위다. 전체 게이트는 돌리지 않았다.

작업 종료 전 최근 `mesh.node`는 이 작업의 pytest 임시 경로가 아니었다. `/tmp/q847-repro.py`, `/tmp/q847-repro-work`, `/tmp/q847-docs.txt`는 지웠다.
