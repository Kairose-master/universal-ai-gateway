보안 감사 대상

## 변경 파일

- `handoff/freeze-status-r22.md`에 기획서-실행 일치, 녹화 순서, 재녹화 목록, 빌더 엔드포인트 점검의 상태, 근거 경로, 남은 작업, 담당 브리프를 한 표로 적고, 항목마다 동결까지 남은 작업을 파일 한 줄로 적는다.
- `handoff/q543-report.md`에 기준 커밋, 감사 지점, 시험 결과를 적는다.

## 감사 지점

- 현황표의 네 행은 모두 진행 중이다. 각 행의 근거 경로는 둘 이상이고, 그 경로는 이 브랜치의 부모 트리에 있다.
- q533 촬영 지시서는 부모 트리에 없다. 현황표는 브랜치 `q533-rerecord-shotlist`의 `11465b36629bb6fe8bda38f3ce480c0f60537098`을 남은 작업으로 적는다.
- 제품 코드, 픽스처, 시험, `security/properties.md`, 공식 핀은 변경하지 않았다. 속성 ID는 (속성 ID 없음)이다. 정의 행을 추가하지 않았다.
- M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 기준 커밋 그대로다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `872902b76148a7c1fc5350a2c659b76fc5389a0e`다. 이 커밋은 `21e0aaf`의 자손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q543`이고 브랜치는 `q543-freeze-status-table`이다. 사본을 만들 때 `feat/r21-multihost`는 `09068e308e6a749feb67c44861b6fcb45cd580e0`였고, 이 브랜치는 그 커밋에서 갈라진다. push하지 않았다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 4`는 종료 코드 0이다. 116건이 통과했다. 같은 시드로 두 번 돌려 감사 루트를 비교하는 시험은 기존 `test_live_p325_m1_twice_matches_pin` 한 건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`는 OVERALL PASS다. pytest 로그는 1,481건 통과, 1건 건너뜀, 29건 예상 실패다. 로그는 `/tmp/tmp.uv93WNPKDq`다.

## 커밋

현황표와 이 보고서를 넣은 커밋은 `10fc9d89f49ebe2f5384596d12429dd2417cd57b`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
