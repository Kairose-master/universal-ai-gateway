보안 감사 대상

- `web/mesh/static/memory_map.js`, `web/mesh/static/memory_map.css`에서 주인 카드, 상세 패널, 요약 집계, 이벤트 표시를 점검한다.
- `web/mesh/tests/test_owner_panels.py`, `security/properties.md`에서 LIVE-P549의 시험과 속성 연결을 점검한다.
- `web/mesh/README.md`에서 시연 화면과 상태 필드 설명을 확인한다.
- `handoff/q708-report.md`에 기준 화면과 검증 결과를 기록한다.

작업 사본을 만든 시점의 `integration/r21`은 `ab565680f127416c1dbcc07b801f3e6a6fe566ae`이며 `f10a873`을 포함한다. 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `f8d3655af5049aeb4bc006093928a3eabe45816e`다.

## 기준 화면

Chrome 다크 모드에서 M9 상태에 개인 B의 연속 실패 2회를 추가한 JSON을 실시간 응답으로 제공하고 3단계를 렌더했다. 왼쪽 주인 A, 오른쪽 위 주인 B, 오른쪽 아래 주인 C 카드에 각각 개인 노드 이름, 등급과 오염도, 감사 건수와 루트 앞 12자가 보였다. 세 카드의 타임라인은 단계와 판정을 담은 스크롤 목록이었다. 선택 단계의 개인 A 카드와 이벤트 행은 파란 테두리로 강조되었다. 개인 B의 노드 정보는 흐리고 아래의 ‘응답 실패 2회’는 본문 밝기로 표시되었다. 가운데 공유 지도에는 경로, 판정과 사유, 게이트웨이·공용 카드, 공용 항목 한 건이 보였다.

빈 JSON도 같은 경로에서 렌더했다. 제목은 ‘단계 0/0’이고 단계 버튼 두 개는 비활성 상태였다. 세 주인 카드에는 제목만 보였고 공용 영역에는 ‘저장된 항목이 없어요’가 표시되었다.

## 렌더 재현성

고정 JSON을 주입한 루프백 서버에서 실제 HTML·JS·CSS를 제공했다. 각 입력을 독립 Chrome 프로필 두 개에서 다크 모드로 열고 주인 A 패널을 펼쳤다. 직렬화한 DOM과 캡처 PNG를 각각 `cmp`로 비교했다. 노드 수는 게이트웨이·공용을 포함한 지도 전체 기준이다.

| 입력 | 응답 중 | 오래됨 | 이벤트 전체 | 주인 A 표시 | DOM 바이트 | PNG 바이트 | 비교 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 빈 상태 | 0 | 0 | 0 | 0 | 3,085 | 48,232 | 둘 다 일치 |
| 노드 1개 | 1 | 0 | 1 | 1 | 3,695 | 68,534 | 둘 다 일치 |
| 주인 3명 모두 활성 | 5 | 0 | 18 | 9 | 8,588 | 89,194 | 둘 다 일치 |
| 이벤트 225건, 개인 B 오래됨 | 4 | 1 | 225 | 20 | 19,118 | 92,251 | 둘 다 일치 |

Chrome에서 Enter와 Space로 카드를 열고 다른 카드가 닫히는 것을 확인했다. Escape로 닫은 뒤 카드 제목으로 초점이 돌아왔다. 마우스로 열고 닫았으며 실시간 응답이 갱신된 뒤에도 열린 카드와 초점이 유지되었다. 이벤트 종류의 텍스트는 다크 모드의 기본·강조 행 배경에서 최소 6.56:1 대비를 보였다.

이벤트는 상태의 시간 순번인 `step`으로 정렬해 주인별 마지막 20건을 오름차순으로 그린다. 요약의 응답 중 노드는 `stale_nodes`에 없는 노드로 집계한다. 마지막 응답 시각은 각 주인 노드의 선택 필드 `last_response_at` 중 최신 UTC 값이다. 기존 시연·실시간 입력에는 이 시각이 없으므로 ‘시각 미기록’을 표시한다. 시각 없이 개인 B가 오래된 입력에서는 ‘마지막 성공 단계 2’가 함께 표시되었다.

## 시험 결과

| 확인 | 결과 |
| --- | --- |
| `python -m pytest web -q -n 4` | 150건 통과, 기존 Host 계약 시험 1건 실패 |
| `python -m pytest web -q -n 4 --deselect web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract` | 150건 통과, 1건 제외 |
| `web/mesh/tests/test_owner_panels.py` | LIVE-P549의 네 입력 모두 통과 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py` | 117건 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 1,610건 통과, 1건 건너뜀, 29건 예상 실패 |
| `mesh/tests/test_m9_owner_c.py -k m1` | 9건 통과. 시드 42의 M1 실행 두 건이 기존 감사 루트 핀과 일치 |
| `gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16`, `gateway/tests/test_report_headers.py` | 3건 통과. 공식 감사 루트가 q94 핀과 일치 |
| 지도 서버 루프백 HTTP | 기본 허용 Host `localhost`, `127.0.0.1`은 200, 미등록 Host는 400, 없는 경로와 묶음 없는 실시간 경로는 404, POST는 501 |
| `git diff --check ab565680` | 통과 |

웹 전체 시험의 차단점은 기준 브랜치의 `web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract`다. 시험은 `uvicorn.run`을 대체하지만, 기준에 포함된 `4c8d071`부터 빌더가 `uvicorn.Server.run()`을 직접 호출한다. 실제 8765 리스너가 떠서 실행이 대기했고, 이 시험이 띄운 워커에 SIGINT를 보낸 뒤 응답 목록이 비어 실패했다. 병행 진단 실행에서는 같은 시험이 점유된 8765 포트에 바인딩하지 못해 실패했다. 빌더와 시험은 기준과 같은 내용이며 전체 웹 통과 조건은 미충족이다.

첫 게이트웨이 pytest는 보고서 초안이 LIVE-P549를 참조하고 속성 정의가 아직 커밋되기 전에 시작해 보고서 속성 검사 한 건이 실패했다. 속성 등록 후 재실행에서 통과했다.

`server.py`, 실시간 상태 생산 코드, 기존 시험, M1 상태와 감사 루트 핀 파일은 기준 커밋과 동일하다. 변경 범위에 `gateway/gateway` 제품 코드가 없어 변이 검사는 필요 없으며 실행하지 않았다.

## 단계별 커밋

| 단계 | SHA |
| --- | --- |
| 기준 화면 보고서 | `6c644cd3ac90d5eb07725feea0620b8adc16bde5` |
| 상세 패널 | `1afd53a9731e08c0520cf4004dfb251b1ed0047e` |
| 요약 띠 | `c5d01bb21f682399e4c5e0737f87480940fee702` |
| 이벤트 표시 | `af002c4ffaec31a65badc03a3c12857b9798b01d` |
| 렌더 비교 기록 | `402b9556d6433d1d8a2934b58fa85da956308ef8` |
| 시험과 LIVE-P549 등록 | `8b970e925eab367eb8c0adf818f381f435aed4af` |
| README | `bb7b37a90f07e91972f70969dedeed0e759a2e07` |
| 활성 입력 검증 | `f5e40e0e8bed9f39d5db42dc2f61c6264fe97b1e` |
