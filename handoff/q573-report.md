보안 감사 대상

## 변경 파일

- `handoff/pins-inventory.md`
- `handoff/q573-report.md`

제품 코드, 시험, 픽스처, `scripts/scenario_roots.json`, `scripts/ci_scenario_roots.py`는 그대로다. `README.md`, `mesh/README.md`, `proposal/*`, `mesh/scenarios`, `web/x402view`도 그대로다.

## 감사 지점

작업 시작 때 `integration/r21` HEAD는 `4fd436b698fed5f049c034497a77e7f49537c9ca`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`가 그 해시였다. 목록을 쓸 때 그 워킹 트리 HEAD는 `96d01be54075a2b546e76d319bf43621304506d5`이다. 작업 사본 `/workspace/kakao-gateway/wt-q573` 브랜치 `q573-pins-inventory`는 시작 커밋에 둔다. `919c868`의 자손이다. q560~q568은 이 커밋의 조상이 아니다. push하지 않았다.

[핀 목록](pins-inventory.md)은 일곱 종류다. P23 `expected_tree`, 공식 S1~S3 q94 루트, M1 18단계 샘플 루트, `scripts/scenario_roots.json` 런별 루트, `web/mesh/fixtures/*.json` 루트, 속성 시험 고정값, Q94 LIVE. 각 줄에 위치, 저장값 앞 16자, 확인 명령, 확인 출력 한 줄, 재계산 명령, 같이 고칠 파일을 적었다. 동결은 2026-12-09이다. 동결 뒤에 핀을 바꾸면 감사 재요청 사유가 된다. 이번 작업은 핀 값을 바꾸지 않았다.

확인은 저장소 루트에서 `/home/box/gate-venv-t/bin/python`과 `PYTHONPATH=/workspace/kakao-gateway/wt-q573/gateway:/workspace/kakao-gateway/wt-q573`로 했다. P23 출력은 `P23 expected_tree=9099738853ecf514800854c5ce651bdd1b120076 match`이고 `git ls-tree HEAD -- core .gitmodules` 종료 코드는 0이다. `scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`이다. M1은 시드 42 두 번이 `M1 two runs byte-equal`이고 `mesh.verify_audit`는 `{"ok": true, ...}` 한 줄이다. `scripts/ci_scenario_roots.py`는 M3, M4, M5, M6, M7, M8, M9, M8-kakao, B3, B3-x402, B3-x402-v1, B3-x402-sepolia가 모두 `감사 루트 일치`이다. m3~m9 픽스처 노드 루트는 그 핀과 `match`이다. 게이트웨이 해시 시험 다섯 개는 `..... [100%]`이다. SDK P85 다이제스트 시험은 `..................... [100%]`이다. Q94 LIVE 기본 예와 외부 결제는 `Q94_LIVE default match`와 `Q94_LIVE pay-ext match`이다. 명령과 전체 출력 줄은 핀 목록에 있다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. 어긋난 핀은 없다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정하지 않았다. 같은 시드 두 번 실행의 감사 루트 일치는 기존 `scripts/ci_scenario_roots.py`와 M1 두 번 실행으로 확인했다.

`gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. `scripts/ci_gate.sh --only pytest`도 실행하지 않았다. 변경은 이 보고서와 핀 목록이다.

핀 목록 커밋은 `afd2024843e6d3690bdb546a6b5ffe5d20d26151`이다.
