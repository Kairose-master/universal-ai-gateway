보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `media/harness-plaza/script-v4.md` | 새 대본. 키 값, 인증 파일 경로, 시크릿 디렉터리 이름이 없다. 실제 AI 절차는 래퍼 셸에서만 하고 값을 출력하는 명령을 쓰지 않는다. 종료는 기록한 PID에만 TERM을 보낸다. 감사 루트, 행 수, 교차 연결은 실행에서 읽은 값만 적었다. |
| `gateway/tests/test_recording_script_v4.py` | LIVE-P668 시험 4개. 대본을 읽고 `mesh.harness_plaza`를 시드 42로 두 번 실행한다. 제품 코드를 가져오거나 고치지 않는다. 모의 객체가 없다. |
| `security/properties.md` | 파일 끝에 `광장 시연 녹화 대본 v4` 절과 LIVE-P668 행만 더했다. 기존 행은 그대로다. |
| `handoff/q821-report.md` | 이 보고서. |

감사자가 볼 곳:

- 대본 `실제 AI 모드 촬영` 절과 장면 15. 키를 읽거나 출력하는 명령이 없다. 실제 AI 실패 시 재현으로 바꾸지 않는 동작을 그대로 적었다.
- 대본 `실패하면 되돌리는 법` 표. 프로세스 이름으로 찾거나 일괄 종료하는 조치가 없다.
- 시험의 `_KEY_SHAPES`. v3 시험의 패턴에 `AIza`, `gh?_` 형태와 `GEMINI_API_KEY` 이름을 더했다.
- 시험의 `test_live_p668_same_seed_same_audit_root`. 두 실행의 루트가 같은지와 대본에 적은 완료 루트 앞 9자리가 실제와 같은지를 함께 본다.

`gateway/gateway`, `mesh`, `web`, `sdk`, `deploy`, `scripts`의 코드는 고치지 않았다. 보안 판정, 인증, 서명 검증 경로를 건드리지 않았다. `script-v3.md`는 고치지 않았다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `5e83bb5c047a88c9e2071d46832cfd07ae1c9e2e`(`feat/r21-multihost`)이다. `f10a873`의 후손이다.
- 같은 시각 `integration/r21`은 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. 이 커밋에는 q812 화면, `scripts/rerecord_state.py`, `handoff/q812-report.md`, `handoff/rerecord-state-freeze.md`가 없다. `integration/r21`은 `feat/r21-multihost`의 조상이고 `feat/r21-multihost`가 130커밋 앞선다.
- 브리프 명령대로 `integration/r21`에서 작업 사본과 브랜치 `q821-recording-script-v4-new-ui`를 만들었다. 첫 커밋 전에 브랜치를 `feat/r21-multihost` `5e83bb5`로 옮겼다. 대본이 인용하는 `scripts/rerecord_state.py`와 q812 화면이 이 트리에만 있기 때문이다. `integration/r21`의 커밋은 모두 포함한다. 통합 담당은 이 브랜치를 `feat/r21-multihost` 위의 브랜치로 보면 된다.
- q813(`q813-chat-wide-thread-openwebui` `7e4f34d4`)은 두 브랜치 어디에도 병합되지 않았다. 대본 장면 16은 q813 트리에서 찍도록 적었다. q813 파일은 이 브랜치에 넣지 않았고 대본도 q813 전용 경로를 인용하지 않는다.
- 작업 사본 `/workspace/kakao-gateway/wt-q821`. push하지 않았다.
- 속성 ID는 LIVE-P668이다. 시험 모듈 머리의 추가 속성 ID는 (속성 ID 없음)이다.

## 실제 실행으로 채운 값

대본의 모든 표와 확인 문구는 이 커밋에서 다음을 실행해 채웠다. 도구 스크립트는 저장소 밖 `/tmp/q821-tools`에 두었고 커밋하지 않았다. 스크린샷은 `/tmp/q821-shots`에 100장, `/tmp/q821-shots/feat`에 4장 있다. 수정 범위 밖이라 커밋하지 않았다.

| 확인 | 명령 또는 방법 | 결과 |
| --- | --- | --- |
| 상태 고정 0~19 | `/home/box/gate-venv-t/bin/python scripts/rerecord_state.py --check --step N` | 20회 모두 종료 코드 0. 값은 대본 `장면별 화면 상태 고정 확인` 표 |
| 상태 고정 오류 | `scripts/rerecord_state.py --step 20` | 종료 코드 2, 표준 출력 0바이트, 표준 오류 `옵션이 올바르지 않다.` |
| 상태 고정 사람용 출력 | `scripts/rerecord_state.py --step 3 --theme dark --for 2` | 접속 주소, 서버 PID, `확인 주인 owner-A`, `감사 줄 4`, `루트 앞 9자리 916972288`. 2초 뒤 종료 코드 0 |
| 자동 실행 두 회 | `python -m mesh.harness_plaza --dir A --seed 42 --auto --json`, 같은 명령 `--dir B` | 두 JSON의 바이트가 같다(`cmp`). 단계 19, 교차 연결 17, 행 55 |
| 감사 두 회 | `python -m mesh.harness_audit A --json`, `B` | 바이트가 같다. `not_owner` 행은 `shared` 순번 8, actor `gateway`, `shared.commit`, hash8 `a7541534`, peer8 `5a2a5801` |
| 하네스 화면 | `scripts/harness_browser_smoke.py`의 `serve`, `Chromium`으로 장면 02~15 버튼을 마우스로 누름 | 1440×900 다크·라이트, 390×844 다크. 다크와 라이트의 문구가 모든 장면에서 같다. 세 번 모두 완료 루트가 같고, `처음부터` 뒤 두 번째 실행도 같다 |
| 하네스 서버 점검 | `python -m web.harness.server --check` | `GET /plaza/api/state 200 2470`, 종료 코드 0 |
| 빌더 | `bash deploy/run_local.sh plaza --port P`, `python deploy/endpoint_check.py --base … --surface demo --extra --plaza` | 18개 행 모두 통과. `run_local.sh` PID에만 TERM, 종료 코드 143, `ps -o pid= -p` 비어 있음 |
| 재현 스크립트 | `bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK`, 종료 코드 0 |
| 실제 AI, 키 없음 | `env -i …`에서 `bash scripts/plaza_live_ai_smoke.sh`, `python -m mesh.harness_plaza_live --auto --json` | `실제 AI 스모크 건너뜀` 종료 코드 0. 표준 오류 `실제 AI 환경 설정을 사용할 수 없다.` 종료 코드 3. 화면 배너는 대본 장면 15 문구 |
| 채팅 q813 | `wt-q813`의 `web/chat`에서 `CHAT_PORT=P python server.py`, W2를 Chromium으로 열기 | 세션 패널 열림 840px, `세션 접기` 뒤 `#messages`·입력창 1120px, `sticky`. `맨 아래로` 클릭 뒤 `scrollTop` 3852, 버튼 숨김. 390은 `--thread-max` 768px, 입력창 `fixed`. `/api/live-state` 두 번 404 |
| 채팅 이 커밋 | 같은 방법을 `wt-q821`에서 | `세션 접기` 뒤에도 `#messages` 768px, 입력창 `relative`, `#jump-latest` 없음. 대본 되돌리는 법 표의 구별법 |
| 메모리 지도 | `python -m web.mesh.server --port P --state web/mesh/fixtures/m9-state.json`(`?step=18&view=trio`), `m4-state.json`(`?step=4`, `?step=5`) | M9 주인 A·B·C 승인, `owner-C 승인` 0건, 0 해시 0건. M4 4단계 `not_owner`와 화요일 오후 가능 1건, 5단계 0건 |

띄운 서버는 모두 자기 PID만 종료했다. `pkill`은 쓰지 않았다.

## v3 대비 화면 차이

- 실행 설정 접힘: 첫 화면에서 주인 카드와 비서 선택이 숨어 있다. 대본 장면 03에 `펼치기`와 `접기`를 넣었다. 장면 12의 `처음부터` 뒤에는 설정이 접힌 채 어댑터가 셋 다 anthropic으로 돌아가므로 `펼치기`부터 다시 누르도록 적었다. 장면 15도 `펼치기`로 시작한다.
- 단계 패널: 1440×900에서 첫 줄 y=387px, 온전히 보이는 줄 10개. 설정을 펼치면 4개. 390×844에서는 3개.
- 확인 카드: 확인 대기 때 단계 패널 바로 아래에 생긴다. 1440×900에서 첫 화면 밖이라 장면 04에 스크롤을 넣었다.
- 다른 주인 확인 배너: v3의 한 문장에 조치 문장이 붙었다. `이 확인은 대기 중인 주인의 차례가 아니다. 대기 중인 주인의 확인 버튼을 눌러라.`
- 19단계: 이 트리의 목록은 19줄이다. v3의 18단계 분기를 없앴다.
- 감사: 판정 줄 `체인 검증 통과. 노드 5개, 교차 연결 17건, 행 55개.`, 노드·판정 필터, 노드 루트 카드의 `복사`.
- 채팅: q813 넓은 스레드와 하단 고정 입력창. W2 결제 카드는 금액 `30,000 KRW`를 카드 안 큰 글자로 보인다. 받는 곳은 `확인 필요`다.

## 관찰한 동작(결함 판단 보류)

아래는 대본에 그대로 적은 화면 동작이다. 이번 범위의 파일이 아니어서 고치지 않았다. 시험은 이 동작을 검사하지 않으므로 xfail 표시도 없다.

1. 실행 전 감사 요약이 `ok: true`이고 노드가 넷이다(`private-C` 없음). 화면은 `체인 검증 ✓ 허용`, 노드 루트 `기록 없음` 네 칸이다. 재현: 저장소 루트에서 다음을 실행한다.

   ```
   /home/box/gate-venv-t/bin/python -c "import tempfile,json;from pathlib import Path;from web.harness.api import handle;from web.harness.server import RunStore;d=tempfile.mkdtemp();s=RunStore(Path(d)/'store');print(json.loads(handle('GET','/plaza/api/audit',b'',s)[2])['summary']);s._run.close()"
   ```

   출력은 `{'links': 0, 'nodes': {'gateway': 'sha256:000000000', 'private-A': …, 'private-B': …, 'shared': …}, 'ok': True, 'rows': 0}`이다.
2. 광장 연출의 `공용 게시판` 숫자는 연출이 끝난 게시만 센다. 1440 실행에서 단계 18 대기부터 끝까지 `1건`이었고 공용 메모리는 4장이었다. 빠르게 누르면 완료 화면에서도 `0건`이었다. 시간에 따라 값이 달라지므로 대본은 그 숫자를 확인 문구로 쓰지 않는다. 기존 LIVE-P649의 xfail(`test_live_p649_syncplaza_publish_input`)은 이 커밋에서도 strict xfail로 유지된다.

## 시험

명령은 작업 사본에서 `/home/box/gate-venv-t/bin/python`으로 실행했다.

| 명령 | 결과 |
| --- | --- |
| `-m pytest gateway/tests/test_recording_script_v4.py -q -n 4` | 4 통과 |
| `-m pytest gateway/tests/test_recording_script_v4.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_*.py -q -n 4` | 124 통과 |
| 위 v4 시험과 `test_recording_script_v3.py`, `test_demo_bundle.py::test_m1_recording_roots_repeat`, `test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`, `gateway/tests/live/test_official_roots.py`를 `-n 4`로 | 부하 평균 80대에서 첫 두 회는 각각 1건 실패(`test_m1_recording_roots_repeat`의 `mesh.run_demo` 하위 프로세스 종료 코드 1, `test_live_p649_same_seed_same_audit_root`). 같은 시험을 단독으로 돌리면 통과했다. 부하 평균 35에서 세 회 연속 전부 통과, v3 xfail 1건 유지 |
| 음성 확인(저장소 밖 스크립트에서 대본 문자열을 바꿔 시험 함수 호출) | 장면 길이 1초 변경, 없는 경로 `scripts/no_such.py`, 키 이름 문자열을 각각 시험이 잡았다 |

`GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 1828 통과, 4 실패, 1 건너뜀, 종료 코드 1이다. 실패 4건은 이 브랜치가 고친 파일과 무관하다. 기준 `5e83bb5` 대비 변경은 위 네 파일뿐이다.

| 실패 | 판단 | 재현 |
| --- | --- | --- |
| `tests/test_plaza_live_rehearsal.py::test_live_p642_output_omits_key` | 게이트 때 부하 평균 80대. 단독 재실행에서 통과 | `gateway/`에서 `/home/box/gate-venv-t/bin/python -m pytest tests/test_plaza_live_rehearsal.py::test_live_p642_output_omits_key -q` |
| `tests/test_harness_plaza_rehearsal.py::test_live_p603_rehearsal_reproducible` | 같은 부하. 단독 재실행에서 통과 | 같은 방법 |
| `tests/test_plaza_ui_e2e.py::test_live_p669_setup_panel` | 기존 결함. 기준 `5e83bb5`의 임시 분리 작업 사본에서도 실패. strict xfail의 사유는 `통합 기준의 하네스 화면에 실행 설정 펼침 버튼이 없다.`이다. q812 병합 뒤 버튼이 생겨 XPASS(strict)가 된다 | `gateway/`에서 `/home/box/gate-venv-t/bin/python -m pytest tests/test_plaza_ui_e2e.py::test_live_p669_setup_panel -q` |
| `tests/test_plaza_ui_e2e.py::test_live_p669_replay` | 기존 결함. 기준에서도 `assert 110 == 55`로 실패. 시험이 `#audit tbody tr td:nth-child(2)`를 세는데 감사 영역에 표 본문이 둘이라 행이 두 번 잡힌다. 이번 실측에서도 같은 선택자 수가 110이었고 API와 화면 필터는 55행이다 | `gateway/`에서 `/home/box/gate-venv-t/bin/python -m pytest tests/test_plaza_ui_e2e.py::test_live_p669_replay -q` |

두 p669 시험은 q822 범위의 파일이라 고치지 않았다. 이 브랜치의 시험은 그 동작을 검사하지 않으므로 xfail을 더하지 않았다. 기준 확인에 쓴 임시 작업 사본 `/tmp/q821-base`는 확인 뒤 `git worktree remove`로 지웠다.

## 변이 검사

필요 없다. `gateway/gateway` 제품 코드를 고치지 않았다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`는 실행하지 않았다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `09b54bc` | 보고서 초안과 기준 SHA |
| `b441812` | 대본 v4 |
| `38a2893` | LIVE-P668 정의와 시험 |
| `6cd4a8b` | 실측과 시험 결과 |
| `b65a8f2` | 게이트 결과와 기존 실패 재현. 이 SHA를 적는 커밋이 그 뒤에 하나 더 있다 |
