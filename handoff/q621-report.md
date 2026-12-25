보안 감사 대상

# q621 12/6·12/7 결정 입력

## 변경 파일

- `handoff/decision-packet-1206-1207.md` (추가, 커밋 `29e2161a327cbcd1e63dce03e090bbb71207d8b7`)
- `handoff/q621-report.md` (이 보고서. 초안 `9faba0b0de91a4b58a27406c3aa2959437b701e7`)

`git diff --name-only 787101640f838e22980512fb78e5495552ef1650..HEAD`의 산출은 위 두 파일이다.

## 감사자가 볼 지점

- 패킷의 내용 줄은 출처 파일과 줄 번호로 끝난다. 숫자는 그 줄에 있는 값이다.
- x402 선택지는 A, B1, B2, C이다. 파일 정보는 영향받는 파일 칸의 목록이다. 표의 개수는 삭제 핀 키 0·2·2·0과 필요 작업 수 0·9·12·3이다. M9 2명 변형 B의 변경 범위 문장은 "녹화 문서 두 개, 판단 시트 한 줄, 새 픽스처 한 개"이다. 핀 키는 `M9`와 `M9-2owner`이다.
- 변형 A 줄은 `m9-state.json` 덮어쓰기와 실패 시험 4건이다.
- `12/7 보안 검증 요청서` 절은 경로 `handoff/security-audit-r22-request.md`와 P23 위치 두 곳이다. 위치는 `.github/workflows/live-p23.yml`의 `expected_tree=`와 요청서 266행 `expected=`, 267행 `actual=`이다. 요청서 193행·266행·304행의 트리 해시는 서로 다르다. 그 절은 위치 이름을 적는다.
- 이 브랜치에 없는 출처 둘의 줄 번호는 `q616-x402-reduction-options`의 `b684d06`과 `q615-m9-two-owner-switch-plan`의 `7167bf5`이다. 그 두 파일 바이트는 작업 후반의 `integration/r21` `a446cfd`와 같다.
- 제품 코드, 핀, 시험, `security/properties.md`의 변경은 0건이다. 인증 설정과 시크릿 경로는 읽지 않았다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `787101640f838e22980512fb78e5495552ef1650`이다. `integration/r21`도 같은 커밋이었다. 작업 사본은 그 커밋에서 만들었다.
- 보고서 작성 때 `wt-r21`과 `integration/r21`은 `a446cfd06874b270bad229b4073913faa5695639`이다. 이 브랜치는 `7871016`에 둔다.
- 작업 사본 `/workspace/kakao-gateway/wt-q621`, 브랜치 `q621-decision-packet`. push하지 않았다.

## 출처 파일 rg

작업 사본에서 `rg --files --hidden --iglob '**/<경로>' --glob '!.git/**' --sortr modified`를 실행했다.

| 경로 | wt-q621 | 다른 위치 |
| --- | --- | --- |
| `handoff/x402-reduction-options-1206.md` | 출력 없음 | `/workspace/kakao-gateway/wt-q616/handoff/x402-reduction-options-1206.md`, 커밋 `b684d06` |
| `handoff/x402-status-1206.md` | `./handoff/x402-status-1206.md` |  |
| `handoff/m9-fallback-decision.md` | `./handoff/m9-fallback-decision.md` |  |
| `handoff/m9-two-owner-switch-plan.md` | 출력 없음 | `/workspace/kakao-gateway/wt-q615/handoff/m9-two-owner-switch-plan.md`, 커밋 `7167bf5` |
| `handoff/security-audit-r22-request.md` | `./handoff/security-audit-r22-request.md` |  |
| `handoff/freeze-checklist-1209.md` | `./handoff/freeze-checklist-1209.md` |  |

`a446cfd`의 요청서와 동결 점검표는 `7871016`과 바이트가 다르다. 패킷이 인용한 266·267행과 점검표 15·17·19·20행 번호는 그대로이고, 266행 해시와 점검표 19행 문장이 다르다. 인용은 이 브랜치의 `7871016` 본문이다.

## 시험

- 새 시험은 0건이다. 속성 ID는 (속성 ID 없음)이다. 같은 시드 두 번의 감사 루트 시험은 기존 `mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots` 한 건을 실행했다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_scenario_m9_two_owners.py::test_live_p480_p481_m9_owner_roots -q -n 4`: 종료 코드 0. 수집은 94건, 23건, 1건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` 1차: FAIL. `1507 passed, 1 failed, 1 skipped, 0 errors`. 실패는 `tests/live/test_c4_session_split.py::test_p61_session_scope_survives_f5_lock_release`의 `TimeoutError`이다. 로그는 `/tmp/tmp.Gxab9icNxC`이다.
- 같은 시험 단독 2회: 2회 모두 종료 코드 0.
- 같은 게이트 2차: PASS. `1508 passed, 0 failed, 1 skipped, 0 errors`. pytest 로그 마지막 줄은 `1508 passed, 1 skipped, 29 xfailed in 36.80s`이다. 로그는 `/tmp/tmp.1xEU9pdQoQ`이다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값의 파일 변경은 0건이다. `scripts/ci_audit_roots.py`는 실행하지 않았다.
- 제품 코드 `gateway/gateway` 변경이 0건이라 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

- 보고서 초안 `9faba0b0de91a4b58a27406c3aa2959437b701e7`
- 결정 패킷 `29e2161a327cbcd1e63dce03e090bbb71207d8b7`
- 확인 결과를 적은 보고서 `2c0b98b49c0a5e47b2cdae275da26cdb80ced169`
