보안 감사 대상

- `gateway/tests/test_plaza_ui_e2e.py`에서 빌더의 데모 표면, Host 검사, 하네스 API와 기존 단계기의 연결을 확인한다. Chromium은 기존 스모크 도구로 조작한다. 루프백 포트는 운영체제가 배정하며 시험이 시작한 빌더 프로세스와 가짜 서버만 정리한다.
- `security/properties.md`에서 LIVE-P669 정의와 Chromium 시험 노드 4개의 연결을 확인한다.
- `handoff/q822-report.md`에서 기준 SHA, 실행 결과, 기존 화면 결함의 재현 명령을 확인한다.

## 기준과 커밋

작업 시작 시 `wt-r21` HEAD는 `b915b90001a1106383c1416c79c5e71e00418452`다. `q822-plaza-ui-e2e-chromium`의 기준인 시작 시점의 `integration/r21`은 `dba74ed9d3d694996c343c6ce6055492e0eeba97`다. `git merge-base --is-ancestor f10a873 dba74ed9d3d694996c343c6ce6055492e0eeba97`는 종료 코드 0이다. 시험과 속성 정의가 들어 있는 리비전은 `f9459249b1a25a4c780b65e6b86c7747821e98e6`이다. 실측과 재현 명령을 기록한 보고서 본문 커밋은 `2e1f6380383c212934eccb3b033c1536a1d0cc6e`다.

## 실행 결과

| 확인 | 실측 |
| --- | --- |
| 실행 설정 펼치기 | 빌더의 Chromium 화면에서 펼침 버튼이 없어 예상 실패했다. |
| 재현 모드 19단계와 감사 루트 | 주인 A·B·C에 `openai`, `anthropic`, `mcp`를 꽂고 화면 버튼으로 19단계를 완료했다. 감사 체인 검증은 허용, 교차 연결은 17개, 표는 55행이다. 시드 42의 CLI 실행과 노드 5개의 전체 루트 및 화면 표기가 일치했다. 화면 표기는 `gateway=f96a81c38`, `private-A=59f50bcb1`, `private-B=dff166413`, `private-C=f33bd93fc`, `shared=a7541534e`다. 감사 API 요약은 `sha256:`을 포함한 앞 16자를 보내며 화면은 접두어를 제거한다. |
| 가짜 OpenAI를 지정한 실제 AI 모드 | 화면에 ‘실제 AI: 재현 보장 없음’이 표시됐다. 상세 상태는 `assistant_mode=live`, `live_ai.enabled=true`다. 실행을 눌러도 완료 단계가 0이라 예상 실패했다. |
| 키가 없는 실제 AI 요청 | ‘키가 없어 실제 AI를 쓸 수 없다’는 안내를 표시했다. 실제 AI 선택을 유지했다. 서버 상태와 완료 단계 0건을 유지했다. |
| 실제 AI 전송의 API 예행 연습 | `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/plaza_live_rehearsal.sh --fault none`에서 가짜 서버와 하네스 모두 HTTP 200을 받았다. API로 19단계를 완료했으며 응답과 감사에서 키 문자열은 0건이다. |
| 시드 42 CLI 재현 | `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh`는 두 출력의 바이트가 같아 `harness-plaza repro OK`를 출력했다. |
| M1과 공식 S1~S3 핀 | `test_live_p325_m1_twice_matches_pin`과 `test_live_p339_m1_and_s_pins_unchanged`가 통과했다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only roots`에서 공식 S1~S3 3/3과 M9가 기존 핀에 일치했다. |
| 지정 Chromium 시험 | Google Chrome 156에서 `python -m pytest gateway/tests/test_plaza_ui_e2e.py -q`는 종료 코드 0이다. 2건 통과, 예상 실패 2건이다. Chromium 실행 파일을 찾을 수 없는 PATH에서는 4건을 건너뛰고 종료 코드 0이다. |
| 대상 병렬 시험 | `-q -n 4`로 새 종단 시험, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, M1 재실행과 공식 핀 검사 노드를 실행했다. 121건 통과, 예상 실패 2건이다. |
| 전체 pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`가 통과했다. 1,793건 통과, 건너뜀 1건, 예상 실패 37건이다. |

## 화면 결함과 재현

각 재현 명령은 작업 사본 루트에서 실행한다. 두 예상 실패는 해당 결함을 나타내는 예외에만 `strict=True`를 적용한다.

1. 실행 설정 패널 누락. 기준 `web/harness/static/harness.js`의 `renderHeader`는 비서 선택과 실행 도구 모음을 항상 표시한다. 화면에 `#setup-toggle`이 없다. 시작 시점의 `wt-r21`에는 실행 설정 패널이 있다.

   ```sh
   /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_ui_e2e.py::test_live_p669_setup_panel -q -rx --runxfail
   ```

2. 실제 AI 실행 초기화. `web/harness/static/harness.js`의 `doAdvance`는 실제 AI 선택 중 실행을 누를 때마다 `POST /plaza/api/run`을 호출한다. `web/harness/api.py`의 해당 경로는 실행을 초기화하고 공개 상태를 응답 본문 최상위에 넣는다. 화면의 `takeState`는 `payload.state`를 읽어 이전의 연결 배지 3개가 남는다. 서버의 연결 목록은 비어 있고, 실행을 다시 눌러도 완료 단계는 0개다. 시험은 이 상태에서 예상 실패하고, 정상 진행 시 첫 3단계 완료와 화면 판정을 확인한다.

   ```sh
   /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_ui_e2e.py::test_live_p669_live -q -rx --runxfail
   ```

제품 코드 변경이 없어 변이 검사가 필요 없다.
