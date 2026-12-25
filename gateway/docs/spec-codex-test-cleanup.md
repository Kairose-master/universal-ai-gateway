# Codex 세션 C — 겹치거나 구현 세부만 보는 테스트 정리

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: 테스트 docstring은 긍정문으로 적는다.
이 세션은 아래 「쓸 수 있는 파일」만 고친다. 그 밖의 경로는 읽기만 한다. 프로덕션 코드(`gateway/`, `adapters/`, `scripts/`, `fixtures/`, `policies/`, `Dockerfile`, `pyproject.toml`)는 수정하지 않는다. 커밋·push·배포·실결제는 하지 않는다.

병렬 세션이 동시에 돌아간다.
- 세션 A(Cedar): `tests/test_cedar_properties.py`를 **새로 작성**한다. 이 파일은 만들지도 고치지도 삭제하지도 않는다. 아직 없으면 기다릴 필요 없이 무시한다.
- 세션 B(Docker): Docker 파일만.
- Claude: `tests/test_mcp_properties.py`를 **새로 작성**한다. 이 파일은 만들지도 고치지도 삭제하지도 않는다.

## 쓸 수 있는 파일 (이 목록만, 기존 파일 수정·삭제는 허용, 새 파일 추가는 금지)

- `tests/test_approval.py`
- `tests/test_audit.py`
- `tests/test_contract_fixtures.py`
- `tests/test_crypto.py`
- `tests/test_demo_run.py`
- `tests/test_intent.py`
- `tests/test_jcs.py`
- `tests/test_labels.py`
- `tests/test_machine.py`
- `tests/test_memory.py`
- `tests/test_plan_ir.py`
- `tests/test_policy_properties.py`
- `tests/test_s1_properties.py`
- `tests/test_s2_properties.py`
- `tests/test_s3_properties.py`
- `tests/test_step_counts.py`

## 정리 규칙

남기는 테스트는 다음 세 갈래에 직접 연결되어야 한다.

1. `security/properties.md`의 속성 ID (함수 이름에 ID가 들어 있는 것이 기본)
2. `docs/contract.md`의 공식 판정 스텝(S1·S2·S3 스텝 id와 이유 코드) 또는 계약에 적힌 픽스처/도구 이름 동결
3. seed 42, 10회 재현(`verdicts`와 `audit_root` 동일, `steps_auto`/`steps_held`)

겹침: 같은 속성 ID나 같은 판정 스텝을 여러 파일이 반복하면, `tests/test_s1_properties.py` / `test_s2_properties.py` / `test_s3_properties.py` / 공식 `/demo/run` 경로(`test_demo_run.py`의 시나리오 스텝·재현)를 정본으로 남기고 다른 파일의 중복 케이스를 제거한다.

구현 세부만 확인하는 예: 헬퍼 함수의 내부 분기, JCS/암호 라운드트립의 부가 케이스, marking 비트 산술만 보는 케이스, 픽스처 경로 문자열, import 가능 여부, 에러 메시지 문구. 이런 케이스는 제거한다. 레이블 격자 비교·서명 검증·enabled/`fire`처럼 속성 ID의 전제가 되는 최소 단위 검사는, 해당 속성 테스트가 이미 커버하면 중복으로 제거한다.

새 테스트를 추가하지 않는다. 속성 ID가 빠진 기존 테스트를 「남기는」 경우에는 이름을 ID에 맞게 바꾸거나, 이미 ID 테스트가 있으면 삭제로 처리한다.

정리 뒤 `python -m pytest`로 남은 테스트가 모두 통과해야 한다. 공식 시나리오 속성(S1-P01–P20, S2-P01–P15, S3-P01–P17)과 `/demo/run` 판정 스텝, 10회 재현, `steps_auto`/`steps_held` 기대값(S1 7/1, S2 2/0, S3 1/2)은 반드시 남아 통과해야 한다.

완료 후 삭제한 테스트 목록과 남긴 이유(속성 ID 또는 계약 스텝)를 표준출력에 짧게 적는다. 로컬 git 커밋과 push는 하지 않는다.
