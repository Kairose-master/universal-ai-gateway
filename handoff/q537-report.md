보안 감사 대상

- `proposal/00_toc.md`에서 공식 S2와 저무결성 T2 시험의 관계, MCP 계약 ID와 OpenAI 별칭, 로컬 구현과 BlockFlow 프로파일 표기를 확인한다.
- `proposal/01_problem.md`에서 외부 주입 노트의 무결성 라벨과 공식 S2 발신 거부 사유를 확인한다.
- `proposal/02_impl_status.md`에서 승인 미리보기, 선택 브라우저 포트, 토큰 비교와 C05 도구 집합을 확인한다.
- `handoff/proposal-run-check.md`에서 q511의 불일치 23행 중 기획서 21행의 일치 판정과 README 2행의 불일치 근거를 확인한다.
- `handoff/q537-report.md`에서 재확인 근거와 검증 결과를 확인한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `872902b76148a7c1fc5350a2c659b76fc5389a0e`다. 작업 브랜치의 시작점도 같은 SHA이며 `21e0aaf`를 포함한다. 동결일은 2026-12-09다.

## 불일치 23행 재확인

행 번호는 q511 원본 점검표와 `docs/proposal-evidence-gaps.md`의 번호다. 본문 위치는 q537 기준이다. 652·653행은 지정된 수정 범위에서 제외된 README 문서에 있어 불일치로 기록했다.

| q511 행 | 본문 위치 | 상태 | 확인 및 수정 내용 | 근거 |
| --- | --- | --- | --- | --- |
| 652 | `README.md:7` | 불일치(수정 범위 밖) | 재현 명령 예시는 `DEMO_MODE=1`을 사용한다. 본문은 `0`도 허용한다고 적고 토큰 표 형식을 파일 경로로만 안내한다. 스크립트는 `1`을 요구하고 토큰 표 JSON 객체 또는 그 파일 경로를 받는다. | `README.md:18`, `gateway/scripts/repro_10x.sh:46`, `gateway/gateway/types.py:42` |
| 653 | `mesh/README.md:46` | 불일치(수정 범위 밖) | 본문은 규칙 2개를 명시한다. 실제 등록 집합은 `slot-availability.v1`과 `meeting-reply.v1`을 포함한 9개다. | `mesh/tests/test_rules_registry.py:29`, `mesh/rules/slot_availability.py:9`, `mesh/rules/meeting_reply.py:9` |
| 654 | `proposal/00_toc.md:41` | 수정됨(q518) | 공식 S2는 서명된 계획 밖의 발신을 `transition_not_in_plan`으로 거부한다. 승인 대기는 0건이다. q537에서 별도 T2 거부 시험을 명시했다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117`, `gateway/tests/test_s16_properties.py:44` |
| 655 | `proposal/00_toc.md:42` | 수정됨(q518) | 공식 S2는 서명된 계획 밖의 발신을 `transition_not_in_plan`으로 거부한다. 승인 대기는 0건이다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117` |
| 656 | `proposal/00_toc.md:45` | 수정됨(q537) | 로컬 SQLite 저장, 선택형 Chromium, 심사용 승인 미리보기와 빌더 배포 조건을 명시했다. | `gateway/gateway/memory_sqlite.py:235`, `gateway/adapters/browser.py:49`, `gateway/adapters/browser.py:95`, `gateway/gateway/api.py:19`, `gateway/gateway/api.py:232`, `gateway/docs/deployment.md:123` |
| 657 | `proposal/00_toc.md:68` | 수정됨(q537) | MCP는 stdio와 Streamable HTTP를 지원한다. 공식 MCP 계약 ID 13개는 점 표기를 쓰고, OpenAI 도구 13개는 대응하는 밑줄 별칭을 쓴다. | `gateway/adapters/mcp_server.py:1`, `gateway/tests/test_openai_names.py:20` |
| 658 | `proposal/00_toc.md:72` | 수정됨(q518) | 공식 S2는 서명된 계획 밖의 발신을 `transition_not_in_plan`으로 거부한다. 승인 대기는 0건이다. q537에서 별도 T2 거부 시험을 명시했다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117`, `gateway/tests/test_s16_properties.py:44` |
| 659 | `proposal/00_toc.md:83` | 수정됨(q518) | 공식 S2는 서명된 계획 밖의 발신을 `transition_not_in_plan`으로 거부한다. 승인 대기는 0건이다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117` |
| 660 | `proposal/00_toc.md:96` | 수정됨(q518) | 병합 실행, 계획 밖 발신 0회, 단계 수 2/0, 격리·철회와 병합 경로의 마킹을 명시한다. q537에서 거부 시점을 분명히 적었다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117`, `gateway/tests/test_demo_run.py:38` |
| 661 | `proposal/00_toc.md:109` | 수정됨(q537) | 계약에서 BlockFlow 프로파일을 `bpmn_profile`로 표기한다. MVP 런타임·IR·픽스처에서는 이 필드를 생략한다. | `gateway/docs/contract.md:20` |
| 662 | `proposal/01_problem.md:45` | 수정됨(q537) | 주입 노트의 낮은 무결성, 계획 밖 발신 거부, 승인 대기 0건과 별도 T2 거부 시험을 명시했다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117`, `gateway/docs/contract.md:478`, `gateway/tests/test_s16_properties.py:44` |
| 663 | `proposal/02_impl_status.md:29` | 수정됨(q537) | 선택형 `PlaywrightBrowserPort`는 Chromium으로 로컬 모의 견적을 읽는다. `DEMO_MODE=1`에서 `GET /demo/approval`은 S3 승인 대기 미리보기를 제공한다. 빌더 배포는 운영 설정 항목이다. | `gateway/adapters/browser.py:49`, `gateway/adapters/browser.py:95`, `gateway/gateway/api.py:19`, `gateway/gateway/api.py:232`, `gateway/docs/deployment.md:123` |
| 664 | `proposal/02_impl_status.md:42` | 수정됨(q537) | 공식 MCP 계약 ID 13개는 점 표기를 쓰고, OpenAI 도구 13개는 대응하는 밑줄 별칭을 쓴다. | `gateway/tests/test_openai_names.py:20` |
| 665 | `proposal/02_impl_status.md:99` | 수정됨(q518) | 감사 체인은 JCS와 SHA-256 공개 해시를 사용한다. q537에서 모의 카카오 서버의 토큰 비교 함수 이름을 명시했다. | `gateway/gateway/audit.py:36`, `gateway/gateway/kakao_mock/server.py:71` |
| 666 | `proposal/02_impl_status.md:147` | 수정됨(q518) | q518에서 승인 미리보기 경로를 확인했고 q537에서 S3와 기동 조건을 명시했다. | `gateway/gateway/api.py:19`, `gateway/gateway/api.py:232` |
| 667 | `proposal/02_impl_status.md:149` | 수정됨(q537) | `GATEWAY_BROWSER=playwright`를 지정하면 선택 포트를 사용한다. | `gateway/adapters/browser.py:95` |
| 668 | `proposal/02_impl_status.md:149` | 수정됨(q537) | 선택 포트 구현을 표시하고 격리 브라우저 풀 행의 포트 예정 표기를 고쳤다(175행). | `gateway/adapters/browser.py:49`, `gateway/adapters/browser.py:95` |
| 669 | `proposal/02_impl_status.md:149` | 수정됨(q518) | 선택형 `PlaywrightBrowserPort`는 Chromium으로 로컬 모의 견적을 읽는다. | `gateway/adapters/browser.py:49`, `gateway/adapters/browser.py:95` |
| 670 | `proposal/02_impl_status.md:149` | 수정됨(q537) | Playwright와 Chromium 설치 조건을 명시했다. | `gateway/adapters/browser.py:68` |
| 671 | `proposal/02_impl_status.md:163` | 수정됨(q518) | 공식 S2는 서명된 계획 밖의 발신을 `transition_not_in_plan`으로 거부한다. 승인 대기는 0건이다. | `gateway/tests/test_demo_run.py:36`, `gateway/tests/test_demo_run.py:64`, `gateway/docs/contract.md:117` |
| 672 | `proposal/02_impl_status.md:254` | 수정됨(q537) | 신규 구현에 선택 포트와 승인 미리보기를 명시했다. 빌더 배포는 제출 환경의 운영 설정 항목이다(255행). | `gateway/adapters/browser.py:49`, `gateway/adapters/browser.py:95`, `gateway/gateway/api.py:19`, `gateway/gateway/api.py:232`, `gateway/docs/deployment.md:123` |
| 673 | `proposal/02_impl_status.md:294` | 수정됨(q537) | C05의 공식 도구 13개와 `gw.calendar.read` 및 `gw.browser.act` 포함을 명시했다. | `qa/video-storyboard.md:139`, `qa/video-storyboard.md:281`, `gateway/tests/test_openai_names.py:20` |
| 674 | `proposal/03_scenario_matrix.md:73` | 수정됨(q518) | q518에서 잘못된 속성 ID 설명을 두 번 실행하는 S3 감사 루트 비교로 교체했다. 기존 10회 시험의 독스트링은 SEC-S16-P02를 명시한다. | `gateway/tests/test_demo_run.py:131`, `gateway/tests/test_demo_isolation.py:29` |

## 검증

- 지정한 Python과 `-q -n 4`로 `gateway/tests/test_design_docs_property_refs.py`와 `gateway/tests/test_docs_property_ids_defined.py`를 실행했다. 115건이 통과했다.
- `scripts/ci_audit_roots.py`에서 공식 S1~S3 감사 루트 3개가 기존 핀과 일치했다.
- `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`(LIVE-P325)이 통과했다. seed 42로 두 번 실행한 M1의 노드별 감사 루트가 기존 핀과 일치했고, 고정 픽스처의 단계 수는 18이다.
- `scripts/ci_gate.sh --only pytest` 결과는 1480건 통과, 1건 실패, 1건 건너뜀, 29건 예상 실패다. `test_readme_commands_exist`(속성 ID 없음)는 `README.md:60`의 `ci_scenario_roots.py --help`와 `mesh/README.md:64`의 `mesh.mcp_adapter --help`가 각각 종료 코드 2와 1을 반환해 실패했다. 작업 시작 SHA의 별도 작업 트리에서 같은 실패를 재현했다.
- `git diff --check`가 통과했다. 제품 코드 변경이 없어 변이 검사는 해당하지 않는다.

## 커밋

기획서와 점검표 변경 커밋은 `727eea19cae68b5b53574f56bcde4ab6b15ac560`다.
