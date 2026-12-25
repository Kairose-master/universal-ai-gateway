보안 감사 대상

변경 파일: `handoff/audit-request-consistency.md`, `handoff/security-audit-r22-request.md`

감사자가 봐야 할 지점:

1. 요청서는 발송하지 않았다. 메일과 메시지 도구는 쓰지 않았다.
2. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. 이 커밋은 `72748be6854b4b15504800098026dc45dfb94617`의 후손이다. 동결은 2026-12-09이다. 작업 사본은 `/workspace/kakao-gateway/wt-q644`이고 브랜치는 `q644-audit-request-consistency`이다. push하지 않았다.
3. 요청서의 기존 문장은 그대로 두었다. 끝에 `추가 변경(10차 기준)` 절을 붙였다. P23 `expected`와 `actual`은 고치지 않았다. 두 값은 `git rev-parse HEAD:gateway`와 `.github/workflows/live-p23.yml`의 expected_tree와 같다. 접두는 `87a29e895210`이다.
4. 대조 표는 1137행이고 행마다 판정이 있다. 일치 1126행, 불일치 11행이다. 불일치는 아래 절에 있다.
5. 제품 코드 `gateway/gateway`를 바꾸지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없어 실행하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. 같은 시드로 `scripts/ci_audit_roots.py`를 두 번 실행한 출력은 서로 같고 요청서 기록과 같다.

## 불일치

- 5행 기준 커밋 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`는 작업 시작 HEAD의 조상이다. 요청서는 작업 시작 때 integration/r21도 이 커밋이라고 적는다.
- 104행과 105행은 시나리오 런을 12개로 적는다. `scripts/ci_scenario_roots.py --help`와 `scripts/scenario_roots.json`은 13개이다. 본문에 없는 런은 M9-2owner이다.
- 107행은 LIVE-P204를 네 가지로 적는다. `security/properties.md`의 LIVE-P204는 13개 런이다.
- 152행, 155행, 156행의 LIVE-P360은 `security/properties.md`와 `gateway/docs/contract.md`에 정의 행이 없다.
- 193행 트리 접두 `c36dba3dbf46`은 `6b38ff3:gateway`와 같다. 현재 HEAD:gateway 접두는 `87a29e895210`이다.
- 272행부터 285행의 재현 출력은 12줄이다. 같은 명령을 실행하면 13줄이고 M9-2owner가 들어 있다. 종료 코드는 0이다.
- 293행과 304행의 트리 접두 `7a42755f8d7c`는 `45f2ddf:gateway`와 같다.

## 추가 변경

q552 병합 `e336be32061bb823744a3bc5bcbea00d243ec51d` 이후 본표에 없던 항목을 요청서 끝에 적었다. LIVE-P450 이후 속성 ID, Host 거절 계약, 빌더 컨테이너 안 점검, x402 변형, 회귀 시험 파일 변경이 들어 있다. 확인 명령은 그 절의 표에 있다.

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_audit_request_pins.py gateway/tests/test_pins_inventory.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`의 종료 코드는 0이다. `--collect-only`는 119건이다.
- `scripts/ci_audit_roots.py` 두 번의 출력은 같다. S1 접두 `27183bff058e`, auto 7, held 1. S2 접두 `5a57d162134c`, auto 2, held 0. S3 접두 `3f48bae76590`, auto 1, held 2. 마지막 줄은 `ROOTS 3/3 match`이다.
- `scripts/ci_scenario_roots.py`의 종료 코드는 0이다. 13개 런이 감사 루트 일치이다.
- gitleaks git과 dir의 결과는 history 0, tree 0이다. `security/gitleaks-baseline.json`의 목록 길이는 32이다.

## 커밋

추가 절 커밋은 `2b10a169c5e80395f16582c43792506a0f9ae83c`이다. 대조 표 커밋은 `192359c3e4e2aa9e2edbb45eed65e61bf0ba3ddb`이다. 보고서 초안 커밋은 `25f5409fb39686ff50fdca1bdf95f019e41e6ada`이다. 보고서 본문 커밋은 `4492d16e73079ea0ce0e62d33400daea4ac25ccc`이다. 이 SHA 기록은 그 다음 커밋이다. push하지 않았다.
