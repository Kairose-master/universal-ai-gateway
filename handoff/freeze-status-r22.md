# 12/9 동결 전 남은 일 현황

처음 작성 기준은 `872902b76148a7c1fc5350a2c659b76fc5389a0e`다. q903이 `665508b2d5e9bafeb0aeaa074afe49edab8ed025`에서 상태와 줄 인용을 다시 맞췄다. 이 커밋은 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09다.

매일 확인 절차는 `gateway/docs/freeze-checklist.md`다. `docs/freeze-checklist.md` 1행 `q531`은 2026-12-04에 실행한 12/9 동결 점검표다.

q511부터 q527, q529, q532, q533, q534, q536부터 q542 보고서가 이 트리에 있다. 보고서 파일이 없는 번호는 q528, q530, q531, q535다. q530 절차는 `docs/builder-endpoint-runbook.md`에 있다. q533 지시서는 `handoff/memory-split/rerecord-shotlist.md`이고 커밋 `11465b36629bb6fe8bda38f3ce480c0f60537098`과 같다. 그 커밋은 이 문서의 갱신 기준의 조상이다.

상태 값은 끝남, 진행 중, 남음 가운데 하나다. `파일 N행` 인용은 백틱 경로, 줄 번호, 그 줄에 있는 백틱 문자열 순이다. 건수는 분류표의 항목 수다.

## 현황

| 항목 | 상태 | 근거 파일 | 남은 구체 작업 | 담당 브리프 |
| --- | --- | --- | --- | --- |
| 기획서-실행 일치 | 진행 중 | `handoff/q529-report.md`, `handoff/q889-report.md`, `handoff/q897-report.md`, `handoff/q898-report.md`, `handoff/q900-report.md` | `README.md` 3행 `공모전`의 제출 문구. `proposal/00_toc.md` 근거 없음 83건. `proposal/01_problem.md` 근거 없음 63건. `proposal/02_impl_status.md` 271행 `키 분실 복구`의 제출 범위. `proposal/02_impl_status.md` 157행 `빌더 제공 모델`, `proposal/02_impl_status.md` 255행 `기존/개선`, `proposal/02_impl_status.md` 302행 `로그인 후 공지`, `proposal/02_impl_status.md` 308행 `승인 피로` | q511, q518, q529, q889, q897, q898, q900 |
| 녹화 순서 | 진행 중 | `handoff/memory-split/recording-order-r22-final.md`, `handoff/q888-report.md` | `handoff/memory-split/m9-plaza-scene.md` 1행 `주인 3명`, `web/mesh/fixtures/m9-state.json` 7행 `owner-C`, `scripts/scenario_roots.json` 53행 `private-C`를 2명 촬영본으로 쓸 때 순서표의 2명 값과 맞춘다 | q485, q522, q888 |
| 재녹화 목록 | 진행 중 | `handoff/q513-report.md`, `handoff/q523-report.md`, `handoff/memory-split/rerecord-shotlist.md` | 저장소 밖 `/workspace/kakao-gateway/media/explainer/gateway-explainer-v2.mp4`의 장면 09·10·11과 같은 디렉터리의 PNG 네 장. 저장소 지시서와 저장소 PNG는 현재 핀과 같다 | q513, q522, q523, q532, q533 |
| 빌더 엔드포인트 점검 | 진행 중 | `docs/builder-endpoint-runbook.md`, `gateway/docs/freeze-checklist.md`, `handoff/q534-report.md` | `gateway/docs/freeze-checklist.md` 10행 `<BUILDER_ENDPOINT_URL>`과 `gateway/docs/freeze-checklist.md` 27행 `<FREEZE_SHA>`를 채우고, 배포 주소의 점검 기록을 루프백 기록과 따로 남긴다 | q512, q521, q526, q530, q534 |

## 기획서-실행 일치

분류는 `docs/proposal-evidence-gaps.md` 5행 `근거 없음 380행`이다. 같은 줄의 부류는 과거 환경 80건, 외부 운영 57건, 서술만 242건, 구현 누락 후보 1건이다. 분류표는 proposal 파일을 고치지 않는다. 파일별 근거 없음 건수는 README 1건, mesh README 7건, `proposal/00_toc.md` 83건, `proposal/01_problem.md` 63건, `proposal/02_impl_status.md` 223건, `proposal/03_scenario_matrix.md` 3건이다.

끝남.

- `README.md` 7행 `DEMO_MODE=1`은 재현 스크립트가 `DEMO_MODE=1`일 때만 관문을 지나고, 그 밖 값과 빈 토큰, 없는 경로는 종료 코드 1이다. `{`로 시작하는 토큰 표는 그 관문을 지난다. 등록 `RULE_ID` 9개는 `mesh/README.md` 46행 `RULE_ID`와 같다. 시험은 LIVE-P735다. 기록은 `handoff/q889-report.md`다.
- `mesh/README.md` 4행 `cryptography`와 `mesh/README.md` 4행 `gateway.labels`는 노드 의존과 등급 계산 문장이다. `mesh/README.md` 16행 `PY=python`, `mesh/README.md` 19행 `-n 2 mesh/tests`는 실행 안내다. `mesh/README.md` 120행 `content_hash`는 개인 읽기 응답 칸이다. `mesh/README.md` 225행 `not_viewer`와 `mesh/README.md` 226행 `not_reader`는 조회 권한 표다. 시험은 LIVE-P743이다. 기록은 `handoff/q898-report.md`다.
- `proposal/03_scenario_matrix.md` 4행 `test_live_p13_official_v3_roots_pinned`는 공식 핀 시험이다. `proposal/03_scenario_matrix.md` 73행 `test_demo_isolation.py`는 같은 시드 S3 격리 비교다. `proposal/03_scenario_matrix.md` 76행 `test_live_p30_propose_installs_no_machine`는 로컬 범용 흐름이고, `proposal/03_scenario_matrix.md` 76행 `제출 범위 밖`은 외부 제출 클라이언트다. 시험은 LIVE-P742다. 기록은 `handoff/q897-report.md`다.
- `proposal/02_impl_status.md` 147행 `브라우저 경로 — Chromium`에 기동 근거가 있다. `proposal/02_impl_status.md` 147행 `handoff/q900-report.md`가 확인 기록이다. 시험은 LIVE-P745다.
- `proposal/01_problem.md` 45행 `transition_not_in_plan`은 공식 S2 거부 사유다.

남음.

- `README.md` 3행 `공모전`은 출품 서술이다. 분류는 `docs/proposal-evidence-gaps.md` 13행 `README.md:3`이다. 제출 문구에 넣을 양식·일정·배점을 공모전 공고에서 확인해 이 줄에 반영한다.
- `proposal/00_toc.md`의 근거 없음 83건은 외부 운영 15건, 서술만 62건, 과거 환경 6건이다. 외부 운영은 빌더 가이드의 모델·클라이언트·엔드포인트·DB·컨테이너 조건을 확인한다. 서술만은 제출 문장에 로컬 근거를 넣는다. 과거 환경은 당시 기록으로 둔다.
- `proposal/01_problem.md`의 근거 없음 63건은 외부 운영 6건, 서술만 56건, 과거 환경 1건이다. 처리 방식은 목차와 같다.
- `proposal/02_impl_status.md` 271행 `키 분실 복구`는 구현 누락 후보 1건이다. 분류표 위치는 `docs/proposal-evidence-gaps.md` 356행 `키 분실 복구`이고 원점검표 번호는 1018이다. 동결 전에 제출 범위에 넣을지 정한다.
- `proposal/02_impl_status.md` 157행 `빌더 제공 모델`은 빌더 가이드 확인이 남아 있다. `proposal/02_impl_status.md` 302행 `로그인 후 공지`는 공식 양식 확인이 남아 있다. `proposal/02_impl_status.md` 308행 `승인 피로`는 국내 비서 동시 이용, 도구 오남용·유출, 승인 피로 자료가 남아 있다. `proposal/02_impl_status.md` 255행 `기존/개선`은 이식 범위가 확정된 뒤 제출 구분 문장이 남아 있다.
- `docs/proposal-evidence-gaps.md` 398행 `README.md:7`은 분류 652번이다. 그 README 줄은 q889에서 실행과 맞춰 두었다. 분류표의 불일치 칸은 당시 기록이다.

## 녹화 순서

`handoff/memory-split/recording-order-r22-final.md` 126행 `본편 초의 합은` 300초다. 부록으로 옮기는 숫자 초의 합은 55초다. 3명 기준의 촬영 순서·명령·판정은 그 문서의 앞부분에 있다.

끝남.

- `handoff/memory-split/recording-order-r22-final.md` 130행 `주인 2명 축소`가 절 제목이다. `handoff/memory-split/recording-order-r22-final.md` 132행 `교차 연결 12건`은 시드 42 두 실행이 같다는 문장이다. `handoff/memory-split/recording-order-r22-final.md` 141행 `9112`는 주인 B 포트다. `handoff/memory-split/recording-order-r22-final.md` 145행 `signed_by`는 주인 A·B 서명이다. `handoff/memory-split/recording-order-r22-final.md` 153행 `98a38bf42da5409c`는 private-A 감사 루트다. 게이트웨이 포트는 9100, 공용은 9101, 주인 A는 9111이다. 시험은 LIVE-P734다. 기록은 `handoff/q888-report.md`다.

남음.

- `handoff/memory-split/m9-plaza-scene.md` 1행 `주인 3명`이고 `handoff/memory-split/m9-plaza-scene.md` 3행 `9113`이다. `handoff/memory-split/m9-plaza-scene.md` 18행 `주인 B와 C`는 장면 2다. 2명 축소 촬영본으로 이 대본을 쓰면 장면 2의 C, 장면 4의 owner-C, 장면 5의 누락 주인을 순서표의 2명 축소 절과 맞춘다.
- `web/mesh/fixtures/m9-state.json` 7행 `owner-C`는 주인 3명 픽스처다. 2명 축소가 이 파일의 루트와 건수를 다시 만들면 순서표 M9-7이 그 값을 따른다.
- `scripts/scenario_roots.json` 53행 `private-C`는 주인 3명 M9 핀이다. 2명 축소가 핀을 바꾸면 순서표 M9-8의 대조 대상이 그 핀이 된다. 현재 2명 핀은 같은 파일의 `M9-2owner`다.

## 재녹화 목록

q513의 재녹화 대상은 장면 09(02:15.18–02:49.67), 장면 10(02:49.67–03:06.58), 장면 11(03:06.58–03:24.79)과 `mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`, `mesh-compare.png`다. 옛 화면 접두는 gateway `91cb169e`, shared `8ac8b937`, private-B `0c749ace`다. 현재 M1 접두는 gateway `38b467e1`, shared `b9f0cec9`, private-A `084e23a8`, private-B `2e6bdeba`이고 레코드는 30, 7, 9, 7이다.

끝남.

- `handoff/memory-split/rerecord-shotlist.md` 13행 `084e23a8e2c7`에 장면 09·10·11과 PNG 네 장의 시작 파일, 명령, 화면 접두, 자막, 길이가 있다. 지도 카드 12자는 `084e23a8e2c7`, `38b467e19b1d`, `b9f0cec95a7c`, `2e6bdebad953`이다.

남음.

- 저장소 밖 `/workspace/kakao-gateway/media/explainer/gateway-explainer-v2.mp4`의 장면 09·10·11을 현재 `mesh-run.json`과 현재 HTML·대본·자막으로 다시 찍는다.
- 저장소 밖 `scenes-v2/mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`, `mesh-compare.png`는 옛 화면이다. 제출 정지 화면은 저장소 PNG와 맞춘다. 저장소 `mesh-term-2.png`는 `mesh-term-1.png`와 바이트가 같다. 저장소 `mesh-term-3.png`에는 두 번째 실행과 `same`이 있다. 저장소 `mesh-compare.png`는 private-A만 같음이고 gateway·shared·private-B는 다름이다.

## 빌더 엔드포인트 점검

`deploy/endpoint_check.py`는 표면별 11건을 검사한다. 기본 주소는 `http://127.0.0.1:8765`, 기본 표면은 mcp다. 점검기는 연결 토큰과 비밀 파일을 읽지 않는다.

로컬 기록은 세 곳이다. `docs/builder-endpoint-runbook.md` 79행 `127.0.0.1:34233`은 mcp 11/11, 종료 코드 0이다. 같은 표의 demo는 `127.0.0.1:48697`이다. `handoff/memory-split/rehearsal-builder-endpoints.md` 12행 `127.0.0.1:8771`은 mcp 11건, 종료 코드 0이고, 프로세스를 종료한 뒤 같은 명령은 종료 코드 1이다. 잘못된 Host의 `GET /healthz`는 400과 `{"error":"invalid_host"}`다.

`gateway/docs/freeze-checklist.md` 44행 `12/11`부터 12/21까지가 매일 확인이다. 동결 태그는 12/10 `contest-freeze`다.

남음.

- `gateway/docs/freeze-checklist.md` 10행 `<BUILDER_ENDPOINT_URL>`, `gateway/docs/freeze-checklist.md` 27행 `<FREEZE_SHA>`와 같은 문서의 `<WATCH_TOKEN_ENV>`, `<OFFICE_CONTACT>`, `<WATCH_OWNER>`를 채운다. 배포 주소는 빌더 가이드에서 가져온다. 토큰 값은 문서와 로그에 적지 않는다.
- `docs/builder-endpoint-runbook.md`의 배포 주소로 해당 표면 명령을 한 번 실행하고, 표준 출력 JSON과 종료 코드를 루프백 11/11과 따로 남긴다.
- `handoff/memory-split/rehearsal-builder-endpoints.md`에 배포 주소의 mcp 또는 demo 결과를 8771 루프백 리허설과 따로 남긴다.
- `gateway/docs/evidence/endpoint-watch-rehearsal.md` 3행 `2026-12-01`은 로컬 컨테이너 리허설이다. 배포 주소가 정해진 뒤 `scripts/endpoint_watch.py`의 PASS 한 줄을 동결 체크리스트 양식으로 남긴다.

줄 인용 시험은 LIVE-P748이다.
