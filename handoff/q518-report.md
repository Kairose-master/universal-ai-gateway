보안 감사 대상

- `proposal/00_toc.md`의 MCP 도구 집합, S2 발신 거부, 오너 승인 미리보기, 외부 제출 요건을 확인한다.
- `proposal/01_problem.md`의 S2 설명과 외부 조사 자료가 필요한 문장을 확인한다.
- `proposal/02_impl_status.md`의 로컬 승인 화면, 선택 브라우저 포트, 모의 카카오 토큰 비교, 9절 제출 근거를 확인한다.
- `proposal/03_scenario_matrix.md`의 기준 커밋, 판정 목록 시험, 기존 S1~S3 핀을 확인한다.
- `handoff/proposal-run-check.md`의 q518 실행 결과와 q511 대조 행의 갱신 기록을 확인한다.
- `handoff/q518-report.md`의 실행 결과와 커밋을 확인한다.

## 기준과 감사 범위

- 확인 시각은 2026-12-04 02:19:08 Asia/Seoul이다.
- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 출력은 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이다.
- 브랜치는 `q518-proposal-evidence-fix`이다.
- 공지 탭, 빌더 가이드, 시상 문구 원문, 최종 코드 이식 범위와 사용자 조사에는 근거 필요 표시를 남겼다. q511의 README와 mesh README 항목은 원문 수정 범위 밖이므로 점검표에 사유와 기존 판정을 기록했다.
- 문서 변경에 기존 속성 ID를 인용했다. 제품 코드 변경이 없어 변이 검사는 해당하지 않는다.

## 명령 결과

- `scripts/ci_audit_roots.py`는 공식 S1~S3에서 `ROOTS 3/3 match`를 출력했다. `gateway.demo.run`의 판정 목록 길이는 S1 8, S2 7, S3 9다.
- M1은 seed 42, run ID `m1`로 실행해 18단계를 확인했다. `mesh.verify_audit`는 `ok: true`, `links: 14`, `errors: []`를 반환했다. `test_live_p325_m1_twice_matches_pin`은 같은 시드 두 실행의 루트와 기존 핀을 비교했다.
- `scripts/ci_scenario_roots.py`는 M3~M9, B3, B3-x402의 감사 루트 일치를 출력했다.
- 목차 링크 시험에서 IR 디렉터리 링크가 실패해 인라인 경로로 수정했다.

- `/home/box/gate-venv-t/bin/python -m pytest … -q -n 4 -o addopts=`로 속성 ID 정의·참조, 목차 링크, 데모 격리 시험을 실행해 121건이 통과했다.
- 전체 게이트 재시도 전에는 M1 문서 핀 시험의 두 번째 런에서 private-B 노드가 기동 중 종료됐다. 재시도한 `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`는 1476건 통과, 1건 건너뜀, 실패·오류 0건을 출력했다.

## 커밋

문서 갱신 커밋은 fcc6463bd9fa0a6419c167f6f2d134db8db32ca4이다.
