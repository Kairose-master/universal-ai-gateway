보안 감사 대상

# q652 보고서

변경 파일:
- `handoff/rerecord-scenes-0911-run.md`: 장면 09·10·11의 화면·명령·입력 파일을 `/tmp/q652-run`에서 실행한 표, rerecord 게이트, 단계 번호 시험, 인용 커밋 이후 `git diff --stat`이다.
- `handoff/rerecord-readiness-0911.md`: 실행 결과와 어긋난 줄만 고쳤다. PNG 개수, 자막 줄 범위, 순서표 `:11`의 단계 번호와 mesh-term PNG 문장, 장면 11의 B3 자막 줄이다.
- `handoff/rerecord-readiness-recheck.md`: 같은 어긋남을 현재 트리 기준으로 고쳤다. 저장소의 파일 이름은 이것이고, 브리프의 `rerecord-readiness-0911-recheck.md`와 같은 문서다.
- `handoff/q652-report.md`: 이 보고서.

감사자가 봐야 할 지점:
- 제품 코드, M1 18단계 감사 루트, B3 핀, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다. 실행한 M1 루트 네 개와 B3 `audit_root`는 준비 문서의 값과 같다.
- 채팅 서버는 `127.0.0.1:19009` PID 2581546, `127.0.0.1:19010` PID 2588782이다. 화면을 읽은 뒤 그 두 PID만 종료했다.
- 순서표 `:11`은 `0967cf2` 이후 나란히 보기 단계 8·13·16·18을 적고, `mesh-term-0.png`·`mesh-term-1.png`·`mesh-term-3.png`를 장면 11에 둔다. 준비 문서에 남아 있던 "13·18만", "mesh-term-1~3을 M1에 둔다"는 그 커밋보다 앞선 서술이라 해당 줄만 고쳤다.
- 작업 사본의 장면 11 HTML은 현재 gateway `38b467e1`이다. 저장소 밖 `/workspace/kakao-gateway/media/explainer/scenes-v2/`의 term·compare HTML은 옛 gateway `91cb169e`와 네 노드 같음 표를 유지한다. 두 준비 문서는 양쪽 존재를 말하고 바이트 일치는 말하지 않아 그 문장은 그대로 두었다.
- 장면 11 자막의 B3 줄을 화면에 넣으려면 순서표 `:89-99`의 B3 리허설을 먼저 실행한다. q652 실행의 두 `audit_root`는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다.
- 기존 녹화 `rec21/rec-result-mesh.json`의 `mesh.url_after_click`은 `http://127.0.0.1:18861/mesh/`이다. 지시서의 포트는 8766이다.
- 변이 검사는 필요 없다. `gateway/gateway`를 바꾸지 않았다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 작업 사본의 `integration/r21`은 `a40357668cd85292c306d88dce1e2ea9ef6c84d9`이고 `f10a873`의 자손이다. 동결은 2026-12-09다. 작업 사본은 `/workspace/kakao-gateway/wt-q652`, 브랜치는 `q652-rerecord-scenes-0911-run`이다. push하지 않았다.

준비 문서가 인용한 기준은 `18bf70bc26e07624a5915b2942e4fc91f40e3593`과 `f636ece6986b3b2cb1f847db8da4d032dd4a32e7`이다. 둘 다 `a403576`의 조상이다.

## 확인

- 장면 09는 `/tmp/q652-run/s09/m1`에 시드 42, run_id m1을 실행하고 `CHAT_PORT=19009`로 서버를 띄웠다. `web/chat/server.py --help`를 넘겨도 첫 줄은 `모드: 예시(not_configured)`이다. 단계 1부터 18까지 HTTP 200이고 카드 접두와 감사 건수는 문서와 같다. 상태 파일은 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다.
- 장면 10은 `/tmp/q652-run/s10/m1`에서 다시 실행하고 `19010`의 `?view=split&step=8·13·16·18`을 열었다. 네 화면의 열 제목은 컴퓨터 A 시점, 공유 메모리 지도, 컴퓨터 B 시점이다. s09·s10·샘플의 바이트가 같다.
- 장면 11은 `/tmp/q652-run/s11a`와 `s11b`를 두 번 실행했다. 두 `verify_audit`는 `ok` true, `links` 14, `errors` []이고 stdout이 같다. `cmp`는 종료 코드 0이다. 두 파일과 샘플의 바이트가 같다.
- `scripts/ci_scenario_roots.py B3 B3-x402`는 각 런을 두 번 돌려 종료 코드 0, `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord`: 종료 코드 0, `rerecord | PASS`, `OVERALL: PASS`.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_rerecord_step_numbers.py -q -n 4`: 종료 코드 0, 1개 통과.
- `f636ece..a403576`에서 장면 실행 파일을 바꾸는 diff는 `recording-order-r22-final.md` 2줄이다. `18bf70b..a403576`에는 자막 초안 변경이 더 있다. `mesh/run_demo.py`, `mesh/verify_audit.py`, `m1-state.sample.json`, `web/chat/server.py`, `web/mesh/static/`, `scenario_b3_copurchase.py`, `scenario_roots.json`은 두 범위 모두 diff가 없다.

## 시험과 변이 검사

새 시험과 속성 ID 정의는 넣지 않았다. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 바꾸지 않았다. 변경이 handoff 문서뿐이라 `handoff/hr/mutlock2.sh`는 돌리지 않았다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

## 커밋

- `a65c29e03f98155684ec6e6314c367b5ec22620a` 보고서 초안.
- `d831c5af0ea7d219e549623e2ab006025cd3d5f8` `handoff/rerecord-scenes-0911-run.md`.
- `04a516ed8737dc27ef062541eb4d9ee967b0c184` 준비 문서 두 개의 어긋난 줄.
- `75ac61a224973b36f919263cad57ec45e0d19dda` 실행 결과와 위 커밋 목록이 들어 있는 보고서 본문.
