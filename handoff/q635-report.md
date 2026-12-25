보안 감사 대상

# q635 웹 화면 세 곳의 루프백 실제 점검 보고서

## 변경 파일

- handoff/web-surfaces-check.md (새 파일, 경로별 실측 표)
- handoff/q635-report.md (이 보고서)
- web/chat/README.md
- web/mesh/README.md
- web/x402view/README.md

서버 코드, 시험, `security/properties.md`는 바꾸지 않았다.

## 감사자가 볼 지점

1. 잘못된 메서드 응답이 서버마다 다르다. chat은 지도 경로에서만 405를 주고 지도 밖 POST는 404, HEAD·PUT·DELETE는 501이다. mesh와 x402view는 GET·HEAD 외 전부 501이다. 브리프가 기대한 405와 다르며, 코드 수정 범위 밖이라 README에 실제 동작만 적었다.
2. chat은 `do_HEAD`가 없어 `HEAD /`가 501이다. mesh와 x402view의 HEAD는 200이다.
3. 실시간 경로 `/api/live-state`는 첫 요청에서 폴러를 시작하므로 첫 응답이 503 `{"error":"live unavailable"}`이다. 노드가 꺼져 있으면 계속 503이다. 두 README에 적었다.
4. 실시간 응답(steps 33개)을 묶음 JSON의 token·key·secret 이름 필드 값 58개와 대조했다. 일치 3건은 모두 공용 항목 키 `meeting...`였고 토큰·서명 키 값은 응답에 없었다. 대조 스크립트는 값을 출력하지 않았다.
5. 목록 밖 Host(`evil.example`)는 세 서버 모두 400 `{"error":"invalid_host"}`였다. mesh `--host ::1`에서 `[::1]:19069`와 `localhost`는 200이었다.
6. 정적 루트 밖 경로(`/static/..%2fserver.py`, `/mesh/..%2f..%2fchat%2fserver.py`, `/..%2fserver.py`)는 404였다.
7. 코드 읽기로 본 관찰(실측하지 않음): chat의 `POST /api/conversations`는 `_examples`에 항목을 더하며 상한이 없다. README의 32개 상한은 실제 비서 대화 레지스트리에만 걸린다. 인증 없는 루프백 화면이라 영향은 로컬 프로세스에 한정된다. 서버 코드 수정은 범위 밖이라 기록만 한다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `6f5673869daf7a0b9786d98f471bdb377bcbace1`. integration/r21과 같고 feat/r21-multihost `6f56738`이다.
- 작업 사본: `/workspace/kakao-gateway/wt-q635`, 브랜치 q635-web-surfaces-check. push하지 않았다.

## 수행 내용

1. 세 README와 server.py를 읽어 화면·정적·JSON·거절 경로를 표로 만들었다(handoff/web-surfaces-check.md).
2. `python -m mesh.run_demo --dir $W/mesh --json`과 `gateway/scripts/scenario_b3_copurchase.py --payment x402 --json`으로 임시 디렉터리 `/tmp/q635.cC40`에 입력을 만들었다. chat 19066(`GATEWAY_MESH_STATE`), mesh 19067(`--state`), x402view 19068(`--result`), mesh `::1` 19069(`--run m3`), 실시간 확인용 mesh 19070과 chat 19071(`MESH_BUNDLE`, 노드 네 개 별도 기동)을 띄웠다. 경로마다 `curl -sS -o /dev/null -w '%{http_code}'`와 본문 첫 80바이트를 기록했다. 표의 행은 모두 실제 요청 결과다.
3. 어긋남과 README 수정:
   - chat README 23행: README는 "처음 W 화면을 열 때" 실행한다고 적었다. 실제로는 `main()`이 `workflow_screen()`을 불러 기동 중 포트를 열기 전에 실행기가 돈다. 문장을 실제 순서로 고쳤다.
   - chat README 63행: 시작 로그는 모드 줄과 주소 줄 두 줄이다. 고쳤다.
   - chat README 누락: `/mesh/`, `/api/state`, `/api/mesh/state`, `GATEWAY_MESH_STATE`, `/memory_map.*`, 실시간 503, 지도 경로 405, 그 밖 404·501을 "지도 경로와 거절 응답" 절로 더했다.
   - mesh README 누락: 경로 목록, GET·HEAD만 받음, 404·501 HTML 본문, 실시간 503을 더했다.
   - x402view README 누락: 경로 `/`·`/index.html`, 질의 문자열이 붙으면 404, 다른 메서드 501과 본문 `Request rejected`를 더했다.
4. 띄운 PID 11개만 `kill PID`로 종료했다(pkill 사용 안 함). 자식 프로세스는 없었다. 종료 뒤 출력:

```
gone 2176436 / 2176437 / 2176438 / 2176439 / 2179863 / 2181560 / 2181561 / 2181562 / 2181563 / 2181980 / 2181981
$ ss -ltn | grep -E ":(1906[6-9]|1907[01])\b"
(출력 없음, exit 1)
curl 127.0.0.1:19066 -> 000
curl 127.0.0.1:19067 -> 000
curl 127.0.0.1:19068 -> 000
curl 127.0.0.1:19070 -> 000
curl 127.0.0.1:19071 -> 000
curl [::1]:19069 -> 000
node port 46045 closed
node port 47051 closed
node port 50149 closed
node port 38463 closed
```

5. 시험:
   - README 수정 전 `pytest web/chat/tests web/mesh/tests web/x402view/tests web/tests -q -n 4`: 131 passed.
   - README 수정 뒤 같은 대상에 문서 시험(`test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_doc_commands_dryrun.py`, `test_readme_run_list.py`, `test_doc_roots_are_pinned.py`, `test_proposal_marks.py`, `test_readme_commands_exist.py`, `test_ci_gate_only_names.py`)을 더해 실행: rc=0, 267개 통과(요약 줄은 출력되지 않아 점 개수로 셌다).
   - `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: `pytest | PASS | 1513 passed, 0 failed, 1 skipped, 0 errors`, OVERALL PASS. `GATE_PYTHON` 없이 처음 실행했을 때는 시스템 `python3`에 pytest가 없어 FAIL이었다.

## 재현성과 고정값

- B3 x402를 같은 시드(기본 42)로 두 번 실행했다. 두 `audit_root`가 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`로 같고, `scripts/scenario_roots.json`에 고정된 값과 같다.
- mesh M1을 두 번 실행했다. 노드 네 개의 감사 루트(`sha256:084e23a8e2c7...`, `38b467e19b1d...`, `b9f0cec95a7c...`, `2e6bdebad953...`)가 두 실행에서 같고 18단계이며, private-A 루트는 `mesh/DESIGN.md`의 고정값과 같다.
- M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

## 시험·속성 ID·변이 검사

- 새 시험은 두지 않았다. 따라서 새 속성 ID도 없고 `security/properties.md`는 바꾸지 않았다.
- 제품 코드(gateway/gateway)를 바꾸지 않았으므로 `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다.

## 커밋

- 44d3ef8 표와 보고서 초안
- 3098ee8 README 세 곳 수정
- f09377be8ed32ae4ee9a2833958d2d1882bfae72 보고서 본문
- 22436b7 SHA 기록
- 6820aba 문체 수정(대비 부정 문장 두 곳)
- 이 목록을 갱신한 커밋이 브랜치 끝이다. `git log --oneline 6f56738..q635-web-surfaces-check`로 확인한다.
