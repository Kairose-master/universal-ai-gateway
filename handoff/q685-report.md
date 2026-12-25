보안 감사 대상

## 변경 파일

- `handoff/rec-day-runbook.md`
- `handoff/rec-day-runbook-run.md`
- `handoff/q685-report.md`

런북 두 파일의 커밋은 `81c8496f616b68d06b9cbd214be0c074c78e0b15`이다. 이 보고서는 그 다음 커밋이다.

## 감사 지점

세션에서 처음 실행한 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `87865ee453875cc7c7924bb0855f91fc6b3374b4`이다. 그 시점의 `integration/r21`과 `feat/r21-multihost`도 같은 커밋이었다. `f10a873`의 후손이다. 작업 사본을 만들기 전에 같은 브랜치가 `8eff37242152a8c18ff04a24dedb82d073753cd0`으로 이동했다. `git -C /workspace/kakao-gateway/wt-int21 worktree add /workspace/kakao-gateway/wt-q685 -b q685-rec-day-runbook-run integration/r21`이 가리킨 커밋이 그 값이다. 실행한 코드는 `8eff372`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q685`, 브랜치는 `q685-rec-day-runbook-run`이다. push하지 않았다. 동결일은 2026-12-09이다. 보고서 작성 중에 `wt-r21` HEAD는 `1a36d64d8c1adff687c75fb3d31429a0f9b9b3db`까지 더 이동했다. 작업 사본은 그 커밋으로 다시 만들지 않았다.

제품 코드, 시험, `security/properties.md`, M1 18단계 감사 루트, 공식 S1~S3 핀은 그대로다. 만든 상태 파일 `mesh-run.json`, `mesh-run-m3.json`, `mesh-run-m4.json`, `mesh-run-m7.json`, `mesh-run-m9.json`은 각각 `mesh/fixtures/m1-state.sample.json`, `web/mesh/fixtures/m3-state.json`, `m4-state.json`, `m7-state.json`, `m9-state.json`과 바이트가 같다. M1 루트는 private-A `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` 9건, gateway `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` 30건, shared `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` 7건, private-B `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` 7건, 교차 연결 14건이다. B3 모의와 x402의 `audit_root`는 둘 다 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `scripts/ci_scenario_roots.py M9`는 `M9 감사 루트 일치`, `M9-2owner`는 `M9-2owner 감사 루트 일치`를 출력했다. 같은 시드 재실행 확인은 이 기존 스크립트다. 새 시험은 없다.

속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다. 변이 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 2026-12-04T10:24:40+09:00에 시작해 10:25:49+09:00에 끝났다. 결과는 `1609 passed, 0 failed, 1 skipped, 0 errors`, OVERALL PASS이다. mutants, roots, gitleaks, p23, rerecord, diffcheck는 `--only pytest`로 SKIP이다.

시크릿 경로는 읽지 않았다. A1 healthz 네 포트는 종료 코드 7이고 도구 호출은 입력하지 않았다. 종료한 PID는 3364507, 3364838, 3364919, 3364998, 3365210, 3365796, 3366285, 3371799, 3371800, 3371801, 3379115, 3381860이다. 각 PID에 SIGTERM을 보낸 뒤 `kill -0`은 실패했다. `pkill`은 쓰지 않았다.

## 실행

`TAKES`는 `/tmp/q685-run`이다. `PY`는 `/home/box/gate-venv-t/bin/python`이고 `PYTHONPATH`는 `gateway:.`이다. 보기 서버는 채팅 19066, 지도 19067, x402 화면 19068이다. M9 노드 포트는 코드 기본값 9100, 9101, 9111, 9112, 9113이다. 1행부터 15행, 3명 구간, 2명 시나리오의 앞 47행은 2026-12-04 10:18:26 +0900에 시작해 10:18:52 +0900에 끝났다. 프로세스 소요 합은 26.623초다. 2명 사전 점검 0.208초와 정정한 2명 trio 0.075초는 그 시각 뒤에 같은 `TAKES`에서 재었다. 명령, 소요 초, 화면 응답은 `handoff/rec-day-runbook-run.md`에 있다.

장면 소요는 M1 3.832초, A1 0.129초, A2 2.916초, A4 0.864초, B4 1.580초, B3과 x402 2.146초, 감사 0.071초다. 여기까지의 명령 소요 합은 20.244초, 0.337분이다. 숫자 예상 초 80, 55, 45, 35, 40, 65, 35의 합은 355초다. 여유 초는 76.168, 54.871, 42.084, 34.136, 38.420, 62.854, 34.929이고 합은 343.462초다. 2026-12-10 촬영 블록은 예상 초 355초에 2명 패키지 6.567초를 더한 361.567초, 6.026분이다. 3명 패키지는 사전 점검 0.230초, M9-0부터 M9-8까지 8.403초, trio 0.073초로 합 8.706초다. 3명 촬영 블록은 363.706초, 6.062분이다. 본편 300초와 부록 55초는 순서표의 배정이다. M9는 부록이다.

2명 시나리오 stdout는 단계 7, 8, 9, 12를 출력하지 않는다. 단계 줄은 14개다. 지도 `?step=`은 배열 순번이다. 모임 성사는 `?view=trio&step=10`이고 헤더는 `단계 10/14 · 비서 B가 모임 제안 확인 → 모임 성사`이다. 서명 누락은 `?view=trio&step=11`이고 헤더는 `단계 11/14 · 주인 B 서명을 뺀 일요일 모임 제안 → 거부`이다. 타임라인에는 단계 14와 단계 15가 있다. `?step=15`는 14/14로 잘린다. 먼저 연 `?step=14`와 `?step=15`의 서버 PID 3366285, 소요 0.095초는 실행 표에 있고 촬영 블록에는 넣지 않는다. 정정 trio PID는 3381860이고 소요는 0.075초, 대기 0.061초, 첫 응답 0.072초, 종료 코드 -15이다. 세 주소 모두 200, `text/html; charset=utf-8`, 380바이트다.

## 기존 문서와 다른 값

실측값을 런북에 적었다. 출처는 `handoff/memory-split/recording-order-r22-final.md`, `handoff/recording-day-timing.md`, `handoff/memory-split/rehearsal-recording-day.md`이다.

순서표의 보기 주소 예는 8766, 8767, 8768이다. 이번 실행의 보기 포트는 19066, 19067, 19068이다. 타이밍 문서의 x402 행은 이미 19068이다.

채팅 `GET /?scenario=M1`은 200, 4707바이트, 단계 링크 18개다. 첫 카드는 `1. 개인 일정 2건 저장`, 마지막 카드는 `18. 비서 A가 개인 B 읽기 시도`이다. 세 출처 문서는 이 주소를 적지 않는다. `GET /`는 200, 3551바이트, `href="/mesh/"`이다. 첫 로그는 `모드: 예시(not_configured)`이다.

x402 `GET /`는 200, 3884바이트다. 노트는 `실행 기록 재생 · 네트워크 mock:test`이다. 순서표와 리허설의 노트는 `실행 기록 재생 · 모의 네트워크 mock:test`이고 리허설 본문은 1857바이트다. 카드 네 개의 네트워크 칸은 `미기록`이다. 표준 B3 JSON에 `x402.network`가 없다. 노트 문장에는 `mock:test`가 있다. 402 요구는 `40,126 KRW`, `미기록`, `402`, `11`이다. 서명은 `40,126 KRW`, `미기록`, `미기록`, `7`이다. 재요청은 `40,126 KRW`, `미기록`, `미기록`, `11`이다. 응답은 `40,126 KRW`, `미기록`, `200`, `11`이다. 제목은 `B3 x402 모의 결제`, 배너는 `모의 결제, 테스트넷 이름만 사용`이다.

A4 단계 2의 화면 사유는 `규칙이 만드는 키라 직접 쓸 수 없어요`이다. 순서표의 대체 문구는 `사유 확인 필요`이다. 리허설은 그 문구가 없고 code가 `reserved_key`라고 적었다. 이번 stdout 2행은 `memory.write deny reserved_key [403]`이다.

2명 stdout에서 시나리오 단계 10과 11은 출력 7행과 8행이다. 타이밍 문서의 2명 명령 10~11행은 단계 줄이 18개일 때의 자리다. 이번 런북은 단계 번호를 읽고 지도는 배열 순번 10과 11을 연다.

3명 `checks`에 `private_in_work` 0이 있다. `cross_links` 16, `profiles_seen` true, `meeting_confirmed` true, `rejected_text_in_shared` 0, `private_in_shared` 0, `private_in_audit` 0, `private_in_logs` 0, `private_in_run` 0, `secret_leaks` 0은 유지된다. 2명 `cross_links`는 12이고 `signed_by`는 owner-A, owner-B, `missing_owner`는 owner-B이다.

B3 402 줄의 루프백 포트는 42169이다. 리허설의 같은 줄은 37907이다. 런북은 그 실행의 포트를 읽는다.

타이밍 문서의 명령 초는 M1 `run_demo` 2.990, M9 plaza 3.817, M9-8 6.736, 2명 plaza 2.733, M9-2owner 루트 4.961, 명령 합 25.216초 0.420분, 여유 합 340.674초, 3명 촬영 블록 365.890초 6.098분, 2명으로 바꾼 촬영 블록 362.694초 6.045분이다. 이번 값은 M1 `run_demo` 1.937, M9 plaza 2.682, M9-8 5.417, 2명 plaza 2.032, M9-2owner 루트 4.250, 앞 47행 합 26.623초, 여유 합 343.462초, 2명 촬영 블록 361.567초 6.026분, 3명 촬영 블록 363.706초 6.062분이다. `claude --version`은 0.067초, `codex --version`은 0.040초다. 타이밍 문서는 0.013초와 0.074초다. 버전 문자열은 둘 다 `2.1.333 (Claude Code)`, `codex-cli 0.172.0`이다. x402 서버 소요 0.064초는 타이밍 문서와 같다. 감사 `verify_audit`는 0.069초이고 타이밍 문서의 감사 장면은 0.081초다.

리허설 지시서의 장면 09, 10, 11과 mesh-term-1, mesh-term-2, mesh-term-3, mesh-compare는 다시 실행하지 않았다. 런북은 M1을 한 번 실행하고 순서표의 감사 명령을 한 번 실행한다. `MESH_BUNDLE`은 설정하지 않았다. `m9_plaza --summary`는 세 출처 명령에 없어 넣지 않았다. 지도 링크 배지 `연결 끊김`은 `hidden`이다. 다음 단계 버튼 문자는 ▶이다. 리허설이 없다고 적은 배너 `실행 기록 재생 · 현재 M1 루프백 실행`은 이번 화면 제목에도 없다. 보이는 제목은 `단계 n/18`이다.
