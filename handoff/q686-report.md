보안 감사 대상

변경 파일은 다음 두 개이다.

- `handoff/demo-ui-review-run.md`: 화면별 응답 4740행. 경로, 질의, 메서드, 상태 코드, Content-Type, 본문 바이트 수, 문구 확인.
- `handoff/q686-report.md`: 기준 커밋, 기동 PID, 감사 지점.

감사자가 볼 지점:

1. 제품 코드, 시험, 픽스처, `security/properties.md`, 감사 루트 핀은 그대로다. 표의 값은 127.0.0.1 실측이다.
2. chat의 HEAD 646행은 GET과 다르다. 지도 경로는 405, 그 밖은 501이다. mesh 세 프로세스와 x402view의 HEAD 1661행은 GET과 상태 코드가 같고 `Date`를 뺀 헤더가 같다.
3. 허용 목록 밖 Host(`evil.example`, `localhost:bad`)는 400 `{"error":"invalid_host"}` 24바이트이다. 없는 경로는 chat 404 JSON 21바이트, mesh 404 HTML 330바이트, x402view 404 `Request rejected` 16바이트이다.
4. mesh와 x402view의 POST·PUT·DELETE·OPTIONS·PATCH는 501이다. chat의 POST는 구현되어 없는 경로에서 404이고, 지도 경로의 GET 이외 메서드는 405이다. chat의 지도 밖 PUT·DELETE·OPTIONS·PATCH·HEAD는 501이다.
5. x402view의 `layout=rec`, `view=rec`, `rec=1`은 404이다. 기본 배치와 기록 다섯 줄은 질의 없는 `/`의 3884바이트 한 문서에 있다. 요약 `<dd>` 16개는 비어 있지 않다.
6. live `/api/live-state`는 재기동 직후 503 28바이트, 이후 200 938바이트이다. 단계는 0건이고 뷰어 토큰 문자열은 0건이다. 카드 요소는 없고 스크립트는 `아직 단계가 없어요`를 둔다.
7. HTML이 가리키는 정적 파일과 글꼴 3개는 200이다. 깨진 링크는 없다. `drawItems` 259회에서 빈 카드 필드는 0개이다.
8. 시드 42 B3 x402를 두 번 실행한 감사 루트는 같다. 전체 값은 `handoff/demo-ui-review-run.md`에 있다. S1·S2·S3 세션 루트는 q94 핀과 같다. M1 샘플 15509바이트는 파일과 같다.
9. 속성 ID는 (속성 ID 없음)이다. `handoff/`는 `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`의 검사 디렉터리 밖이라 `security/properties.md`는 바꾸지 않았다.
10. 제품 코드 `gateway/gateway` 변경이 없으므로 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다. 변이 단계는 실행하지 않았다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `87865ee453875cc7c7924bb0855f91fc6b3374b4`이다. `integration/r21`과 같다. feat/r21-multihost `f10a873`의 자손이다. 동결일은 2026-12-09이다. 브랜치는 `q686-demo-ui-review-run`이고 push하지 않았다.

초안 커밋은 `4409235027b443b45ac03f7094d4b7b689214ae4`이다. 응답 표 커밋은 `1d4b5b5e69d4c958b27f47737f958a2f564c53b1`이다.

## 측정

서버는 19086부터 19090까지 루프백에 띄웠다. 노드 포트는 19100, 19101, 19111, 19112이다. PID는 chat `3336035`, mesh split `3336037`, mesh trio `3336038`, mesh live `3336039` 후 재기동 `3352829`, x402view `3336040`, hub `3336041`(자식 `3336127`, `3336128`), A `3336042`(자식 `3336136`), B `3336043`(자식 `3336137`)이다.

부모 8개에 SIGTERM을 보냈다. `3336039`는 측정 도중 이미 종료돼 있었다. 확인 시점에 나열한 PID는 모두 없고, 19086–19090과 19100, 19101, 19111, 19112는 수신 대기가 없다.

채팅 시작 로그는 `모드: 예시(not_configured)`와 `http://127.0.0.1:19086`이다. 응답 표, 문구, 링크, 카드는 `handoff/demo-ui-review-run.md`에 있다. Headless Chrome `--dump-dom`은 20초 제한에서 종료 코드 124와 본문 0바이트였다.

## 시험

표 커밋 전에 `gateway/tests/test_report_headers.py`, `test_docs_whitespace.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_handoff_links_exist.py`를 `/home/box/gate-venv-t/bin/python -m pytest -q -n 4`로 실행했다. 다섯 파일은 통과했다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` 첫 실행은 pytest FAIL, 1608 passed, 1 failed, 1 skipped, 0 errors이다. 실패 시험은 `tests/test_report_commit_shas.py::test_live_p623_report_commit_shas`이고 대상은 당시 17행 B3 감사 루트의 앞 40자리이다. 그 연속 표기를 뺀 뒤 같은 명령을 다시 실행했다. pytest는 PASS, 1609 passed, 0 failed, 1 skipped, 0 errors이고 OVERALL은 PASS이다. 변이 단계는 두 실행 모두 건너뛰었다.
