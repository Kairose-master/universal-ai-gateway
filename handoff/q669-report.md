보안 감사 대상

- `web/mesh/static/memory_map.js`, `memory_map.css`의 M9 3열 렌더링과 단계 탐색
- `web/mesh/tests`의 열 배정 재현성과 단일 배정 시험
- `security/properties.md`의 LIVE-P520 정의와 시험 연결
- `web/mesh/README.md`의 시연 경로
- `handoff/q669-report.md`의 실행 기록

작업 시작 시 integration/r21은 `716fe5086901c61e695a9e92286536cc2083f235`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `4fee54f0d4d4cfaec2142fcd5118ca56ac18b493`다.

## 화면 배치와 감사 지점

1280×720에서 열 너비는 왼쪽 320px, 가운데 576px, 오른쪽 320px이다. A를 왼쪽에 두고 B와 C를 오른쪽에 위아래로 배치해 가운데에 요청 경로, 판정 사유, 게이트웨이·공용 노드와 공용 항목을 표시할 폭을 확보했다. 개인 노드와 현재 단계의 타임라인 항목은 화면 안에 들어온다. 이전 타임라인 항목은 각 목록에서 스크롤해 확인할 수 있다.

`memory_map.js`의 단계별 열 목록을 화면 렌더링과 LIVE-P520 시험이 함께 사용한다. 시험은 M9 상태를 별도 Node 프로세스에서 각각 읽어 만든 전 단계 열 목록을 바이트로 비교하고, 각 노드의 단일 배정과 현재 주인 노드의 강조를 검사한다. 같은 시드로 두 번 실행하는 M9 감사 루트 검사는 기존 재현성 시험을 사용했다.

정적 JS·CSS 응답을 저장소의 현재 파일과 대조하는 기존 시험을 확인했다. 고정 해시나 고정 본문 기대값의 갱신은 없었다. 변경 범위는 `web/mesh`, `security/properties.md`, 이 보고서다. `gateway/gateway` 제품 코드 변경이 없어 변이 검사는 필요 없다.

## 서버와 브라우저 확인

서버는 `127.0.0.1:19669`에 띄웠다. `--run` 선택지는 M8까지여서 `--state web/mesh/fixtures/m9-state.json`을 사용했다. Chrome의 1280×720 뷰포트에서 18개의 `/?view=trio&step=N`을 각각 열고 HTML과 `/memory_map.js` 응답, 렌더링된 노드와 강조 위치를 확인했다. 각 단계에서 제목, 노드 카드, 현재 타임라인 항목, 요청 경로·사유, 공용 항목 및 검증 결과의 화면 경계를 검사했다.

| 단계 | HTML | JS | 왼쪽 | 가운데 | 오른쪽 | 강조된 개인 노드 |
|---:|---:|---:|---|---|---|---|
| 1 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 2 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 3 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 4 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-B (오른쪽) |
| 5 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-B (오른쪽) |
| 6 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-B (오른쪽) |
| 7 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-C (오른쪽) |
| 8 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-C (오른쪽) |
| 9 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-C (오른쪽) |
| 10 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 11 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-B (오른쪽) |
| 12 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-C (오른쪽) |
| 13 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 14 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-C (오른쪽) |
| 15 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 16 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 17 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |
| 18 | 200 | 200 | private-A | gateway, shared | private-B, private-C | private-A (왼쪽) |

◀와 ←로 18에서 17로, ▶와 →로 17에서 18로 이동했다. 첫 단계의 이전 버튼과 마지막 단계의 다음 버튼이 비활성화되는 것을 확인했다. 검증 후 시연 서버 PID `2791967`만 종료했다.

## 커밋

- 보고서 초안 `348b3ecde8c9e8b499e334affcf4957d832cef5a`
- 화면과 사용법 `bc30423c57ff006e127f5116105502ab57bd9ae4`
- LIVE-P520과 시험 `216336714236087cc59803aed6a0b38ad3b217c4`
- 브라우저 실행 기록 `9f8298a4c10e88acdd95273a59fa70dbf589fa62`

## 시험 결과

- `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4`에서 132개가 통과했다.
- `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_live_p330_p334_m9_same_seed`, `test_live_p339_m1_and_s_pins_unchanged`가 통과했다.
- `scripts/ci_audit_roots.py`가 공식 S1~S3 감사 루트 세 건의 핀 일치를 확인했다. M1 18단계 감사 루트 핀과 기존 시험 기대값의 변경은 없다.
- `scripts/ci_gate.sh --only pytest`의 첫 실행은 종료 코드 143으로 중단됐다. 재실행은 177초에 PASS였으며 게이트 집계는 1,600개 통과, 실패 0개, 건너뜀 1개, 오류 0개였다. 변이 단계는 SKIP이었다.
- `git diff --check`를 통과했다.
