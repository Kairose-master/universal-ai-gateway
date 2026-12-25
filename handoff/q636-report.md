보안 감사 대상

변경 파일

- `handoff/memory-split/x402-demo-script.md` (11행)
- `handoff/x402-demo-script-check.md`
- `handoff/q636-report.md`

감사자가 봐야 할 지점

1. 대본 11행은 결제 요약이다. 실행 전 화면 칸에는 수취인 `mock-merchant-01`와 통화 KRW가 있었다. 그 jq 표준 출력은 `payment_amount` 40126과 x402의 `payment_required` 1, `headers_built` 1, `verify` 1, `settle` 1, `status` 200, `payment_response` true이다. 같은 JSON의 `plan.payee`는 `mock-merchant-01`이고 `plan.currency`는 `KRW`이다. 화면 칸에서 수취인·통화 문구를 뺐다. 읽을 문장의 40126 KRW는 그대로다.
2. 장면 표 8행의 명령, 기대, 실제 출력, 판정은 `handoff/x402-demo-script-check.md`에 있다. 고친 대본 줄은 11행이다. 나머지 7행은 기대와 실행이 같다.
3. v2 `mock:test` 루트 접두사는 `ef43fa5b`이다. v1과 v2 `eip155:84532` 루트 접두사는 `9bafb381`이다. `scripts/scenario_roots.json`의 B3, B3-x402, B3-x402-v1, B3-x402-sepolia와 같다. 전체 해시는 대조표에 있다. v1 JSON과 v2 Sepolia JSON은 `cmp` 종료 코드 0이다.
4. 화면 서버는 이 작업이 띄운 PID만 종료했다. 포트 19536의 PID `2216440`과 포트 8768의 PID `2231401`이다. 종료 뒤 두 PID는 없다. 19536의 `wait` 종료 코드는 143이다. 허용 Host `127.0.0.1`은 `HTTP/1.0 200 OK`, `text/html; charset=utf-8`, 1857바이트이다. 목록 밖 Host `outside.example`은 `HTTP/1.0 400 Bad Request`, 본문 `{"error":"invalid_host"}`이다. 기록의 `x402.network`가 `base-mainnet`일 때와 `eip155:8453`일 때 종료 코드는 2이고, 표준 오류는 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.`이다.
5. 1행 JSON, 2행 JSON, 같은 v2 명령의 세 번째 실행은 `cmp` 종료 코드 0이다. 2행 로그의 402는 한 줄이고 호스트는 `127.0.0.1`, 포트는 `42009`이다.
6. 제품 코드, 시험, 핀, `security/properties.md`는 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `6f5673869daf7a0b9786d98f471bdb377bcbace1`이다. 같은 시점의 `integration/r21`도 이 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q636`, 브랜치는 `q636-x402-demo-script-check`이다. 동결일은 2026-12-09이다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`에 정의 행을 추가하지 않았다. 같은 시드 두 번의 감사 루트 비교는 기존 `scripts/ci_scenario_roots.py` 한 경로다. 각 런을 두 번 실행해 핀과 같다.

`scripts/ci_scenario_roots.py`는 결제 런의 작업 디렉터리를 `gateway/`로 둔다. 장면 명령에 쓴 상대 `PYTHONPATH=gateway:.`를 그 프로세스에 물려 주면 종료 코드 1이다. `PYTHONPATH`를 비운 실행의 표준 출력은 다음 세 줄이고 종료 코드는 0이다. 표준 오류는 비어 있다.

```
B3-x402 감사 루트 일치
B3-x402-v1 감사 루트 일치
B3-x402-sepolia 감사 루트 일치
```

시험

- `env -u PYTHONPATH /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_x402_sheets_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` 종료 코드 0. junit tests 119, failures 0, errors 0, skipped 0.
- `env -u PYTHONPATH GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`는 `OVERALL: PASS`, `1513 passed, 0 failed, 1 skipped, 0 errors`이다.
- `gateway/gateway` 제품 코드 변경이 없다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

커밋

- `fdc6ce9d7b6e8e392c86a08991f6fac2fd001515` 보고서 초안
- `b74c4b5406ba4c33678bada8b6b0a86a20bf9f84` 대조표와 대본 11행
- `ed34a8a50c510be111ced7dfa196bc727ed15c7f` 보고서 본문
