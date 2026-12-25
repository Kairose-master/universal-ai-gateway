# Codex 후속 — 픽스처·계약 상수 검사

작업 디렉터리: `/workspace/kakao-gateway/gateway`
문체: 주석과 docstring은 긍정문으로 바로 적는다.
계약: `docs/contract.md` 5절, `gateway.types`.
로컬만 작업한다. git 커밋과 push는 하지 않는다.

## 작성할 파일만

`tests/test_contract_fixtures.py`

검사 내용:
- 공식 IR `fixtures/ir/s1-meeting.json`, `s1-meeting-core.json`, `s2-document.json`, `s3-payment.json`의 플로우 비트와 노드가 계약 5절과 같다. S1 공식 IR은 WD와 F16/F17을 포함한다.
- `fixtures/cal/s1.json` 교집합 한가함 슬롯은 `s2` 하나다.
- `gateway.types.SCENARIOS`는 `S1`,`S2`,`S3`이다. `TEST_ONLY_IR`는 `S2b`이다. `PLAN_PROPOSE_TOOL`은 `gw.plan.propose`이다. `EXPECTED_STEP_COUNTS`는 S1 (7,1), S2 (2,0), S3 (1,2)이다.
- 패키지 소스(`gateway/*.py`, `adapters/*.py`, `tests/*.py`, `scripts/*.py`)에 도구 이름 `gw.plan.propose`가 있고, 식별자 문자열 `gw.plan.submit`은 등장하지 않는다(주석 포함).

## 손대지 않는 파일

모든 구현 모듈, 기존 테스트, 픽스처, 어댑터, 스크립트. 이 테스트 파일만 추가한다. 특히 `demo.py`, `api.py`, `enforce.py`, `policy.py`, `test_s1_properties.py`, `step_counts.py`는 읽기만 한다.

완료:

```bash
cd /workspace/kakao-gateway/gateway
.venv/bin/python -m pytest tests/test_contract_fixtures.py
```

통과할 때까지 테스트 파일만 고친다.
