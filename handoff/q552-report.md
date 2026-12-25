보안 감사 대상

변경 파일: `handoff/security-audit-r22-request.md`

감사자가 봐야 할 지점:

1. 첫 줄은 `초안, 발송 전 사용자 확인 필요`이다. 이 초안은 보내지 않았다.
2. 기준 커밋은 feat/r21-multihost `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 integration/r21도 이 값이다. 동결은 2026-12-09이다.
3. 변경 파일 표는 q508 목록에 `handoff/r22-batch3-report.md`, `handoff/r22-batch4-report.md`의 12/7 감사 대상과 `716bcf8..45f2ddf`의 `gateway/gateway`, `mesh`, `web`, `deploy`, `scripts` 차이를 더했다. 행마다 변경 요지 한 줄, 속성 ID, 시험 파일이 있다. 속성 ID가 없는 행은 (속성 ID 없음)이다.
4. 채팅 Host 거절 본문은 LIVE-P370이고 바이트는 `{"error":"invalid_host"}`이다. 뷰어 토큰 파일 검사는 LIVE-P400~LIVE-P409이다. 모임 키의 단일 주인 기밀 해제는 LIVE-P410 `meetup_multisign_only`이다. M9의 새 taint 표는 위상 주인 owner-A, owner-B, owner-C이다.
5. B3 x402 v1과 `eip155:84532`는 P906~P909이다. 녹화 화면 Host는 LIVE-P450~LIVE-P452이고 LIVE-P452는 예상 실패다. 빌더 점검은 LIVE-P390~LIVE-P395이다. gitleaks 전역 allowlist는 `decision-tue-1500-a`와 `decision-tue-1500-b`만 match한다.
6. 재현 명령은 `scripts/ci_gate.sh --skip-mutants`, `PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh`, `scripts/ci_scenario_roots.py`, `scripts/ci_audit_roots.py`이다. 받은 핀 출력은 요청서 끝에 있다.

## 기준

작업 사본은 `/workspace/kakao-gateway/wt-q552`이고 브랜치는 `q552-security-audit-request-update`이다. 부모는 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`이며 `c5b385a`의 후손이다. push하지 않았다.

## 시험

제품 코드와 시험을 수정하지 않았다. 새 속성 ID를 만들지 않아 `security/properties.md`에 정의를 추가하지 않았다. 시나리오 시험을 새로 두지 않았다.

- `/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py`는 S1·S2·S3 OK, `ROOTS 3/3 match`이다. 출력 루트는 요청서에 적은 값과 같다.
- `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py`는 런 12개가 `감사 루트 일치`이고 종료 코드 0이다.
- P23 `git rev-parse HEAD:gateway`는 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`이고 `.github/workflows/live-p23.yml`의 expected_tree와 같다.
- `scripts/ci_gate.sh --only p23,gitleaks,rerecord,diffcheck`는 OVERALL PASS이다. gitleaks는 history=0 tree=0, diffcheck는 clean이다. 로그는 `/tmp/q552-ci-lite`이다.
- `scripts/ci_gate.sh --only pytest`는 1487 passed, 1 skipped, 29 xfailed, OVERALL PASS이다. 로그는 `/tmp/q552-pytest`이다.
- `PY=/home/box/gate-venv-t/bin/python LOGDIR=/tmp/q552-final4 bash scripts/final4.sh`는 DONE OVERALL=PASS이다. 로그의 핀 줄은 `ROOTS 3/3 match`, `M9 감사 루트 일치`, `P23 expected_tree=7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7 match`이다.

`gateway/gateway` 제품 코드를 바꾸지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없어 실행하지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `scripts/ci_audit_roots.py`와 pytest가 그 기대값으로 통과했다.

## 커밋

요청서와 보고서 본문 커밋은 `c01152f3fed5e4ed773d9ca52e2b60d0b7a1348b`이다. 이 SHA 기록은 그 다음 커밋이다. push하지 않았다.
