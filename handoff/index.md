# 인수인계 문서 색인

<!-- scripts/handoff_index.py에서 생성 -->

## 먼저 읽을 5개

1. [하네스+광장 통합 시연 설계 메모 (r22, 2026-12-04 12&#58;40 KST) · harness-plaza-plan.md](harness-plaza-plan.md)
2. [하네스+광장 시연 운영자 안내서 · harness-plaza-operator-guide.md](harness-plaza-operator-guide.md)
3. [2026-12-09 동결 점검표 · freeze-checklist-1209.md](freeze-checklist-1209.md)
4. [UI 전면 개편 공통 규격 (KAK-42, 2026-12-04 15&#58;55 KST) · ui-overhaul-spec.md](ui-overhaul-spec.md)
5. [빌더 외부 MCP 공인 HTTPS 호스팅 런북 초안 · builder-hosting-runbook.md](builder-hosting-runbook.md)

## UI

| 문서 | 한 줄 요약 |
| --- | --- |
| [q686 시연 화면 응답 전수 확인 · demo-ui-review-run.md](demo-ui-review-run.md) | 기준 커밋은 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 &#96;87865ee453875c… |
| [UI 개편·아바타 광장·실제 AI 심사 질의응답 · judge-qa-ui-additions.md](judge-qa-ui-additions.md) | 측정 위치는 &#96;/workspace/kakao-gateway/wt-q827&#96;이고 브랜치 시작점은 &#96;c9193776cdd54fa5c064ff20e… |
| [Q121 채팅 UI용 게이트웨이 읽기 API · q121-report.md](q121-report.md) | &#96;trace.records&#96;에 &#96;actor&#95;id&#96;, &#96;risk&#95;tier&#96;, &#96;labels&#96;, &#96;session&#95;taint&#96;를 추가했다. 채팅 U… |
| [q463 대화 UI '새 대화' 항목 중복 정리 · q463-report.md](q463-report.md) | &#96;index.html&#96;에서 '새 대화' 버튼(&#96;#new-chat&#96;)은 한 번만 렌더된다. JS가 이를 복제하지도 않는다. 사본은 반응형 서랍에… |
| [q635 웹 화면 세 곳의 루프백 실제 점검 보고서 · q635-report.md](q635-report.md) | 서버 코드, 시험, &#96;security/properties.md&#96;는 바꾸지 않았다. |
| [화면 배치와 감사 지점 · q669-report.md](q669-report.md) | 작업 시작 시 integration/r21은 &#96;716fe5086901c61e695a9e92286536cc2083f235&#96;다. &#96;git -C /… |
| [M1 화면 실행 · q673-report.md](q673-report.md) | 작업 시작 시 integration/r21과 wt-r21 HEAD는 &#96;5b03e78718635c438800cd586cceb6ba482e3154… |
| [HTTP와 화면 실측 · q682-report.md](q682-report.md) | 작업 시작 시점의 &#96;integration/r21&#96; 및 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse… |
| [기준 화면 · q708-report.md](q708-report.md) | 작업 사본을 만든 시점의 &#96;integration/r21&#96;은 &#96;ab565680f127416c1dbcc07b801f3e6a6fe566ae&#96;이며 &#96;… |
| [변경 전 화면 · q712-report.md](q712-report.md) | &#96;web/chat/server.py&#96;와 &#96;web/chat/README.md&#96;는 다른 브리프의 범위다. 단계 막대 LIVE-P524, 중계 배너… |
| [기존 화면 반영 경로 · q719-report.md](q719-report.md) | 작업 시작 시 &#96;integration/r21&#96; 및 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse H… |
| [재사용한 화면 규칙 · q735-report.md](q735-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;c9b104425… |
| [기존 화면 · q736-report.md](q736-report.md) | 기준 &#96;wt-int21 HEAD&#96;와 &#96;integration/r21&#96;은 모두 &#96;c9b104425034feba49280dba40ca22e45971… |
| [브라우저 실행 · q747-report.md](q747-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;wt-r21&#96;의 HEAD는 모두 &#96;ff2b3fafebaa36f69dcce364a0bf34dc… |
| [화면 현황 초안 · q797-report.md](q797-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;0f62ad153d306029c4f8a5cb92949ba8cf0677ca&#96;였다. &#96;git -… |
| [화면 · q815-report.md](q815-report.md) | 작업 시작 시점의 &#96;integration/r21&#96;은 &#96;dba74ed9d3d694996c343c6ce6055492e0eeba97&#96;이며 &#96;f10a… |
| [q825 동결 점검표 UI·재녹화 도구 절 보고서 · q825-report.md](q825-report.md) | &#96;gateway/gateway&#96; 변경은 0줄이다. 변이 검사는 필요하지 않다. 통합 담당의 &#96;handoff/hr/mutlock2.sh --sh… |
| [세 화면 접근성·반응형 점검 · ui-a11y-report.md](ui-a11y-report.md) | 기준은 작업 시작 당시 integration/r21 &#96;711246797726f0bf910ad8354354ee2b4148900d&#96;이다. Chro… |
| [UI 전면 개편 공통 규격 (KAK-42, 2026-12-04 15&#58;55 KST) · ui-overhaul-spec.md](ui-overhaul-spec.md) | 대상&#58; web/chat(대화), web/harness(하네스 광장), web/mesh(광장 메모리 지도). 구현은 화면별 브리프가 나눠 맡고,… |
| [UI 개편과 아바타 광장 심사 안내 · ui-overhaul-summary.md](ui-overhaul-summary.md) | 동결일은 2026-12-09이다. 시드 42 재현 모드에서 주인 A·B·C의 비서 연결, 프로필 게시, 모임 제안, 주인 확인, 거부, 감사… |
| [주요 화면 스냅샷 변화 감지 · ui-snapshot-guard.md](ui-snapshot-guard.md) | 저장소 루트에서 저장소 의존성과 Pillow가 설치된 파이썬을 사용한다. Chromium, Chrome 또는 Playwright의 Chromi… |
| [화면 규격 점검 기준 결과 · ui-spec-check-baseline.md](ui-spec-check-baseline.md) | 통합 기준은 &#96;344f705a07cebe9f242cffe7235921fc64ec7d4f&#96;다. 세 화면의 정적 소스를 &#96;python3 scrip… |
| [다크·라이트 화면 점검 · ui-theme-report.md](ui-theme-report.md) | 기준은 &#96;integration/r21&#96;의 &#96;dba74ed9d3d694996c343c6ce6055492e0eeba97&#96;이다. 정적 점검은 하드코… |
| [화면 XSS 정적 점검 기준 · ui-xss-lint-baseline.md](ui-xss-lint-baseline.md) | 기준은 &#96;integration/r21&#96; 작업 시작 커밋 &#96;0f62ad153d306029c4f8a5cb92949ba8cf0677ca&#96;다. 채팅·… |
| [채팅 시연 화면 · web-chat-polish.md](web-chat-polish.md) | 녹화 화면은 1920×1080, 라이트 테마를 기준으로 한다. 채팅 본문은 3열이다. 왼쪽은 대화와 연결된 AI 비서, 가운데는 스레드, 오른… |
| [채팅 대화 내보내기 · web-chat-transcript.md](web-chat-transcript.md) | 시연 화면의 스레드 막대에 &#96;내보내기&#96;가 있다. 이 링크는 &#96;GET /transcript.md&#96;를 연다. 응답 형식은 &#96;text/markdow… |
| [광장 이벤트 재생 · web-mesh-replay.md](web-mesh-replay.md) | 저장소 루트에서 다음 명령으로 녹화용 루프백 서버를 시작한다. 실행 중인 프로세스의 정적 허용 목록에 재생 파일 두 개를 등록한다. |
| [광장 상태 ETag와 증분 조회 · web-mesh-state-etag.md](web-mesh-state-etag.md) | 메모리 지도 서버의 &#96;GET /api/state&#96;와 &#96;HEAD /api/state&#96;는 상태 파일의 JSON 객체를 정렬한 바이트로 ETag를… |
| [웹 화면 세 곳의 루프백 점검 (q635) · web-surfaces-check.md](web-surfaces-check.md) | 기준 커밋&#58; &#96;6f5673869daf7a0b9786d98f471bdb377bcbace1&#96; (&#96;git -C /workspace/kakao-gat… |
| [x402 거래 필터·정렬·CSV 내보내기 · x402view-filter-export.md](x402view-filter-export.md) | 저장소 루트에서 B3 모의 결제 기록을 만들고 화면을 띄운다. |

## 광장

| 문서 | 한 줄 요약 |
| --- | --- |
| [12/6·12/7 결정 입력 출처&#58; &#96;handoff/x402-reduction-options-1206.md&#58;3&#96;, &#96;handoff/m9-two-owner-switch-plan.md&#58;3&#96;, &#96;handoff/security-audit-r22-request.md&#58;3&#96; · decision-packet-1206-1207.md](decision-packet-1206-1207.md) | 질문&#58; 12/6 저녁에 x402를 선택지 A(현재 유지. v2 mock, v1, Sepolia 설정 모두), 선택지 B(v1과 Sepolia… |
| [하네스+광장 시연 운영자 안내서 · harness-plaza-operator-guide.md](harness-plaza-operator-guide.md) | 기준은 integration/r21 &#96;7112467&#96;이다. 광장 시나리오는 19단계다. 이 안내서는 시드 42와 주인 세 명으로 재현 모드를… |
| [하네스+광장 통합 시연 설계 메모 (r22, 2026-12-04 12&#58;40 KST) · harness-plaza-plan.md](harness-plaza-plan.md) | 작성&#58; dev-lead 대행. 동결은 2026-12-09, 통합 확인 기한은 12/7 24&#58;00 KST다. 기한까지 통합이 안 되면 소유자에게… |
| [하네스 광장 녹화 순서표 초안 실측 (H-0&#126;H-8) · harness-plaza-recording-draft.md](harness-plaza-recording-draft.md) | 설계 메모 &#96;handoff/harness-plaza-plan.md&#96; §6의 초안을 데모 빌더 HTTP로 실행한 결과다. 빌더는 &#96;127.0.0… |
| [하네스 광장 리허설 · harness-plaza-rehearsal.md](harness-plaza-rehearsal.md) | 저장소 루트에서 빌더 의존성이 설치된 Python으로 실행한다. |
| [하네스 실행을 광장 지도에서 다시 보기 · harness-to-mesh-state.md](harness-to-mesh-state.md) | 하네스에서 실행을 마친 뒤 내보내기를 선택해 &#96;EXPORT.json&#96;으로 저장한다. 실행 중 내보낸 파일은 저장 시점까지 완료된 단계를 표시한… |
| [HT&#95;데모영상 하네스·광장 v2 재녹화 인계 · ht-demo-video-kit.md](ht-demo-video-kit.md) | 동결일은 2026-12-09다. 세 주인 재현의 시드는 42다. 대본 v4의 장면 01&#126;17과 광장 실행 단계 1&#126;19를 구분한다. |
| [광장 실제 AI 전송의 비정상 응답 결과 · live-transport-malformed.md](live-transport-malformed.md) | 실제 AI&#58; 재현 보장 없음 |
| [M9 축소 판단 시트 · m9-fallback-decision.md](m9-fallback-decision.md) | q580이 확인 명령을 실행한 커밋은 &#96;a4ff42c906a9e6bad19b13581df8ade57e5b05e3&#96;이다. 이 시트의 갱신 확인은… |
| [M9 로컬 리허설 구동기 · m9-rehearsal-driver.md](m9-rehearsal-driver.md) | 저장소 루트에서 의존성을 설치한 Python으로 실행한다. &#96;--dir&#96;에는 새 디렉터리나 빈 디렉터리를 지정한다. &#96;--out&#96;에는 부모 디… |
| [M9 반복 실행 · m9-repeat-runs.md](m9-repeat-runs.md) | 기준 커밋은 &#96;716fe5086901c61e695a9e92286536cc2083f235&#96;이다. 작업 사본은 &#96;/workspace/kakao-g… |
| [M9 광장 장면 실행 대조 · m9-scene-check.md](m9-scene-check.md) | 기준 커밋은 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;가 출력한 &#96;f1… |
| [M9 주인 2명 전환 절차서(q615) · m9-two-owner-switch-plan.md](m9-two-owner-switch-plan.md) | 기준 커밋은 integration/r21 &#96;6282a0362a9b2b23e5841b12387804359aed6a58&#96;이다. 동결일은 2026-… |
| [M9 리허설 보고서 · mesh-rehearsal-report.md](mesh-rehearsal-report.md) | 저장소 루트에서 리허설 결과 JSON을 한 개 이상 지정한다. 리허설 실행 방법은 M9 로컬 리허설 구동기에 있다. |
| [광장 API 응답 계약 · plaza-api-contract.md](plaza-api-contract.md) | LIVE-P657의 대상은 실제 &#96;RunStore&#96;를 쓰는 &#96;/plaza/api/&#42;&#96;다. 루프백 서버와 빌더의 데모 표면은 같은 &#96;handle… |
| [광장 실제 AI 예행 연습 · plaza-live-ai-runbook.md](plaza-live-ai-runbook.md) | 운영자는 &#96;omni-coder&#96; 래퍼가 환경 변수를 넣은 셸에서 저장소 루트로 이동한 뒤 실행한다. 키 값은 명령, 로그, 예외, 화면, 보고… |
| [광장 실제 AI 모드 스모크 결과 (2026-12-04 16&#58;49 KST) · plaza-live-ai-smoke-1204.md](plaza-live-ai-smoke-1204.md) | 실행 방법&#58; &#96;omni-coder&#96; 래퍼가 주입한 환경변수(&#96;OMNIROUTE&#95;API&#95;KEY&#96;)로 &#96;bash scripts/plaza&#95;live… |
| [광장 실제 AI 실행 · plaza-live-ai.md](plaza-live-ai.md) | 하네스 광장의 기본 실행은 &#96;replay&#96;다. 이 모드는 기존 FakeTransport와 시드 42의 감사 핀을 쓴다. &#96;GET /plaza/… |
| [광장 실제 AI 19단계 스모크 · plaza-live-full-smoke.md](plaza-live-full-smoke.md) | 실제 AI 실행은 응답과 소요 시간이 달라질 수 있다. 도구는 출력 첫 줄에 &#96;실제 AI&#58; 재현 보장 없음&#96;을 표시한다. 감사 핀은 별도 재현… |
| [q470 공용 메모리 항목의 저자·버전·덮어쓰기 규칙 · q470-report.md](q470-report.md) | 기준 커밋은 &#96;origin/integration/r21&#96;의 &#96;804fc8c&#96;다. 작업 브랜치는 &#96;q470-shared-write-rules&#96;이… |
| [q499 owner-C 개인 노드 &#58;9113 (M9 런 전용) · q499-report.md](q499-report.md) | 기준&#58; &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; = &#96;836d72a668ce35… |
| [q500 M9 광장 최소 시연(주인 3명) · q500-report.md](q500-report.md) | 기준&#58; 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; = &#96;9b32a4… |
| [q517 모임 키는 다중 서명 커밋만 허용하고 taint 표는 위상 주인을 따른다 · q517-report.md](q517-report.md) | 기준&#58; 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; = &#96;2b49f7… |
| [녹화 순서표 M9-0&#126;M9-8에 넣을 값 · q565-report.md](q565-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;969ac2fbe23db… |
| [q615 보고서&#58; M9 주인 2명 전환 절차서 · q615-report.md](q615-report.md) | 제품 코드, 핀(&#96;scripts/scenario&#95;roots.json&#96;), 픽스처, 시험, &#96;security/properties.md&#96;의 변경은… |
| [M9 실행 흐름 · q711-report.md](q711-report.md) | &#96;integration/r21&#96; 시작 기준과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD… |
| [q749 하네스 광장 심사위원 안내 모드 보고서 · q749-report.md](q749-report.md) | &#96;harness.js&#96;, &#96;harness.css&#96;, &#96;api.py&#96;, &#96;mesh/&#42;&#96;, &#96;gateway/gateway&#96;는 고치지 않았다. |
| [q758 하네스+광장 운영자 안내서 보고서 · q758-report.md](q758-report.md) | 제품 코드(&#96;gateway/gateway&#96;, &#96;mesh&#96;, &#96;web&#96;, &#96;deploy&#96;, &#96;sdk&#96;)와 기존 시험의 기대값은 바꾸지 않았다. |

## 빌더

| 문서 | 한 줄 요약 |
| --- | --- |
| [빌더 인수인계 · BUILDER&#95;HANDOFF.md](BUILDER_HANDOFF.md) | 처음 이 저장소를 이어받는 사람을 위한 인수인계다. 아키텍처와 요청 경로는 아키텍처 문서를 본다. |
| [빌더 Agent 플로우 구성 안내서(광장 주인 A·B·C 어시스턴트) · builder-agent-flow-guide.md](builder-agent-flow-guide.md) | 빌더 편집기에서 사용자가 손으로 만들 Agent 세 개의 구성 순서다. 근거는 공급자 가이드 원문 텍스트(&#96;handoff/builder-gui… |
| [빌더 컨테이너 구성 점검 · builder-container-review.md](builder-container-review.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;c81927ba7988d… |
| [빌더 배포 당일 점검 실행기 · builder-day-of-runner.md](builder-day-of-runner.md) | 동결일은 2026-12-09이다. 저장소 루트에서 실행한다. 속성 ID는 LIVE-P570이다. |
| [빌더 배포 체크리스트 실행 기록 · builder-deploy-checklist-run.md](builder-deploy-checklist-run.md) | 실행 시각은 &#96;2026-12-04T11&#58;05&#58;54+09&#58;00&#96;부터 &#96;2026-12-04T11&#58;06&#58;03+09&#58;00&#96;까지이다. 6.1의 재바인드… |
| [빌더 배포 체크리스트 · builder-deploy-checklist.md](builder-deploy-checklist.md) | 동결일은 2026-12-09이다. 배포 담당자는 아래 순서를 지킨다. 로컬 점검의 작업 디렉터리는 &#96;/tmp/q693-run&#96;이고 수신 주소는… |
| [빌더 배포 준비 계획 · builder-deploy-plan.md](builder-deploy-plan.md) | 작성&#58; 2026-12-04 15&#58;10 KST. 대상 트리&#58; &#96;/workspace/kakao-gateway/wt-int21&#96; (게이트웨이 코드는… |
| [빌더 배포 준비 · builder-deploy-prep.md](builder-deploy-prep.md) | 동결일은 2026-12-09다. 실행 기록은 q761 보고서에 있다. |
| [빌더 릴리즈 Endpoint 호출 · builder-endpoint-call.md](builder-endpoint-call.md) | Agent 빌더의 릴리즈 탭에서 운영 중인 릴리즈의 호출 주소 전체를 복사한다. 주소 끝에는 &#96;/agent/v1/run&#96;이 한 번 들어간다.… |
| [빌더 엔드포인트 최종 점검 기록 (q622) · builder-endpoint-final-0912.md](builder-endpoint-final-0912.md) | 동결(2026-12-09) 전 빌더 엔드포인트 점검의 마지막 로컬 기록이다. 파일 이름의 날짜는 동결 직전 기록이라는 뜻이다. (속성 ID 없… |
| [빌더 엔드포인트 실행 대조 (q650) · builder-endpoint-run-1204.md](builder-endpoint-run-1204.md) | 동결(2026-12-09) 전에 &#96;handoff/builder-endpoint-final-0912.md&#96;와 빌더 HTTP 문서의 엔드포인트를… |
| [빌더 환경 변수 템플릿 · builder-env-template.md](builder-env-template.md) | 저장소 루트에서 빈 템플릿을 만들고 설정 파일을 검사한다. |
| [Git 소스 빌드 준비 점검 · builder-git-build-check.md](builder-git-build-check.md) | &#96;scripts/builder&#95;git&#95;build&#95;check.py&#96;는 현재 Git 저장소의 추적 파일만 임시 트리에 복사하고 &#96;deploy/Do… |
| [빌더 공급자 가이드 요약과 Q1&#126;Q13 답 (12/4) · builder-guide-notes.md](builder-guide-notes.md) | 우리 현재 구성&#58; &#96;deploy/Dockerfile&#96;(루트에서 &#96;-f deploy/Dockerfile&#96;로 빌드), 포트 8765, 한 프로세스… |
| [빌더 컨테이너 헬스체크 · builder-healthcheck.md](builder-healthcheck.md) | Docker는 컨테이너 안에서 &#96;python -m deploy.healthcheck --default-url http&#58;//127.0.0.1&#58;8… |
| [빌더 외부 MCP 공인 HTTPS 호스팅 런북 초안 · builder-hosting-runbook.md](builder-hosting-runbook.md) | 2026-12-09에 코드를 동결한다. 제출 시점인 2026-12-11 15&#58;00부터 2026-12-21 14&#58;00 KST까지 같은 공개 주소… |
| [빌더 로컬 MCP 스모크와 릴리즈 호출 모사 · builder-mcp-smoke.md](builder-mcp-smoke.md) | 저장소 루트에서 게이트웨이 의존성이 설치된 Python으로 실행한다. 스모크는 루프백 빈 포트에 S1 빌더 MCP를 띄우고 임시 합성 토큰을… |
| [빌더 오픈 사용자 안내 · builder-open-guide.md](builder-open-guide.md) | 빌더 주소 &#96;&#60;빌더 주소&#62;&#96;의 하네스 광장에서는 주인 A·B·C가 각자 AI 비서를 꽂고, 비서들이 공용 광장에 관심사를 올린 뒤 토요일 오후… |
| [빌더 첫 24시간 운영 런북 실행 · builder-ops-runbook-run.md](builder-ops-runbook-run.md) | 작업 사본은 &#96;/workspace/kakao-gateway/wt-q695&#96;이고 실행 시작 시각은 2026-12-04T11&#58;03&#58;30+09&#58;00… |
| [빌더 첫 24시간 운영 런북 · builder-ops-runbook.md](builder-ops-runbook.md) | 저장소 루트에서 실행한다. 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음). 실측은 2026-12-04T11&#58;03&#58;30+09… |
| [12/7 첫 릴리스 전 빌더 점검 예행 연습 · builder-rehearsal-1207.md](builder-rehearsal-1207.md) | 기준 커밋은 &#96;feeb4d30993de9003de691f2b5d85c64c5fa78ba&#96;다. &#96;git -C /workspace/kakao-ga… |
| [빌더 도구 목록 스키마 점검 · builder-tool-lint.md](builder-tool-lint.md) | 기준 커밋은 &#96;8609b2a90ebee341b8877c6f78043b03daa6f761&#96;이다. 로컬 빌더의 &#96;mcp&#96;와 &#96;plaza&#96; 표면을… |
| [빌더 MCP 클라이언트 호환 점검 · mcp-conformance.md](mcp-conformance.md) | 저장소 루트에서 게이트웨이 의존성이 설치된 Python으로 실행한다. |
| [q601 보고서&#58; docs/builder-endpoint-runbook.md 어긋남 수정(후보 2) · q601-report.md](q601-report.md) | B3, 7행 |
| [q622 보고서&#58; 빌더 엔드포인트 최종 점검 기록 · q622-report.md](q622-report.md) | 제품 코드, 시험, 문서(&#96;docs/&#96;, &#96;deploy/&#96;), &#96;security/properties.md&#96;는 바꾸지 않았다. |
| [q650 보고서&#58; 빌더 엔드포인트 실행 점검 · q650-report.md](q650-report.md) | &#96;handoff/builder-endpoint-final-0912.md&#96;, &#96;docs/builder.md&#96;, &#96;docs/builder-endp… |
| [q763 빌더 오픈 사용자 안내문 보고서 · q763-report.md](q763-report.md) | 제품 코드(&#96;gateway/gateway&#96;)와 기존 시험, 핀, 감사 루트 기대값은 바꾸지 않았다. &#96;git diff 8dd0d33..HEAD… |
| [q768 빌더 Agent 플로우 구성 안내서 보고서 · q768-report.md](q768-report.md) | 제품 코드(&#96;gateway/gateway&#96;, &#96;mesh/&#96;, &#96;deploy/&#96;, &#96;web/&#96;)는 고치지 않았다. |
| [r23 빌더 배포 점검과 메시징 도구 · r23-builder-report.md](r23-builder-report.md) | 빌더 mcp 표면의 배포 점검 여섯 항목을 고치고, mesh 메시징 send·inbox·ack를 &#96;gw.mesh.message.&#42;&#96; 도구 3개… |
| [r23-w1 빌더 MCP 세션 격리 · r23-w1-session-report.md](r23-w1-session-report.md) | 워크트리 루트에서 지정된 가상환경 Python과 &#96;PYTHONPATH&#96;의 워크트리 &#96;gateway&#96; 및 루트 경로를 사용했다. |
| [r23-w2&#58; mesh 메시징을 빌더 gw.&#42; 도구로 노출 · r23-w2-mesh-report.md](r23-w2-mesh-report.md) | 작업 브랜치 &#96;r23-w2-mesh&#96;, 기준 &#96;c2876837&#96;. &#96;gateway/&#96; 아래 파일은 바꾸지 않았다(&#96;git diff --stat… |
| [r23-w3 빌더 이미지·기동 점검 · r23-w3-image-report.md](r23-w3-image-report.md) | 기준 커밋은 &#96;c2876837&#96;이고 게이트웨이 트리 핀은 &#96;2ede608b&#96;이다. |
| [r23-w4 인증된 빌더 도구 점검 · r23-w4-probe-report.md](r23-w4-probe-report.md) | 점검은 일정, 수신·확인, 발신에 세션을 하나씩 연다. 일정 읽기 뒤 같은 세션의 발신 거부를 확인한다. 새 세션의 수신 확인과 반복 호출,… |
| [r24 빌더 자동 검수 반려 대응 · r24-builder-review-report.md](r24-builder-review-report.md) | 빌더 MCP 서버 릴리즈 1.0.4가 자동 검수(AI Safe Evaluator)에서 반려됐다. 사유는 도구 결과에 역할 가장 표기나 지시 문… |
| [r24-c-check 빌더 자동 검수 재현 점검 · r24-c-check-worker.md](r24-c-check-worker.md) | 진행 상태&#58; 재현 완료. OVERALL FAIL. pytest 1 failed, 171 passed. |
| [r25 빌더 연결 실패(1.0.5 반려) 대응 · r25-builder-connect-report.md](r25-builder-connect-report.md) | 릴리즈 1.0.5(main 54a06373, 루트 Dockerfile, 포트 8765)가 "MCP Server에 연결하지 못해 도구를 호출할… |

## x402

| 문서 | 한 줄 요약 |
| --- | --- |
| [q602 보고서&#58; README x402 행 기대 문장(후보 4)과 deploy 문서 링크(후보 5) · q602-report.md](q602-report.md) | 명령은 README의 현재 명령을 그대로 썼고, &#96;PYTHONPATH=gateway&#58;.&#96;와 &#96;/home/box/gate-venv-t/bin/p… |
| [q616 보고서. x402 축소 선택지 비교표 · q616-report.md](q616-report.md) | 제품 코드(&#96;gateway/gateway&#96;), 핀, 시험, &#96;security/properties.md&#96;는 바꾸지 않았다. &#96;git diff -… |
| [x402 12/6 결정 입력 실행 대조 · x402-decision-inputs-check.md](x402-decision-inputs-check.md) | 측정 커밋은 &#96;integration/r21&#96; &#96;7a08aa94b8f88f976ec0d2ae660dfe798beabb82&#96;이다. 작업 시작 때… |
| [x402 12/6 결정 패킷 · x402-decision-packet-1206.md](x402-decision-packet-1206.md) | 12/6 저녁 축소 판단의 입력을 &#96;integration/r21&#96; &#96;a3620f2b4853bf1e0577512307dc5e5597335ebc&#96;… |
| [B3 x402 시연 대본 실행 대조 · x402-demo-script-check.md](x402-demo-script-check.md) | 기준 커밋은 &#96;6f5673869daf7a0b9786d98f471bdb377bcbace1&#96;이다. 작업 사본은 &#96;/workspace/kakao-g… |
| [x402 모의 거래 자료 생성 · x402-mock-feed.md](x402-mock-feed.md) | 저장소 루트에서 실행한다. &#96;--out&#96;에 지정한 파일을 UTF-8 JSON으로 쓴다. 같은 경로에 파일이 있으면 덮어쓴다. |
| [x402 축소 선택지 비교표 · x402-reduction-options-1206.md](x402-reduction-options-1206.md) | 12/6 저녁 판단의 입력이다. 결정은 적지 않는다. 구성요소 상태는 x402 진행 상태표(q597)에 있다. |
| [x402 진행 상태표 · x402-status-1206.md](x402-status-1206.md) | 12/6 저녁 판단의 입력이다. 최신화 기준은 &#96;integration/r21&#96; &#96;a3620f2b4853bf1e0577512307dc5e5597… |
| [x402 변형 실행 비교 · x402-variants-run.md](x402-variants-run.md) | 12/6 저녁 축소 판단의 실행 기록이다. 결정은 적지 않는다. 선택지 서술은 x402 축소 선택지 비교표에 있다. |

## 동결

| 문서 | 한 줄 요약 |
| --- | --- |
| [2026-12-09 동결 점검표 · freeze-checklist-1209.md](freeze-checklist-1209.md) | 동결일은 2026-12-09이다. 이 점검표를 만든 기준 커밋은 &#96;18bf70bc26e07624a5915b2942e4fc91f40e3593&#96;이… |
| [동결 점검표 대조 (q613) · freeze-checklist-diff.md](freeze-checklist-diff.md) | 대조 대상은 &#96;handoff/freeze-checklist-1209.md&#96;(q605, 이하 1209)와 &#96;docs/freeze-checklis… |
| [2026-12-04 동결 점검 전체 모의 실행 · freeze-dryrun-full-1204.md](freeze-dryrun-full-1204.md) | 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 작업 시작 때 &#96;git -C /workspace/kakao-gatewa… |
| [동결 뒤 수정 절차 · freeze-hotfix-procedure.md](freeze-hotfix-procedure.md) | 동결일은 2026-12-09이다. 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [12/9 동결 전 남은 일 현황 · freeze-status-r22.md](freeze-status-r22.md) | 처음 작성 기준은 &#96;872902b76148a7c1fc5350a2c659b76fc5389a0e&#96;다. q903이 &#96;665508b2d5e9bafeb… |
| [2026-12-04&#126;2026-12-09 동결 일정표 출처&#58; &#96;plan.md&#58;39&#96;, &#96;handoff/freeze-checklist-1209.md&#58;1&#96; · freeze-timeline-1204-1209.md](freeze-timeline-1204-1209.md) | 동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 날짜가 적힌 줄은 &#96;rg -n '12/&#91;4-9&#93;&#124;2026-12-0&#91;4-… |
| [q485 12월 10일 녹화 순서표 작업 보고서 · q485-report.md](q485-report.md) | 기준은 &#96;integration/r21&#96;의 &#96;836d72a668ce359df4e3e73101d8a0460459baab&#96;다. &#96;70d0f1e&#96;가… |
| [q605 보고서&#58; 2026-12-09 동결 점검표 · q605-report.md](q605-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;18bf70bc2… |
| [q610 재녹화 장면 09&#126;11 준비 상태 점검 · q610-report.md](q610-report.md) | 다른 파일은 바꾸지 않았다. &#96;git diff --name-only 18bf70b..HEAD&#96;의 출력은 위 두 파일이다. |
| [q613 보고서&#58; 동결 점검표 두 파일 대조 · q613-report.md](q613-report.md) | &#96;docs/freeze-checklist.md&#96;, 제품 코드, 시험, &#96;security/properties.md&#96;는 바꾸지 않았다. |
| [q630 보고서&#58; 12/4&#126;12/9 동결 일정표 · q630-report.md](q630-report.md) | 제품 코드, 시험, &#96;security/properties.md&#96;는 그대로다. |
| [녹화 당일 점검 · rec-day-check.md](rec-day-check.md) | 저장소 루트에서 아침 촬영 전에 한 번 실행한다. 동결일은 2026-12-09이고 촬영일은 2026-12-10이다. 촬영 순서는 녹화 순서표이… |
| [녹화 당일 런북 실행 · rec-day-runbook-run.md](rec-day-runbook-run.md) | 작업 사본은 &#96;/workspace/kakao-gateway/wt-q685&#96;이고 실행 시점 HEAD는 &#96;919eee94c3ff0bd6e17c09… |
| [녹화 당일 런북 · rec-day-runbook.md](rec-day-runbook.md) | 저장소 루트에서 실행한다. 동결일은 2026-12-09이고 촬영일은 2026-12-10이다. &#96;PY&#96;는 &#96;/home/box/gate-venv-… |
| [녹화 당일 시간표 · recording-day-timing.md](recording-day-timing.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;716fe5086… |
| [q640 녹화 순서표 실행 대조 · recording-order-check.md](recording-order-check.md) | 저장소 루트 &#96;/workspace/kakao-gateway/wt-q640&#96;에서 &#96;PYTHONPATH=gateway&#58;.&#96;와 &#96;/home/box/… |
| [재녹화 장면 09&#126;11 준비 상태 · rerecord-readiness-0911.md](rerecord-readiness-0911.md) | 기준은 작업 시작 때 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-pars… |
| [재녹화 장면 09&#126;11 준비 상태 재점검 (q619 병합 이후) · rerecord-readiness-recheck.md](rerecord-readiness-recheck.md) | 기준은 작업 시작 때 &#96;integration/r21&#96;이다. &#96;git -C /workspace/kakao-gateway/wt-r21 rev-pa… |
| [재녹화 장면 09–11 실행 재점검 · rerecord-scenes-0911-run.md](rerecord-scenes-0911-run.md) | 기준은 작업 시작 때 &#96;integration/r21&#96;의 &#96;a40357668cd85292c306d88dce1e2ea9ef6c84d9&#96;이다. &#96;g… |
| [재녹화 화면 상태 고정 · rerecord-state-freeze.md](rerecord-state-freeze.md) | 동결은 2026-12-09다. &#96;scripts/rerecord&#95;state.py&#96;는 시드 42 재현 실행을 요청 단계 직전 화면에 고정하고 하네… |

## 보안 점검

| 문서 | 한 줄 요약 |
| --- | --- |
| [감사 요청서 대조 · audit-request-consistency.md](audit-request-consistency.md) | 요청서는 &#96;handoff/security-audit-r22-request.md&#96;이다. 작업 시작 때 &#96;git -C /workspace/kaka… |
| [716bcf8 이후 감사 요청서 표 대조 · audit-request-coverage.md](audit-request-coverage.md) | 요청서 &#96;handoff/security-audit-r22-request.md&#96;는 고치지 않았다. 이 대조는 외부로 보내지 않는다. |
| [하네스 감사 HTML 보관 · harness-audit-report.md](harness-audit-report.md) | 하네스 광장에서 실행을 마친 뒤 &#96;GET /plaza/api/export&#96;가 내려주는 JSON을 저장한다. 저장소 루트에서 변환한다. |
| [r14 변이 재측정&#58; 생존분과 보강 시험 · mutation-survivors-r14.md](mutation-survivors-r14.md) | 작성&#58; 개발총괄 작업 사본(integration/r14). 근거&#58; V-M1 수정(&#96;c06b7c4&#96;, &#96;60cdad7&#96;) 뒤 &#96;--only&#96; 재… |
| [q119 감사 내보내기와 실패 폐쇄 · q119-report.md](q119-report.md) | 이미 있음. q115가 병합된 기준에는 JCS JSONL append-only 싱크, 디스크 동기화, 재시작 복구, Ed25519 체크포인트와… |
| [감사 지점 · q473-report.md](q473-report.md) | 변경 파일&#58; &#96;mesh/mcp&#95;adapter.py&#96;, &#96;mesh/tests/test&#95;mcp&#95;adapter.py&#96;, &#96;mesh/README.md… |
| [q484 시나리오 감사 루트 게이트 · q484-report.md](q484-report.md) | 기준은 q470과 q471을 포함하는 &#96;integration/r21&#96;의 &#96;836d72a&#96;다. 작업 브랜치는 &#96;q484-scenario-root… |
| [변경 파일과 감사 지점 · q488-report.md](q488-report.md) | 기준은 r22 묶음 2 병합 이후 &#96;integration/r21&#96;의 &#96;716bcf87af874d5d11192bd011215510dfc3f6b6… |
| [감사 지점 · q493-report.md](q493-report.md) | 변경 파일&#58; &#96;mesh/mcp&#95;adapter.py&#96;, &#96;mesh/README.md&#96;, &#96;mesh/tests/test&#95;mcp&#95;approval&#95;f… |
| [q508 12/7 보안 감사 요청서 초안 · q508-report.md](q508-report.md) | 변경 파일 |
| [변경 파일과 감사 지점 · q509-report.md](q509-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;의 결과는 &#96;ad92f5a… |
| [변경 파일과 감사 지점 · q510-report.md](q510-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;의 결과는 &#96;ad92f5a… |
| [변경 파일과 감사 지점 · q513-report.md](q513-report.md) | 기준은 작업 시작 때 &#96;integration/r21&#96;의 &#96;ad92f5a80781da73b04e2deac4e961f146a32e7e&#96;다. 작업… |
| [감사 지점 · q516-report.md](q516-report.md) | 변경 파일&#58; &#96;web/mesh/live.py&#96;, &#96;web/mesh/tests/test&#95;live&#95;map.py&#96;, &#96;web/mesh/tests/t… |
| [기준과 감사 범위 · q518-report.md](q518-report.md) | 문서 갱신 커밋은 fcc6463bd9fa0a6419c167f6f2d134db8db32ca4이다. |
| [변경 파일과 감사 지점 · q522-report.md](q522-report.md) | 기준은 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; = &#96;2b49f7… |
| [변경 파일과 감사 지점 · q523-report.md](q523-report.md) | 기준은 작업 시작 때 &#96;integration/r21&#96;의 &#96;38fd1df87376bacf248d8d2c7f5c3234bb2b428a&#96;다. 이 커… |
| [변경 파일과 감사 지점 · q527-report.md](q527-report.md) | 시험을 추가한 커밋은 &#96;85536e43267a10c9850eeb1291b9978b84b67979&#96;다. |
| [변경 파일과 감사 지점 · q532-report.md](q532-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;는 &#96;a7c24fa4e02… |
| [변경 파일과 감사 지점 · q533-report.md](q533-report.md) | 기준은 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; = &#96;a7c24f… |
| [변경 파일과 감사 지점 · q536-report.md](q536-report.md) | 시험과 속성 정의를 추가한 커밋은 &#96;67f0f2e86fcd773945204a35885158f02b548b58&#96;다. |
| [변경 파일과 감사 지점 · q546-report.md](q546-report.md) | 시험과 속성 정의를 추가한 커밋은 &#96;29be11df895a9a1e361bec2fa96851f997f7f90e&#96;다. |
| [변경 파일과 감사 지점 · q547-report.md](q547-report.md) | 근거 표를 추가한 커밋은 &#96;bfe69e826a9b62a47f3c5c71b09bf1232ba9b1e2&#96;다. |
| [변경 파일과 감사 지점 · q555-report.md](q555-report.md) | 점검 목록을 추가한 커밋은 &#96;90c679a9b9ffa75d7e24e927d3f6f547170d5171&#96;다. |
| [변경 파일과 감사 지점 · q559-report.md](q559-report.md) | 기준은 작업 시작 때 &#96;integration/r21&#96;의 &#96;c14071c36472516f55444cd0cb4721004f4c8114&#96;다. &#96;gi… |
| [변경 파일과 감사 지점 · q567-report.md](q567-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;969ac2fbe23db… |
| [변경 파일과 감사 지점 · q580-report.md](q580-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;a4ff42c90… |
| [변경 파일과 감사 지점 · q585-report.md](q585-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;6b38ff3de43fb… |
| [감사 확인 지점 · q655-report.md](q655-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;a40357668cd85292c306d88dce1e2ea9ef6c84d9&#96;였다. &#96;git -… |
| [변경 파일과 감사 지점 · q689-report.md](q689-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;8eff37242152a8c18ff04a24dedb82d073753cd0&#96;이며 &#96;f10a87… |
| [연결과 감사 지점 · q733-report.md](q733-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;c9b104425034f… |
| [감사 기록 형식 · q734-report.md](q734-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;feacb837c1… |
| [q750 감사 표 상세와 체인 연결 보기 · q750-report.md](q750-report.md) | &#96;web/harness/static/index.html&#96;은 바꾸지 않았다. &#96;harness.js&#96;, &#96;harness.css&#96;, &#96;gateway… |
| [감사 레코드 입력 · q776-report.md](q776-report.md) | 작업 시작 기준은 &#96;integration/r21&#96;의 &#96;b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398&#96;이다. 작업 시… |
| [변경 파일과 감사 지점 · q780-report.md](q780-report.md) | 작업 시작 &#96;integration/r21&#96;은 &#96;8609b2a&#96;다. &#96;f10a873&#96;을 포함한다. &#96;wt-r21&#96; HEAD는 &#96;344f705a0… |
| [변경 파일과 감사 지점 · q786-report.md](q786-report.md) | 기준 &#96;wt-r21&#96; HEAD(작업 시작)&#58; &#96;344f705a07cebe9f242cffe7235921fc64ec7d4f&#96; 이 커밋은 &#96;f10a… |
| [변경 파일과 감사 지점 · q795-report.md](q795-report.md) | &#96;gateway/gateway&#96; diff는 없다. 확인 서명, 주인 확인, &#96;no&#95;write&#95;down&#96;, &#96;not&#95;your&#95;confirmati… |
| [감사자가 볼 파일 · q800-report.md](q800-report.md) | 브랜치 &#96;q800-ui-spec-conformance-fixes&#96;. 작업 사본 &#96;/workspace/kakao-gateway/wt-q800&#96;.… |
| [감사자가 볼 동작 · q834-report.md](q834-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;이다. &#96;git -… |
| [변경 파일과 감사 지점 · q848-report.md](q848-report.md) | &#96;gateway/gateway&#96; diff는 없다. 핀 파일 &#96;scripts/harness&#95;plaza&#95;pin.json&#96;, &#96;scripts/sce… |
| [감사 루트 · q891-report.md](q891-report.md) | B3 x402 기록은 실행에 쓴 네트워크를 &#96;x402.network&#96;로 낸다. 기본 v2 화면의 요약 카드와 흐름 문구는 그 값과 같다. 허용… |
| [12/7 보안 감사 요청 (r20&#126;r22) · security-audit-r22-request.md](security-audit-r22-request.md) | 초안, 발송 전 사용자 확인 필요 |
| [보안 감사 요청 r24 (feat/r24-builder-review, 빌더 자동 검수 반려 대응) · security-request-r24.md](security-request-r24.md) | &#96;/tmp/r23-gatevenv/bin/python scripts/builder&#95;review&#95;check.py --json &#60;경로&#62;&#96; |
| [보안 감사 요청 r25 (feat/r25-builder-connect, 빌더 1.0.5 연결 실패 대응 안 A) · security-request-r25.md](security-request-r25.md) | &#96;scripts/builder&#95;review&#95;check.py&#96;&#58; 설명 PASS 0건, 최상위본문 PASS 0건, 구조화본문 PASS 0건, 도구… |
| [r13 보안 판정 (integration/r13 52ebd3c) · security-verdict-r13.md](security-verdict-r13.md) | OK. 차단 항목 0건. 낮음 6건(V-S1, V-T1, V-T2, V-U1, L-4, L-5)과 정보 4건은 r14에서 고친다. B50(F2… |
| [r14 보안 판정 (integration/r14 8b4b24f) · security-verdict-r14.md](security-verdict-r14.md) | 조건부. 차단 1건(V-M1, 변이 증거). 제품 코드 차단은 0건이다. |
| [r14 재판정 (integration/r14 4bca259) · security-verdict-r14b.md](security-verdict-r14b.md) | &#42;&#42;OK. 차단 0건.&#42;&#42; 남는 것은 낮음 이월 2건(V-B1, L-6)과 정보·게이트 권고다. |
| [보안 판정 r15 (integration/r15 b5868a6) · security-verdict-r15.md](security-verdict-r15.md) | &#42;&#42;조건부. 차단 1건(F-1). 변이 134건 전체 원자료 대기.&#42;&#42; |
| [보안 판정 r15b (integration/r15 7e4bde1) · security-verdict-r15b.md](security-verdict-r15b.md) | &#42;&#42;OK. 차단 0건.&#42;&#42; 새 발견 F-4(중간, 비차단 이월). |
| [보안 판정 r16 (integration/r16 c7d398c) · security-verdict-r16.md](security-verdict-r16.md) | &#42;&#42;OK. 차단 0건.&#42;&#42; F-4 해소. 새 발견 F-5(낮음), F-6(낮음), F-7(정보). 모두 비차단 이월. |
| [보안 판정 r17 (integration/r17 1bc492a) · security-verdict-r17.md](security-verdict-r17.md) | &#42;&#42;OK. 차단 0건.&#42;&#42; F-7 해소. F-5·F-6은 r16 재현 형태가 모두 닫혔다. 새 발견 F-8(낮음), F-9(낮음), F-10(… |
| [보안 판정 r18 (integration/r18 7257f74) · security-verdict-r18.md](security-verdict-r18.md) | &#42;&#42;OK. 차단 0건.&#42;&#42; F-9·F-10 해소, F-8 r17 12형태 모두 닫힘. 새 발견 F-11(낮음), F-12(낮음), F-13(정… |
| [보안 판정 r19 (integration/r19 39e6118) · security-verdict-r19.md](security-verdict-r19.md) | &#42;&#42;OK. 차단 0건.&#42;&#42; F-11 해소, F-12의 r18 13형태가 모두 막힘, F-13 문서 기록 적절. 새 발견은 F-14(낮음), F… |
| [r24 보안 판정&#58; ae55e657 (feat/r24-builder-review) — &#42;&#42;최종&#42;&#42; · security-verdict-r24.md](security-verdict-r24.md) | F-16·F-17·F-23 방어는 회귀하지 않았고 숨은 코드 변경도 없다. 조건은 없다. 새 발견은 낮음 2건(F-26, F-27)과 정보 1… |
| [r25 보안 판정 — 최종 · security-verdict-r25.md](security-verdict-r25.md) | &#42;&#42;판정&#58; OK (안 A 허용). 낮음 발견 2건(F-29, F-30)과 권고 3건(R-1&#126;R-3)을 붙인다. 필수 수정 없음.&#42;&#42; 막는 항목… |

## 운영 도구

| 문서 | 한 줄 요약 |
| --- | --- |
| [게이트 실행 환경 대조 · ci-env-parity.md](ci-env-parity.md) | &#96;.github/workflows/gate.yml&#96;은 Ubuntu 러너에서 Python 3.13을 설정하고, 복사본 방식으로 &#96;${HOME}/… |
| [새 복제본 재점검 기록(2026-12-04, q656) · clean-clone-recheck-1204.md](clean-clone-recheck-1204.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;999457278… |
| [새 복제본 재현 기록(2026-12-04, q632) · clean-clone-repro-1204.md](clean-clone-repro-1204.md) | 기준 커밋은 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력 &#96;72748be6854… |
| [시연 증거 묶음 · demo-evidence-bundle.md](demo-evidence-bundle.md) | 저장소 루트에서 표준 라이브러리만 설치된 Python으로 실행한다. 출력 디렉터리는 새 경로 또는 비어 있는 디렉터리로 지정한다. |
| [B45 보고&#58; live&#95;regression&#95;attacks 측정값 연결 (개발6, 2026-12-02 KST) · dev6-b45-report.md](dev6-b45-report.md) | &#96;security/live-regression/attacks&#96;의 &#96;test&#95;attacks&#42;.py&#96; 13개를 직렬로 실행했다(&#96;unshare -… |
| [불안정 시험 수정 보고 (fix/flaky-r13-q151, 개발6, 2026-12-02 KST) · dev6-flaky-fix-report.md](dev6-flaky-fix-report.md) | 시작 전 &#96;pgrep&#96;에 서명기 프로세스가 없었다. 인터프리터 &#96;/workspace/kakao-gateway/gateway/.venv/bin/… |
| [불안정 테스트 목록 (개발6, 갱신 2026-12-02 08&#58;56 KST) · dev6-flaky.md](dev6-flaky.md) | &#96;fix/flaky-r13-q151&#96;는 &#96;origin/integration/r13&#96; 654e625 위에 q151(288c656)만 올렸다. p… |
| [개발6 r13 pytest 실패 정리 (fix/r13-pytest) · dev6-r13-pytest-report.md](dev6-r13-pytest-report.md) | 작성 09&#58;25 KST. 브랜치 fix/r13-pytest, 기준 fix/flaky-r13-q151 8cee395. |
| [개발6 보고&#58; CI·회귀 게이트 (갱신 2026-12-02 KST) · dev6-report.md](dev6-report.md) | &#96;test&#95;p19&#95;isolation.py&#96;는 &#96;gateway/&#96; 트리 안에 있어 파일 한 줄이라도 바꾸면 LIVE-P23 고정 트리 ID(5a… |
| [개발 7번 보고&#58; B-C11 지표 스크립트 (P76) · dev7-metrics-report.md](dev7-metrics-report.md) | &#96;feature/metrics-r12b&#96;, 기준 &#96;main&#96;/&#96;integration/r12b&#96; &#96;d604f0c6d2eda1f610863d9e6… |
| [개발 7번 보고&#58; C4 읽기·쓰기 세션 분리 (r12b 기준) · dev7-report.md](dev7-report.md) | 파일을 &#96;security/live-regression/attacks/test&#95;attacks&#95;c4.py&#96;에 넣었다. 실행은 이 파일을 &#96;gate… |
| [고친 문서 · doc-commands-audit.md](doc-commands-audit.md) | 변경 파일은 이 감사표, &#96;handoff/q631-report.md&#96; 및 아래 표의 문서 5개다. 감사자는 실행 불가 사유, 각 명령의 결과,… |
| [final4 단계 비교 · final4-diff.md](final4-diff.md) | 기준은 작업 시작 시점의 &#96;integration/r21&#96; 커밋 &#96;2b49f76da56de463147cc8649b16ef3a8e5f4eb0&#96;이다… |
| [심사 근거 숫자 대조 · judge-qa-numbers-check.md](judge-qa-numbers-check.md) | 측정 시작 커밋은 &#96;18bf70bc26e07624a5915b2942e4fc91f40e3593&#96;이다. 작업 시작 때 &#96;git -C /worksp… |
| [심사 시연 재현 절차 · judging-demo-runbook.md](judging-demo-runbook.md) | Bash, Python 가상환경과 저장소의 게이트웨이 의존성, 브라우저, 루프백 접속 권한이 필요하다. 녹화에는 Chromium과 ffmpeg… |
| [실제 AI 모델 목록 엔드포인트 점검 · llm-endpoint-probe.md](llm-endpoint-probe.md) | 저장소 루트에서 실제 AI 실행에 사용할 환경으로 아래 명령을 실행한다. &#96;GATEWAY&#95;LLM&#95;BASE&#95;URL&#96;은 OpenAI 호환 기본 주… |
| [mesh 토폴로지 점검 · mesh-topology-check.md](mesh-topology-check.md) | 저장소 루트에서 init 출력 디렉터리를 지정한다. 아래 예시는 19000번대 루프백 포트로 묶음을 만들고 기동 전에 점검한다. |
| [고아 mesh.node 점검 · orphan-nodes.md](orphan-nodes.md) | 저장소 루트에서 실행한다. |
| [주인 CLI 활동 기록 조회 · owner-cli-history.md](owner-cli-history.md) | 노드 데이터가 있는 실행 디렉터리의 주인 묶음을 지정한다. 예시의 주인 묶음은 &#96;run/owner-A&#96;이고 개인 노드의 감사 파일은 &#96;run/… |
| [핀 목록 · pins-inventory.md](pins-inventory.md) | 기준 커밋은 &#96;4fd436b698fed5f049c034497a77e7f49537c9ca&#96;이다. &#96;feat/r21-multihost&#96;이고 &#96;91… |
| [proposal/01&#95;problem.md 근거 표시 · proposal-01-marks.md](proposal-01-marks.md) | 기준 SHA는 &#96;787101640f838e22980512fb78e5495552ef1650&#96;이다. 표시 줄은 &#96;rg -n '&#92;&#91;근거 필요&#92;&#93;&#124;&#92;… |
| [기획서 근거 표시 정리 우선순위 · proposal-marks-priority.md](proposal-marks-priority.md) | 작업 시작 시 &#96;integration/r21&#96; HEAD는 &#96;58ea131cbb3d9dc979042f99842c1c06ccfb85b8&#96;이다. &#96;… |
| [기획서 남은 근거 표시 전수 · proposal-marks-rest.md](proposal-marks-rest.md) | 작업 시작 시 &#96;integration/r21&#96; HEAD는 &#96;f10a87364a1d8675483d64fc48c9004e0a211f36&#96;이다. &#96;… |
| [기획서 숫자 대조 · proposal-numbers-check.md](proposal-numbers-check.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;999457278… |
| [기획서 참조 점검 · proposal-refs-audit.md](proposal-refs-audit.md) | 기준 HEAD &#96;6f5673869daf7a0b9786d98f471bdb377bcbace1&#96;. 경로는 저장소 루트에서 &#96;test -e&#96;로 확인했… |
| [기획서와 실행 결과 일치 점검표 · proposal-run-check.md](proposal-run-check.md) | q518 갱신 기준은 &#96;integration/r21 2b49f76&#96; (2026-12-04 02&#58;19&#58;08 Asia/Seoul 확인)다. 주장… |
| [기획서 문체 정리 · proposal-style-pass.md](proposal-style-pass.md) | 기준 커밋은 &#96;5b03e78718635c438800cd586cceb6ba482e3154&#96;이다. &#96;integration/r21&#96;과 같고 &#96;fea… |
| [B26 SDK 적합성 시험과 MCP stdio 예제 · q124-report.md](q124-report.md) | 공통 계약 시험은 OpenAI, Anthropic, MCP 직접 호출, MCP stdio에 거부·대기·withheld 세 판정을 적용해 총 1… |
| [q471 mesh MCP 어댑터 · q471-report.md](q471-report.md) | 게이트웨이, 공용, 개인 A·B 노드를 루프백에서 띄운다. 같은 초기 상태에서 stdio MCP와 직접 HTTP를 각각 실행해 개인 쓰기, 공… |
| [q472 MCP shared&#95;write에 expected&#95;version 추가 · q472-report.md](q472-report.md) | &#96;git fetch&#96; 후 &#96;git rev-parse origin/integration/r21&#96; 결과는 &#96;804fc8ca732444b1404a6… |
| [변경 파일 · q472b-report.md](q472b-report.md) | &#96;mesh/shared&#95;node.py&#96;와 &#96;gateway/&#96;는 수정하지 않았다. |
| [q474 A1 작업 보고서 · q474-report.md](q474-report.md) | 작업 사본은 &#96;/workspace/kakao-gateway/wt-q474&#96;, 브랜치는 &#96;q474-a1-register-scripts-recor… |
| [q475 B3 공동 구매 분담 정산 · q475-report.md](q475-report.md) | 기준은 &#96;integration/r21&#96;의 &#96;70d0f1e&#96;다. &#96;e4629bf&#96;는 그 조상이다. &#96;mesh/mcp&#95;adapter.py&#96;가 있다… |
| [q476 A4 공용 기록 보호 장면(런 M4) · q476-report.md](q476-report.md) | 기준은 integration/r21 &#96;70d0f1e&#96;다. 이 커밋은 q470 공용 항목의 저자·version·접두사 예약·철회와 q471 &#96;m… |
| [q477-report.md](q477-report.md) | 변경 파일은 &#96;handoff/q477-report.md&#96; 하나다. 규칙 모듈, 시나리오, 시험, &#96;web/mesh/fixtures/m3-sta… |
| [q478-report.md](q478-report.md) | 변경 파일 |
| [변경 파일 · q479-report.md](q479-report.md) | &#96;mesh/run&#95;demo.py&#96;, &#96;mesh/multihost.py&#96;, &#96;mesh/shared&#95;node.py&#96;, &#96;mesh/private&#95;n… |
| [변경 파일 · q480-report.md](q480-report.md) | &#96;mesh/rules/care&#95;status.py&#96;, &#96;mesh/scenarios/b4&#95;care.py&#96;, &#96;mesh/tests/test&#95;scen… |
| [변경 파일 · q481-report.md](q481-report.md) | &#96;mesh/rules/team&#95;status.py&#96;, &#96;mesh/scenarios/b5&#95;notice.py&#96;, &#96;gateway/scripts/sc… |
| [기준 · q482-report.md](q482-report.md) | 변경 파일&#58; |
| [q483 문서와 기획서의 확장 기능 반영 · q483-report.md](q483-report.md) | 2026-12-04 KST 기준은 integration/r21 &#96;836d72a&#96;다. &#96;70d0f1e&#96;가 조상이며 q470 공용 기록 보호와 q… |
| [q486 공용 노드의 예약 접두사를 규칙 표에서 가져오기 · q486-report.md](q486-report.md) | 기준은 &#96;origin/integration/r21&#96;의 &#96;769dc9ec2f915c384abb31f0e40a9ee624052cab&#96;다. 작업 브… |
| [q487 지도 서버 Host 검사 · q487-report.md](q487-report.md) | 기준은 &#96;integration/r21&#96;의 &#96;769dc9ec2f915c384abb31f0e40a9ee624052cab&#96;(r22 묶음 1 병합 뒤… |
| [q489-report.md](q489-report.md) | 변경 파일&#58; |
| [변경 파일 · q490-report.md](q490-report.md) | &#96;mesh/private&#95;node.py&#96;, &#96;mesh/common.py&#96;, &#96;mesh/shared&#95;node.py&#96;, &#96;mesh/run&#95;demo… |
| [변경 파일 · q491-report.md](q491-report.md) | &#96;mesh/run&#95;demo.py&#96;, &#96;mesh/multihost.py&#96;, &#96;mesh/shared&#95;node.py&#96;, &#96;mesh/private&#95;n… |
| [변경 파일 · q492-report.md](q492-report.md) | &#96;mesh/run&#95;demo.py&#96;, &#96;mesh/shared&#95;node.py&#96;, &#96;mesh/private&#95;node.py&#96;, &#96;mesh/common… |
| [변경 파일 · q494-report.md](q494-report.md) | 공용 노드와 게이트웨이 코드, &#96;gateway/gateway&#96;는 이 브랜치의 수정 파일에 없다. |
| [검증 · q495-report.md](q495-report.md) | &#96;web/mesh/server.py&#96;에서 IPv6 루프백에 바인드하고 &#96;MESH&#95;MAP&#95;ALLOWED&#95;HOSTS&#96;가 없을 때만 기본 목록에 &#96;… |
| [시험 · q496-report.md](q496-report.md) | 감사자는 아래를 본다. |
| [변경 파일 · q501-report.md](q501-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;와 &#96;integration… |
| [확인 결과 · q502-report.md](q502-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;는 &#96;836d72a668c… |
| [변경 파일 · q504-report.md](q504-report.md) | 구현과 시험을 담은 커밋은 &#96;7882094e2bbf0f68d0501ad75e8c2dacf86c4d93&#96;이다. |
| [변경 파일 · q505-report.md](q505-report.md) | 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;은 그대로다. |
| [기준 · q506-report.md](q506-report.md) | 변경 파일&#58; |
| [점검 결과 · q511-report.md](q511-report.md) | 대상 문서는 &#96;proposal/&#42;.md&#96; 네 파일, &#96;README.md&#96;, &#96;mesh/README.md&#96;다. 점검표 1,027행 중 일치 62… |
| [변경 파일 · q512-report.md](q512-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;와 &#96;integration… |
| [변경 파일 · q514-report.md](q514-report.md) | 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;, &#96;scripts/ci&#95;audit&#95;roots.py&#96;의 &#96;EXPEC… |
| [변경 파일 · q515-report.md](q515-report.md) | &#96;web/mesh/live.py&#96;, &#96;web/mesh/tests/test&#95;live&#95;secret&#95;file.py&#96;, &#96;security/proper… |
| [기준과 범위 · q519-report.md](q519-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; 결과는 &#96;2b49f76d… |
| [변경 파일 · q520-report.md](q520-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;와 &#96;integration… |
| [변경 파일 · q521-report.md](q521-report.md) | 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;은 그대로다. |
| [기준과 검증 범위 · q524-report.md](q524-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; 결과와 &#96;integrat… |
| [기준 · q525-report.md](q525-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; 결과는 &#96;89f96625… |
| [변경 파일 · q526-report.md](q526-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96; 출력과 &#96;integrat… |
| [기준과 결과 · q529-report.md](q529-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;의 출력은 &#96;a7c24fa… |
| [변경 파일 · q534-report.md](q534-report.md) | 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;, &#96;security/properties.md&#96;는 그대로다. |
| [불일치 23행 재확인 · q537-report.md](q537-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;872902b76… |
| [저장소 루트 점검 · q538-report.md](q538-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;872902b76… |
| [기준 · q539-report.md](q539-report.md) | 게이트는 모든 선택 단계를 실행하고 종료 코드 1을 반환했다. pytest 실패는 &#96;tests/test&#95;readme&#95;commands&#95;exist… |
| [q540-report.md](q540-report.md) | 작업 시작 시 &#96;wt-r21&#96;의 HEAD와 &#96;feat/r21-multihost&#96;의 팁은 &#96;09068e308e6a749feb67c44861b6f… |
| [작업 기준 · q541-report.md](q541-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;09068e308e… |
| [변경 파일 · q542-report.md](q542-report.md) | 코드, 시험, 핀은 그대로다. |
| [변경 파일 · q543-report.md](q543-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;872902b76… |
| [기준 · q544-report.md](q544-report.md) | &#96;web/mesh/static/memory&#95;map.js&#96;에 &#96;meetup&#95;multisign&#95;only&#96;의 한국어 설명을 등록했다. &#96;mesh/m… |
| [q545-report.md](q545-report.md) | 변경 파일 |
| [기준 · q548-report.md](q548-report.md) | &#96;deploy/Dockerfile&#96;, &#96;deploy/Dockerfile.dockerignore&#96;에서 점검 도구 한 파일의 복사 경로와 빌드 컨… |
| [q549-report.md](q549-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 출력은 &#96;45f2ddf63d… |
| [작업 기준 · q550-report.md](q550-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;45f2ddf63d… |
| [변경 파일 · q551-report.md](q551-report.md) | 코드, 시험, 핀은 그대로다. |
| [기준 · q552-report.md](q552-report.md) | 변경 파일&#58; &#96;handoff/security-audit-r22-request.md&#96; |
| [작업 기준 · q553-report.md](q553-report.md) | 스모크 변경, 시험, 속성 정의를 담은 커밋은 &#96;4a4a2bdd48ba43666d4a8c6b2278702594b2d671&#96;이다. |
| [범위 · q554-report.md](q554-report.md) | 감사자가 볼 지점&#58; 시험 수 319와 mutation 24가 현재 1487과 18과 다른지, S1&#126;S3 루트 접두 8자와 단계 수가 핀과 같은… |
| [작업 기준 · q556-report.md](q556-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;c14071c36… |
| [q557-report.md](q557-report.md) | 작업 시작 시점의 &#96;wt-r21&#96; HEAD와 작업 사본의 기준 커밋은 모두 &#96;c14071c36472516f55444cd0cb4721004f4c… |
| [변경 파일 · q558-report.md](q558-report.md) | 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;, &#96;security/properties.md&#96;는 그대로다. |
| [구현 근거 · q560-report.md](q560-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;969ac2fbe… |
| [행별 처리 · q561-report.md](q561-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;969ac2fbe… |
| [검증 · q563-report.md](q563-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;969ac2fbe… |
| [q564-report.md](q564-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;969ac2fbe23db… |
| [변경 파일 · q566-report.md](q566-report.md) | 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;, &#96;scripts/ci&#95;audit&#95;roots.py&#96;의 기대값, &#96;… |
| [기준과 커밋 · q568-report.md](q568-report.md) | &#96;web/x402view/server.py&#96;의 실행 기록 검증은 소켓 바인딩 전에 &#96;x402.network&#96;를 검사한다. 명시된 값은 &#96;moc… |
| [q569-report.md](q569-report.md) | 작업 시작 시 &#96;integration/r21&#96; HEAD와 작업 브랜치의 기준은 모두 &#96;4fd436b698fed5f049c034497a77e7f… |
| [q571-report.md](q571-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;4fd436b698fed… |
| [기준 · q572-report.md](q572-report.md) | 감사자가 봐야 할 지점&#58; |
| [변경 파일 · q573-report.md](q573-report.md) | 제품 코드, 시험, 픽스처, &#96;scripts/scenario&#95;roots.json&#96;, &#96;scripts/ci&#95;scenario&#95;roots.py&#96;는… |
| [범위 · q574-report.md](q574-report.md) | 감사자가 볼 지점&#58; 8–11단계 사유가 &#96;not&#95;owner&#96;, &#96;no&#95;token&#96;, &#96;replay&#96;, &#96;not&#95;gateway&#96;인지, 공식 10… |
| [q575-report.md](q575-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;와 &#96;feat/r21-mult… |
| [q576-report.md](q576-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;96d01be54… |
| [작업 기준 · q577-report.md](q577-report.md) | &#96;deploy/tests/test&#95;runbook&#95;matches&#95;checks.py&#96;는 &#96;mcp&#96;와 &#96;demo&#96;의 절차서 표에서 HTTP 메서드,… |
| [기준 · q578-report.md](q578-report.md) | 감사자가 봐야 할 지점&#58; |
| [변경 파일 · q579-report.md](q579-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;a4ff42c906a9e… |
| [기준 · q581-report.md](q581-report.md) | 변경 파일&#58; &#96;handoff/security-audit-r22-request.md&#96; |
| [작업 기준 · q583-report.md](q583-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;6b38ff3de43fb… |
| [기준 · q584-report.md](q584-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과와 &#96;integratio… |
| [범위 · q586-report.md](q586-report.md) | 감사자가 볼 지점&#58; 8단계는 &#96;private.read&#96; &#96;not&#95;owner&#96;, 9단계는 &#96;private.read&#96; &#96;no&#95;token&#96;, 10단… |
| [hotfix 절차서 대조 · q590-report.md](q590-report.md) | 동결일은 2026-12-09다. 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEA… |
| [행별 근거 · q594-report.md](q594-report.md) | 동결일은 2026-12-09다. 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEA… |
| [검증 · q596-report.md](q596-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;b2f8c56848… |
| [q597-report.md](q597-report.md) | 변경 파일 |
| [기준 · q598-report.md](q598-report.md) | 파일 열의 &#96;02&#96;는 &#96;proposal/02&#95;impl&#95;status.md&#96;, &#96;03&#96;은 &#96;proposal/03&#95;scenario&#95;matrix.md… |
| [작업 기준 · q599-report.md](q599-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;58ea131cbb3d9… |
| [기준 · q600-report.md](q600-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 출력은 &#96;58ea131cbb… |
| [q603-report.md](q603-report.md) | 시작 시점 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD… |
| [slow-tests.txt 상위 10개 기록 · q604-report.md](q604-report.md) | 변경 파일은 &#96;scripts/final4.sh&#96;, 검증 기록은 &#96;handoff/q604-report.md&#96;다. |
| [집계 · q606-report.md](q606-report.md) | 기준 SHA &#96;18bf70bc26e07624a5915b2942e4fc91f40e3593&#96;는 작업 시작 때 &#96;git -C /workspace/k… |
| [q607 보고서&#58; proposal/00&#95;toc.md·03&#95;scenario&#95;matrix.md 근거 표시 정리 · q607-report.md](q607-report.md) | &#96;python3 scripts/proposal&#95;marks.py --json&#96; 결과다. |
| [작업 기준 · q608-report.md](q608-report.md) | 두 파일의 속성 참조 정정과 보고서 초안은 &#96;817a545f81ceb2e7190fbb215db038fbb00ae373&#96;에 담았다. 검증 결과와… |
| [변경 전 대기 지점 · q609-report.md](q609-report.md) | 두 sleep은 연결 재시도 간격이었다. q604 기록에서 복구 시험 호출은 23.24초였으며, 당시 실패 지점은 중복 서명기의 20초 종료… |
| [범위 · q611-report.md](q611-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;18bf70bc2… |
| [q612-report.md](q612-report.md) | 작업 시작 시점의 &#96;integration/r21&#96;은 &#96;6282a0362a9b2b23e5841b12387804359aed6a58&#96;이다. &#96;git… |
| [q617-report.md](q617-report.md) | 기준 &#96;integration/r21&#96; 및 &#96;wt-r21&#96; HEAD는 모두 &#96;787101640f838e22980512fb78e5495552ef1… |
| [변경 파일 · q618-report.md](q618-report.md) | &#96;python3 scripts/proposal&#95;marks.py --json&#96; 결과다. 전후가 같다. |
| [q619 보고서 · q619-report.md](q619-report.md) | 변경 파일&#58; |
| [시험 결과 · q620-report.md](q620-report.md) | 동결일은 2026-12-09이다. 작업 시작 시 integration/r21과 &#96;git -C /workspace/kakao-gateway/wt… |
| [q621 12/6·12/7 결정 입력 · q621-report.md](q621-report.md) | &#96;git diff --name-only 787101640f838e22980512fb78e5495552ef1650..HEAD&#96;의 산출은 위 두… |
| [제외 목록 · q623-report.md](q623-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [q624 보고서 · q624-report.md](q624-report.md) | 제품 코드, 시험, &#96;security/properties.md&#96;, 문서 본문은 바꾸지 않았다. |
| [검증 결과 · q625-report.md](q625-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;a446cfd068… |
| [q626 보고서&#58; 러너 exit=143·137 되돌림 개선안 · q626-report.md](q626-report.md) | 실제 &#96;/workspace/kakao-gateway/handoff/queue/runner5.sh&#96;, stager.sh, refill.sh는 고… |
| [기준과 커밋 · q627-report.md](q627-report.md) | &#96;deploy/startup&#95;check.py&#96;의 IPv4 루프백 포트 점검에서 &#96;bind()&#96; 전에 &#96;SO&#95;REUSEADDR&#96;를 설정하는지 확… |
| [q628 보고서 · q628-report.md](q628-report.md) | 변경 파일&#58; |
| [시험 결과 · q629-report.md](q629-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [q631-report.md](q631-report.md) | 변경 파일은 &#96;handoff/doc-commands-audit.md&#96;, &#96;handoff/q631-report.md&#96;, &#96;docs/README.… |
| [q632-report.md](q632-report.md) | 변경 파일은 &#96;handoff/clean-clone-repro-1204.md&#96;, &#96;README.md&#96;, &#96;handoff/q632-report.m… |
| [q633-report.md](q633-report.md) | 변경 파일&#58; |
| [최초 실행 · q634-report.md](q634-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [q636-report.md](q636-report.md) | 변경 파일 |
| [실행 결과 · q637-report.md](q637-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;6f5673869daf7a0b9786d98f471bdb377bcbace1&#96;이다. 작업 시작… |
| [진입점별 실제 실행 · q638-report.md](q638-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;6f5673869daf7a0b9786d98f471bdb377bcbace1&#96;이다. &#96;wt-r2… |
| [변경 파일 · q639-report.md](q639-report.md) | &#96;proposal/01&#95;problem.md&#96;와 &#96;proposal/03&#95;scenario&#95;matrix.md&#96;는 전수 표의 대상이다. 두 파일의 문… |
| [q640-report.md](q640-report.md) | 변경 파일 |
| [시험 결과 · q641-report.md](q641-report.md) | 동결일은 2026-12-09다. 작업 시작 시 &#96;integration/r21&#96;은 &#96;72748be6854b4b15504800098026dc45d… |
| [기준 · q642-report.md](q642-report.md) | 변경 파일&#58; |
| [실행 환경 · q643-report.md](q643-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;72748be6854b4b15504800098026dc45dfb94617&#96;이다. 작업 시작… |
| [불일치 · q644-report.md](q644-report.md) | 변경 파일&#58; &#96;handoff/audit-request-consistency.md&#96;, &#96;handoff/security-audit-r22-requ… |
| [실행 결과 · q645-report.md](q645-report.md) | 동결일은 2026-12-09다. |
| [변경 파일 · q646-report.md](q646-report.md) | &#96;handoff/memory-split/rehearsal-s1-s3.md&#96;, &#96;rehearsal-m9-x402.md&#96;, &#96;rehearsal-b… |
| [q647-report.md](q647-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;72748be6854b4b15504800098026dc45dfb94617&#96;이다. &#96;git -… |
| [커밋 · q648-report.md](q648-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;7a08aa94b… |
| [문서 확인 · q649-report.md](q649-report.md) | 기준 &#96;wt-r21&#96; HEAD와 작업 시작 시 &#96;integration/r21&#96;은 &#96;f10a87364a1d8675483d64fc48c9004e0… |
| [검사 대상 · q651-report.md](q651-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;와 &#96;integration/r… |
| [q652 보고서 · q652-report.md](q652-report.md) | 변경 파일&#58; |
| [기준 · q653-report.md](q653-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;a40357668cd85292c306d88dce1e2ea9ef6c84d9&#96;였다. &#96;f10a8… |
| [포트 대조 · q654-report.md](q654-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;a40357668cd85292c306d88dce1e2ea9ef6c84d9&#96;다. &#96;git -C… |
| [q656-report.md](q656-report.md) | 변경 파일은 &#96;handoff/clean-clone-recheck-1204.md&#96;, &#96;handoff/q656-report.md&#96;다. &#96;READM… |
| [기준 · q657-report.md](q657-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;999457278… |
| [재확인 · q658-report.md](q658-report.md) | 제품 코드, 시험, &#96;security/properties.md&#96;, M1 18단계 감사 루트, 공식 S1&#126;S3 핀은 바꾸지 않았다. |
| [q659 보고서 머리 문구 시험 · q659-report.md](q659-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;999457278dabb89db96491c7f86f48b0e8b5410d&#96;였다. &#96;git -… |
| [q660-report.md](q660-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;999457278dabb89db96491c7f86f48b0e8b5410d&#96;였다. &#96;git -… |
| [q661-report.md](q661-report.md) | 작업 시작 시 &#96;wt-r21&#96;의 HEAD는 &#96;6ad68ed236f487fe52c1823b9ea587c6e5afc7a7&#96;이다. 작업 사본의 &#96;i… |
| [변경 파일 · q662-report.md](q662-report.md) | &#96;handoff/m9-two-owner-switch-plan.md&#96;, 제품 코드, 시험, 핀, &#96;security/properties.md&#96;는… |
| [q663-report.md](q663-report.md) | 변경 파일 |
| [변경 파일 · q664-report.md](q664-report.md) | 제품 코드, &#96;security/properties.md&#96;, 핀, 시험 기대값은 이 브랜치에 없다. |
| [q665-report.md](q665-report.md) | 동결일은 2026-12-09다. 작업 시작 시점의 &#96;integration/r21&#96;은 &#96;716fe5086901c61e695a9e92286536c… |
| [참조 범위 · q666-report.md](q666-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;716fe5086901c61e695a9e92286536cc2083f235&#96;다. 이 커밋은 &#96;… |
| [포트 대조 · q667-report.md](q667-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;716fe5086901c61e695a9e92286536cc2083f235&#96;다. &#96;git -C… |
| [작업 기준 · q668-report.md](q668-report.md) | 기준의 추적 마크다운 367개에서 탭과 공백을 섞은 들여쓰기 및 파일 끝 개행 누락은 0건이다. |
| [기준과 커밋 · q670-report.md](q670-report.md) | 지정 가상환경에서 &#96;gateway/scripts/scenario&#95;b3&#95;copurchase.py --seed 42 --payment x402 -… |
| [실측 조건 · q671-report.md](q671-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;716fe5086901c61e695a9e92286536cc2083f235&#96;다. &#96;git -C… |
| [실행 기록 · q672-report.md](q672-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;716fe5086901c61e695a9e92286536cc2083f235&#96;다. &#96;git -C… |
| [루프백 실행 · q674-report.md](q674-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과와 작업 사본의 &#96;int… |
| [로컬 재현 · q675-report.md](q675-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;와 &#96;integration/r… |
| [작업 기준 · q676-report.md](q676-report.md) | 감사자는 모의 실행 트리가 작업 시작 커밋 &#96;5b03e78718635c438800cd586cceb6ba482e3154&#96;에 고정됐는지, S1&#126;S… |
| [변경 파일 · q677-report.md](q677-report.md) | 제품 코드, &#96;security/properties.md&#96;, 핀, 시험 기대값은 이 브랜치에 없다. |
| [작업 기준 · q678-report.md](q678-report.md) | 변경 파일&#58; |
| [기준과 커밋 · q679-report.md](q679-report.md) | &#96;127.0.0.1&#96;에서 채팅 서버는 19679, 게이트웨이는 19680, 공용 노드는 19681 포트를 사용했다. 신규 임시 묶음의 실제 게… |
| [루프백 실측 · q680-report.md](q680-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [q681-report.md](q681-report.md) | 작업 시작 시점 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;와 &#96;integration/… |
| [변경 전 응답 · q683-report.md](q683-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [실행 결과 · q684-report.md](q684-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [변경 파일 · q685-report.md](q685-report.md) | 런북 두 파일의 커밋은 &#96;81c8496f616b68d06b9cbd214be0c074c78e0b15&#96;이다. 이 보고서는 그 다음 커밋이다. |
| [기준 · q686-report.md](q686-report.md) | 변경 파일은 다음 두 개이다. |
| [변경 커밋 · q687-report.md](q687-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD는 &#96;368ea2e2e16758c0e2a66762a0d75551454ba1f4&#96;다. 작업 기준 &#96;inte… |
| [실제 노드 확인 · q688-report.md](q688-report.md) | 작업 시작 기준은 &#96;integration/r21&#96;의 &#96;8eff37242152a8c18ff04a24dedb82d073753cd0&#96;이다. &#96;f10… |
| [q690-report.md](q690-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;a3620f2b4853bf1e0577512307dc5e5597335ebc&#96;이며 &#96;f10a87… |
| [중단 사유 · q691-report.md](q691-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;a3620f2b4853bf1e0577512307dc5e5597335ebc&#96;이며 &#96;f10a87… |
| [워크플로 항목 비교 · q692-report.md](q692-report.md) | 작업 시작 시 integration/r21은 &#96;a3620f2b4853bf1e0577512307dc5e5597335ebc&#96;였다. 작업 시작 시… |
| [변경 파일 · q693-report.md](q693-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;c81927ba7… |
| [변경 파일 · q694-report.md](q694-report.md) | 코드, 워크플로, 시험, &#96;security/properties.md&#96;, 공식 핀은 그대로다. |
| [변경 파일 · q695-report.md](q695-report.md) | 런북 두 파일의 커밋은 &#96;b7f1cbcc74076f8f0a483a796fc9efdcdb13aeeb&#96;이다. 초안 커밋은 &#96;ede8b4df771d… |
| [q696-report.md](q696-report.md) | 변경 파일 |
| [실행 전후 실측 · q697-report.md](q697-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;a3620f2b4853bf1e0577512307dc5e5597335ebc&#96;였다. &#96;git -… |
| [변경 전 · q698-report.md](q698-report.md) | 시작 시점 &#96;integration/r21&#96;은 &#96;2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e&#96;이다. &#96;f10a873… |
| [루프백 실측 · q699-report.md](q699-report.md) | 기준 &#96;integration/r21&#96;은 &#96;2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e&#96;다. 작업 시작 시 &#96;git… |
| [기준과 커밋 · q700-report.md](q700-report.md) | 두 서버는 응답 본문을 읽고 바이트 수를 계산한다. HTTP 연결과 수신 소켓은 점검이 끝나면 닫힌다. 정상 모드의 Host, 404, 501… |
| [실행 결과 · q701-report.md](q701-report.md) | 작업 시작 기준 &#96;integration/r21&#96;은 &#96;2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e&#96;이다. &#96;git… |
| [점검 방식 · q702-report.md](q702-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;7711c44c2818654315bcb226cf920002f5461f1f&#96;다. &#96;git -C… |
| [실행 결과 · q703-report.md](q703-report.md) | 작업 시작 시점 &#96;integration/r21&#96;은 &#96;7711c44c2818654315bcb226cf920002f5461f1f&#96;이다. &#96;git… |
| [q704-report.md](q704-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;7711c44c2818654315bcb226cf920002f5461f1f&#96;이며 &#96;f10a87… |
| [기준 · q705-report.md](q705-report.md) | 공개 함수가 있는 &#96;sdk/assistant&#95;adapters/&#95;&#95;init&#95;&#95;.py&#96;와 &#96;sdk/examples&#96;는 변경 목록에 없다. |
| [실제 실행 · q706-report.md](q706-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;b725dbc8b5… |
| [기준 · q707-report.md](q707-report.md) | 감사자는 다음을 본다. &#96;--extra&#96;가 없을 때 표준 출력 바이트가 변경 전 기준과 같은지, 추가 행의 기대 코드가 아래 실측과 같은지,… |
| [기준과 기존 구성 · q709-report.md](q709-report.md) | 시드 42로 만든 B3 x402 CLI JSON에 각 거래 배열을 넣었다. 같은 파일을 각각 다시 읽어 일반·녹화 화면을 두 번씩 만들고, 두… |
| [기준 · q710-report.md](q710-report.md) | &#96;wt-r21&#96;의 시작 HEAD와 작업 사본의 &#96;integration/r21&#96; 기준은 모두 &#96;ab565680f127416c1dbcc07b801… |
| [변경 파일 · q713-report.md](q713-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;a4235441e… |
| [변경 파일 · q714-report.md](q714-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;a4235441e… |
| [변경 전 전송과 오류 · q715-report.md](q715-report.md) | 작업 시작 시 &#96;integration/r21&#96; 및 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse H… |
| [기존 명령 · q716-report.md](q716-report.md) | 작업 시작의 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEA… |
| [기준과 기존 기동 흐름 · q717-report.md](q717-report.md) | 작업 시작 때 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [증거 항목 · q718-report.md](q718-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [기준과 기존 동작 · q720-report.md](q720-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;와 &#96;integration/r… |
| [기준 · q721-report.md](q721-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [렌더 입력 계약 · q722-report.md](q722-report.md) | 작업 시작 시 &#96;integration/r21&#96; 및 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse H… |
| [대화 데이터 · q723-report.md](q723-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과는 &#96;6e4bccb7b0… |
| [변경 전 상태 경로 · q724-report.md](q724-report.md) | &#96;web/mesh/static&#96;은 고치지 않는다. 화면 폴링은 이 브리프 범위 밖이다. |
| [환경 변수 조사 · q725-report.md](q725-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD와 &#96;integration/r21&#96; 기준은 모두 &#96;6e4bccb7b0ad8a8d3d319647c96d90… |
| [기준 · q726-report.md](q726-report.md) | 세 서버는 공통 Host 검사기를 쓴다. 기본값은 &#96;localhost,127.0.0.1&#96;이며 이름의 대소문자를 구분하지 않고 포트 접미사는 문… |
| [완료한 검증 · q727-report.md](q727-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [드라이버 형식과 단계 · q728-report.md](q728-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [기준 · q729-report.md](q729-report.md) | 감사자는 다음을 본다. 단계 순서가 &#96;env&#96;, &#96;startup&#96;, &#96;endpoint&#96;, &#96;smoke&#96;인지, 결과 행이 이름과 종료 코드와 P… |
| [사용법 · q730-report.md](q730-report.md) | 작업을 시작할 때 &#96;wt-r21&#96;의 HEAD와 &#96;integration/r21&#96;의 최신 SHA는 모두 &#96;c9b104425034feba49280d… |
| [어댑터 호출 경로 · q731-report.md](q731-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD와 &#96;integration/r21&#96; 기준은 모두 &#96;c9b104425034feba49280dba40ca22… |
| [기존 서버 규칙 · q732-report.md](q732-report.md) | 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;… |
| [기존 DOM · q737-report.md](q737-report.md) | 기준 &#96;wt-int21 HEAD&#96;와 작업 브랜치의 시작점은 &#96;c9b104425034feba49280dba40ca22e459713a04&#96;다. |
| [기존 카드 · q738-report.md](q738-report.md) | 기준 &#96;wt-int21 HEAD&#96;는 &#96;c9b104425034feba49280dba40ca22e459713a04&#96;다. |
| [기존 패널 데이터 · q739-report.md](q739-report.md) | 기준 integration/r21 및 wt-int21 HEAD는 &#96;7d3293953bff22eacae3ba6ec497bd9d284fbef5&#96;다. |
| [현재 동작 · q740-report.md](q740-report.md) | 작업 사본의 부모, 작업 시작 때 받은 &#96;integration/r21&#96;은 &#96;c9b104425034feba49280dba40ca22e459713… |
| [현재 DOM과 그리기 함수 · q741-report.md](q741-report.md) | 기준 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;는 작업 사본을 만든 시점의 &#96;40… |
| [확인한 모듈 결함 · q742-report.md](q742-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [기준 · q743-report.md](q743-report.md) | 감사자는 &#96;--plaza&#96; 생략 시 출력 바이트, 데모 광장 네 행의 기대 코드와 상태 JSON 키 집합, &#96;--json&#96; 반복 바이트, 어긋… |
| [구현 커밋 · q744-report.md](q744-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;4078f67a1e54998236efed2115ad0d5cbf5be468&#96;이었다. &#96;git… |
| [기준 동작 · q745-report.md](q745-report.md) | 기준 커밋은 &#96;efac530&#96;이다. &#96;feat/r21-multihost&#96;에 있던 다른 작업의 변경과 분리하기 위해 &#96;wt-int21&#96;에서 &#96;q… |
| [독립 실행 증거 · q746-report.md](q746-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;wt-r21&#96; HEAD는 모두 &#96;ff2b3fafebaa36f69dcce364a0bf34dc7… |
| [변경 전 모드와 인자 · q748-report.md](q748-report.md) | 작업 시작에 실행한 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;efac530591… |
| [실제 실행 · q751-report.md](q751-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96; 결과와 &#96;integratio… |
| [입력 경로와 관측 결과 · q752-report.md](q752-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [핀 대조 범위 · q753-report.md](q753-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [필드 대응 · q754-report.md](q754-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD와 &#96;integration/r21&#96;은 모두 &#96;b18b59a341ddbc1650a44ccb4014000dc… |
| [실측 · q755-report.md](q755-report.md) | 기준은 재배정 시 확인한 &#96;integration/r21&#96; 8dd0d3390c64545b80f149837003278c94bf0f83이다. 기존… |
| [경로와 입력 검증 · q756-report.md](q756-report.md) | 작업 브랜치는 &#96;q756-harness-api-robustness&#96;다. 동결일은 2026-12-09다. 기준 브랜치 &#96;feat/r21-mult… |
| [실행 경로 · q757-report.md](q757-report.md) | 작업 시작 시 integration/r21은 &#96;c3ca77112b3c73e4a6104cef6a1326e24adbe532&#96;이며 &#96;f10a873&#96;… |
| [꽂기 결과와 제안 · q759-report.md](q759-report.md) | 변경 파일은 &#96;sdk/tests/test&#95;plaza&#95;attach&#95;matrix.py&#96;, &#96;security/properties.md&#96;, &#96;hand… |
| [내보내기 계약 · q760-report.md](q760-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;c3ca77112b3c73e4a6104cef6a1326e24adbe532&#96;이며 &#96;f10a87… |
| [로컬 실행 기록 · q761-report.md](q761-report.md) | 정상 실행 세 번의 종료 코드는 모두 0이고 표준 오류는 모두 0바이트다. 소요 시간은 호출 직전부터 종료 직후까지 단조 시계로 측정했다. |
| [계약 정리 · q764-report.md](q764-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;32f2e53941713… |
| [노드 기동·종료와 오류 응답 · q765-report.md](q765-report.md) | 작업 사본은 &#96;/workspace/kakao-gateway/wt-q765&#96;, 브랜치는 &#96;q765-harness-plaza-fault-injec… |
| [기존 경계 · q766-report.md](q766-report.md) | 변경 파일은 &#96;deploy/plaza&#95;mcp.py&#96;, &#96;deploy/builder&#95;app.py&#96;, &#96;deploy/tests/test&#95;plaza… |
| [기준 · q767-report.md](q767-report.md) | 작업 시작 때 &#96;integration/r21&#96;의 HEAD는 &#96;8dd0d3390c64545b80f149837003278c94bf0f83&#96;이다.… |
| [가이드 대조 · q769-report.md](q769-report.md) | 작업 시작 시 &#96;integration/r21&#96; 기준은 &#96;b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398&#96;이다. &#96;gi… |
| [점검 항목 · q770-report.md](q770-report.md) | 작업 기준 &#96;integration/r21&#96;은 &#96;b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398&#96;이며 &#96;f10a873&#96;… |
| [q771-report.md](q771-report.md) | 변경 파일&#58; |
| [공개 값과 비공개 값 · q772-report.md](q772-report.md) | 작업 시작에 실행한 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;3ed28fa8bf… |
| [호출 규격 조사 · q773-report.md](q773-report.md) | 작업 시작 기준 integration/r21은 &#96;b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398&#96;이다. wt-r21의… |
| [커밋 · q775-report.md](q775-report.md) | 작업 기준 &#96;integration/r21&#96;은 &#96;b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398&#96;이다. 작업 시작 시… |
| [검증과 재현 · q777-report.md](q777-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD 및 &#96;integration/r21&#96; 기준은 &#96;8609b2a90ebee341b8877c6f78043b03… |
| [실행 결과 · q779-report.md](q779-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;wt-r21&#96; HEAD는 모두 &#96;8609b2a90ebee341b8877c6f78043b03d… |
| [기준과 조사 범위 · q784-report.md](q784-report.md) | 통합 시작점은 &#96;8609b2a90ebee341b8877c6f78043b03daa6f761&#96;이다. 이 커밋은 &#96;f10a873&#96;을 포함한다. 작업… |
| [기존 DOM 및 시험 계약 · q785-report.md](q785-report.md) | 기준 &#96;integration/r21&#96;은 &#96;8609b2a90ebee341b8877c6f78043b03daa6f761&#96;이다. &#96;wt-r21&#96; HE… |
| [변경 파일 · q788-report.md](q788-report.md) | 화면 커밋 &#96;9591848fc67d6119c99acdf094ed4d55e802be62&#96;. 이 보고서는 그 다음 커밋이다. 초안 커밋은 &#96;fdf… |
| [기준과 기존 구조 · q789-report.md](q789-report.md) | 캡처는 &#96;handoff/ux-refs/after/q789-mesh-&#42;.png&#96; 9장이다. 지도와 재생 각각의 1440px 다크 대표본에는 &#96;-… |
| [상태 JSON에서 이벤트로 · q790-report.md](q790-report.md) | 실시간 상태는 &#96;steps&#91;&#93;.step/actor/from/to&#96;도 읽는다. 공용 게시판에는 &#96;shared&#95;entries&#96;의 공개 키별로 한… |
| [q791-report.md](q791-report.md) | 동결일은 2026-12-09다. 기준 &#96;integration/r21&#96;은 &#96;344f705a07cebe9f242cffe7235921fc64ec7d… |
| [기준 · q792-report.md](q792-report.md) | M4 &#96;mesh/scenarios/a4&#95;protect.py&#96; 4단계는 비서 B가 주인 A의 &#96;avail-tue-pm&#96; 철회를 요청하면 공용 노… |
| [기준 · q793-report.md](q793-report.md) | 변경 파일&#58; &#96;web/chat/static/harness-composer.js&#96;, &#96;web/chat/static/harness-composer… |
| [검사 범위 · q794-report.md](q794-report.md) | &#96;/home/box/gate-venv-t/bin/python scripts/harness&#95;browser&#95;smoke.py --keyboard&#96;는… |
| [실행 · q796-report.md](q796-report.md) | 변경 파일&#58; &#96;scripts/ui&#95;shots.py&#96;, &#96;gateway/tests/test&#95;ui&#95;shots.py&#96;, &#96;security/prope… |
| [실행 결과 · q798-report.md](q798-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [기준 부하 재현 · q799-report.md](q799-report.md) | 기준 &#96;integration/r21&#96;과 시작 시 &#96;wt-r21&#96; HEAD는 각각 &#96;feeb4d30993de9003de691f2b5d85c64c… |
| [구현과 검증 · q801-report.md](q801-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;feeb4d30993de9003de691f2b5d85c64c5fa78ba&#96;다. &#96;wt-r21… |
| [기준 · q802-report.md](q802-report.md) | &#96;gateway/gateway&#96;는 범위 밖이다. 계약 모듈의 판정 값은 바꾸지 않았다. 제품 코드 diff는 없다. |
| [기준 연출표 · q803-report.md](q803-report.md) | 시작 기준은 integration/r21 &#96;d34efcb&#96;이며 wt-r21 HEAD는 &#96;c828247df06160cf2218b719e3a3b1… |
| [기존 확인 링크 조회 결과 · q804-report.md](q804-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;d34efcbc7891b4668d48bcc4e3bbe8d135e254cf&#96;다. &#96;f10a87… |
| [기준 · q805-report.md](q805-report.md) | &#96;--step N&#96;은 단계 N을 실행하기 전에 멈춘다. &#96;advance&#96;가 확인 없는 연속 단계를 한 번에 실행하므로 요청 2·5·8·11·1… |
| [19단계 실행 기록 · q806-report.md](q806-report.md) | 작업 시작 시 integration/r21과 wt-r21 HEAD는 모두 &#96;711246797726f0bf910ad8354354ee2b41489… |
| [문서 대조표 · q807-report.md](q807-report.md) | 작업 시작 시점의 integration/r21과 wt-r21 HEAD는 모두 &#96;711246797726f0bf910ad8354354ee2b414… |
| [실행 결과 · q808-report.md](q808-report.md) | 작업 시작 당시 integration/r21 및 wt-r21 HEAD는 &#96;711246797726f0bf910ad8354354ee2b414890… |
| [q809-report.md](q809-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;711246797726f0bf910ad8354354ee2b4148900d&#96;이며 &#96;f10a87… |
| [수집과 판정 · q810-report.md](q810-report.md) | 작업 시작 기준 &#96;integration/r21&#96;은 &#96;711246797726f0bf910ad8354354ee2b4148900d&#96;다. &#96;git -… |
| [기준 · q811-report.md](q811-report.md) | 제품 코드 &#96;gateway/gateway&#96;, &#96;mesh/harness&#95;plaza.py&#96;, &#96;web/harness/static/plaza&#95;gam… |
| [기준과 빽빽한 곳 · q812-report.md](q812-report.md) | 위 노드는 &#96;/home/box/gate-venv-t/bin/python -m pytest -q -n 4 -rx &#60;시험 노드&#62;&#96;로 재현하며 기존… |
| [기준 · q813-report.md](q813-report.md) | &#96;scripts/ui&#95;spec&#95;check.py&#96;에는 768 기대값이 없다. 그 파일은 고치지 않았다. &#96;web/harness&#96;, &#96;web/me… |
| [기준 · q814-report.md](q814-report.md) | &#96;gateway/gateway&#96;, &#96;mesh/harness&#95;plaza.py&#96;, &#96;mesh/harness&#95;audit.py&#96;는 고치지 않았다. 서… |
| [자료와 확인 방법 · q816-report.md](q816-report.md) | 시작 기준 integration/r21은 &#96;dba74ed9d3d694996c343c6ce6055492e0eeba97&#96;이다. 시작 시 wt-r2… |
| [기준 · q817-report.md](q817-report.md) | 좁은 화면은 감사 표 안에서 가로로 스크롤한다. 1440px 화면에서는 표의 모든 열이 들어간다. 기본 실행의 공개 해시 55개와 노드 루트… |
| [구현 · q818-report.md](q818-report.md) | 기준 브랜치 integration/r21 작업 시작 HEAD는 &#96;dba74ed9d3d694996c343c6ce6055492e0eeba97&#96;이다… |
| [검토 기록 · q819-report.md](q819-report.md) | &#96;integration/r21&#96; 시작 SHA는 &#96;dba74ed9d3d694996c343c6ce6055492e0eeba97&#96;이다. 착수 시 &#96;w… |
| [변경 파일 · q820-report.md](q820-report.md) | 기준 시각의 &#96;wt-r21&#96; HEAD는 &#96;b915b90001a1106383c1416c79c5e71e00418452&#96;이다. 작업 브랜치 &#96;q82… |
| [기준 · q821-report.md](q821-report.md) | 감사자가 볼 곳&#58; |
| [기준과 커밋 · q822-report.md](q822-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD는 &#96;b915b90001a1106383c1416c79c5e71e00418452&#96;다. &#96;q822-plaza… |
| [원인과 수정 · q823-report.md](q823-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD와 &#96;integration/r21&#96; 기준은 모두 &#96;c3ffc51425d58708e56d152c7a22a7… |
| [수정 전 정적 점검 · q824-report.md](q824-report.md) | 작업 시작 시 integration/r21 및 wt-r21 HEAD는 모두 &#96;c3ffc51425d58708e56d152c7a22a7a9a40d… |
| [기준 실행에서 관찰한 실패 · q826-report.md](q826-report.md) | 작업 시작 시 &#96;wt-r21&#96; HEAD와 &#96;integration/r21&#96;은 모두 &#96;c9193776cdd54fa5c064ff20e6fe76982… |
| [기준과 커밋 · q827-report.md](q827-report.md) | 작업 시작점은 &#96;integration/r21&#96;의 &#96;c9193776cdd54fa5c064ff20e6fe76982ca6dd35&#96;다. &#96;f10a87… |
| [변경 전 390px 문제 · q828-report.md](q828-report.md) | 기존 접근성 스크립트는 채팅의 숨겨진 &#96;#jump-latest&#96; 이름과 제목 순서에서 실패를 보고한다. 두 항목의 HTML은 이번 수정 범위… |
| [공개 상태 계약 결함 · q829-report.md](q829-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;wt-r21&#96; HEAD는 모두 &#96;cf42352905677055b44f25bbf110544fb… |
| [확인 결과 · q830-report.md](q830-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;c9193776cdd54fa5c064ff20e6fe76982ca6dd35&#96;이다. &#96;git -… |
| [q831-report.md](q831-report.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
| [기준 · q832-report.md](q832-report.md) | 변경 파일&#58; |
| [확인 · q833-report.md](q833-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;와 &#96;integration/r… |
| [q835 인수인계 색인 검증 보고서 · q835-report.md](q835-report.md) | 작업 시작 기준 integration/r21은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;다. 작업 시작 시… |
| [검증 결과 · q836-report.md](q836-report.md) | 작업 시작 시 wt-r21 HEAD는 &#96;6aad70ab36a7ceeb437a2fde22f279a98ad0b733&#96;이다. |
| [수정 전 재현 · q837-report.md](q837-report.md) | 작업 시작 기준 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;다. &#96;git -… |
| [목표 · q838-report.md](q838-report.md) | HT&#95;데모영상 팀의 하네스·광장 시연 v2 재녹화 자료와 점검 절차를 모은다. 동결일은 2026-12-09다. |
| [목표 · q839-report.md](q839-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;이다. &#96;git -… |
| [변경 파일 · q840-report.md](q840-report.md) | 작업 보고서의 형식과 참조를 확인하고 batch10 병합 기록을 마무리한다. 하네스 광장 계약은 병합된 SDK, 코어, 감사, API, 정적… |
| [q841 로컬 MCP 퀵스타트 보고서 · q841-local-mcp-quickstart-report.md](q841-local-mcp-quickstart-report.md) | 브랜치 &#96;feat/local-mcp-quickstart&#96;(기준&#58; &#96;feat/r21-multihost&#96;의 b0a93fd). 사용자 컴퓨터(mac… |
| [목표와 확인 계획 · q842-report.md](q842-report.md) | 심사 자리에서 빌더의 하네스 광장 19단계와 감사 기록을 재현한다. 저장소 명령과 옵션을 검증하고 시드 42의 감사 루트를 두 번 비교한다.… |
| [수정 근거 · q843-report.md](q843-report.md) | 기준은 작업 시작 시점의 integration/r21 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;다. wt-r… |
| [기준 · q844-report.md](q844-report.md) | 변경 파일&#58; |
| [재현 · q845-report.md](q845-report.md) | 동결일은 2026-12-09다. 심사용 시연 v2 장면 15의 3&#58;55.8에서 보고된 견적 카드 표시를 수정했다. |
| [기준과 커밋 · q846-report.md](q846-report.md) | 기준의 &#96;scripts/plaza&#95;record.py&#96;와 &#96;handoff/plaza-live-ai.md&#96;, &#96;wt-r21/handoff/ht-d… |
| [원인과 수정 · q847-report.md](q847-report.md) | 작업 시작 시 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;0e4c0f281d850… |
| [목표 · q849-report.md](q849-report.md) | 확인 카드 화면에서 &#96;not&#95;your&#95;confirmation&#96; 안내 배너가 확인 카드와 같은 시야에 있다. 그 화면의 확인 단추는 인라인 확인… |
| [수정 전 재현 · q850-report.md](q850-report.md) | 작업 시작 기준 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;다. &#96;wt-r2… |
| [기준 · q851-report.md](q851-report.md) | 시드 42로 실제 &#96;RunStore&#96;와 &#96;handle&#96;을 통해 세 주인의 어댑터를 꽂고 19단계를 완료했다. 감사 체인 검증은 통과했고 교차… |
| [기준 · q852-report.md](q852-report.md) | &#96;web/harness/static/harness.js&#96;, &#96;web/harness/static/guide.js&#96;, &#96;web/harness/st… |
| [표시와 시험 · q853-report.md](q853-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;였고, &#96;wt-r2… |
| [기준 · q854-report.md](q854-report.md) | 단계 줄의 DOM 순서는 코드 다음 한국어다. &#96;harness.js&#96;는 그대로 두고 CSS &#96;order&#96;로 한국어를 앞에 둔다. 측정값은 다크… |
| [기준 · q855-report.md](q855-report.md) | 작업 시작 시 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;이며 &#96;f10a87… |
| [목표 · q856-report.md](q856-report.md) | 작업 브랜치 &#96;q856-plaza-avatar-style-fit&#96;의 기준은 &#96;integration/r21&#96; &#96;66c7e54a4c80e57707… |
| [기준 · q857-report.md](q857-report.md) | &#96;web/harness/static/guide.js&#96;, &#96;audit&#95;view.js&#96;, &#96;reasons.js&#96;, &#96;plaza&#95;game.css&#96;,… |
| [기준 · q858-report.md](q858-report.md) | q852, q854, q855 파일(&#96;api.py&#96;, &#96;plaza&#95;game.js&#96;, &#96;reasons.js&#96;, &#96;harness.css&#96;, &#96;ha… |
| [목표 · q859-report.md](q859-report.md) | 유지 파일은 &#96;web/harness/static/harness.css&#96;, &#96;web/harness/static/harness-tokens.css… |
| [기준 · q860-report.md](q860-report.md) | 시드 42, 주인 세 명, 어댑터 openai·anthropic·mcp로 &#96;/plaza/&#96;에서 꽂기와 실행·확인을 눌러 단계 16 배지가 &#96;✓… |
| [기준 · q861-report.md](q861-report.md) | 변경 파일&#58; |
| [기준 · q862-report.md](q862-report.md) | 변경 파일&#58; |
| [변경 파일 · q863-report.md](q863-report.md) | 감사자가 볼 지점&#58; |
| [원인 · q864-report.md](q864-report.md) | 작업 기준은 시작 당시 &#96;integration/r21&#96;의 &#96;66c7e54a4c80e57707c178f7e061e537c75725c4&#96;다. &#96;g… |
| [목표 · q865-report.md](q865-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [기준 · q866-report.md](q866-report.md) | 감사자가 볼 지점&#58; 단계 번호는 공개 &#96;GET /plaza/api/presentation&#96;의 &#96;audit&#95;steps&#96;에 있는 값만 쓴다. 없는… |
| [기준 · q868-report.md](q868-report.md) | 감사자가 볼 지점&#58; 제안 감사 체인의 &#96;reason&#95;code&#96;는 &#96;live&#95;ai&#95;unavailable&#96;로 유지된다. &#96;http&#95;503&#96;과 &#96;t… |
| [목표 · q869-report.md](q869-report.md) | 감사자가 볼 지점&#58; 옆으로 둔 배치에서 &#96;#shared-memory&#96;의 보이는 높이가 첫 &#96;.memory-card&#96;의 전체 높이를 담는지. 스… |
| [목표 · q870-report.md](q870-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [목표 · q871-report.md](q871-report.md) | 감사자가 볼 지점&#58; 견적 카드의 금액 &#96;30,000 KRW&#96;, 받는 곳 &#96;mock-merchant-01&#96;, 배지 &#96;✓ 허용&#96;의 겹침 면적이 0… |
| [기준 설치 · q872-report.md](q872-report.md) | cbbe750a GitHub 게이트는 성공했다. 게이트는 Linux CPython 3.13.18에서 조용한 설치 옵션을 사용했고 패키지별 버전… |
| [목표 · q873-report.md](q873-report.md) | DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#plaza-game&#96;,… |
| [목표 · q874-report.md](q874-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [목표 · q875-report.md](q875-report.md) | 감사자가 볼 지점&#58; 시드 42, 단계 9/19, 주인 C 확인 대기, 확인 배너가 열린 화면에서 &#96;#statusbar&#96;와 확인 단추, 확인 카… |
| [목표 · q876-report.md](q876-report.md) | DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#plaza-game&#96;,… |
| [목표 · q877-report.md](q877-report.md) | 감사자가 볼 지점&#58; 390×844 다크·라이트에서 &#96;.av-table-wrap&#96;의 &#96;scrollWidth&#96;가 &#96;clientWidth&#96;와 같은지… |
| [목표 · q878-report.md](q878-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부, ℹ 준비, ℹ 막힘, ℹ 마침), 주인… |
| [목표 · q879-report.md](q879-report.md) | 감사자가 볼 지점&#58; 제품 코드는 그대로다. &#96;plaza&#95;game.css&#96;, &#96;plaza&#95;game.js&#96;, &#96;plaza&#95;layout.css&#96;,… |
| [목표 · q880-report.md](q880-report.md) | 감사자가 볼 지점&#58; 시드 42에서 주인 A·B 확인 뒤 &#96;다른 주인이 대신 확인 시도&#96;를 누른 확인 카드의 안내 문구 글자 상자는 카드 테두리… |
| [목표 · q881-report.md](q881-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [목표 · q882-report.md](q882-report.md) | 감사자가 볼 지점&#58; 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#plaza-game&#96;, &#96;wind… |
| [목표 · q883-report.md](q883-report.md) | 감사자가 볼 지점&#58; 안내 문구와 &#96;안내 끄기&#96; 단추의 겹침 면적은 0이고, 둘 다 &#96;#guide&#96; 안에 있다. 390에서 문구는 줄바꿈된다.… |
| [목표 · q884-report.md](q884-report.md) | 감사자가 볼 지점&#58; 시드 42 주인 C 확인 대기와 &#96;다른 주인이 대신 확인 시도&#96; 뒤, 390×844에서 확인 단추 네 개가 두 줄로 카드… |
| [목표 · q885-report.md](q885-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [목표 · q886-report.md](q886-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [기준 실행 · q887-report.md](q887-report.md) | 목표는 B3 x402 요약 카드와 흐름 문구에 동일한 기록 값을 표시하는 것이다. 기록에 값이 없을 때의 표시, Host 검증, 허용 네트워크… |
| [2명 축소 절의 칸 · q888-report.md](q888-report.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 출력은 &#96;d78451020… |
| [목표 · q889-report.md](q889-report.md) | q889는 &#96;README.md&#96; 7행과 &#96;mesh/README.md&#96; 46행을 재현 스크립트, 토큰 형식, 등록 &#96;RULE&#95;ID&#96;와 맞추고,… |
| [변경 전 실측 · q890-report.md](q890-report.md) | v1과 mock&#58;test 조합의 거부 결과를 시연 화면과 문서와 시험에서 일치시킨다. |
| [목표 · q893-report.md](q893-report.md) | 감사자가 볼 지점&#58; DOM id, data 속성, 판정 배지 문구(✓ 허용, ⏳ 확인 대기, ✕ 거부), 주인 표기(주인 A/B/C), &#96;#p… |
| [목표 · q894-report.md](q894-report.md) | 감사자가 볼 지점&#58; 1440×810, 1440×900, 1920×1080, 390×844의 다크와 라이트에서 &#96;declassify.reques… |
| [목표 · q895-report.md](q895-report.md) | 감사자가 볼 지점&#58; 1440×810과 1920×1080의 다크와 라이트에서 &#96;#audit&#96;로 이동한 직후 표 머리글과 첫 행이 &#96;#guide&#96;… |
| [목표 · q896-report.md](q896-report.md) | 감사자가 볼 지점&#58; 끝난 실행의 첫 그리기만 마지막 프레임으로 건너뛴다. &#96;done&#96;이 거짓이면 기존처럼 1단계부터 연출한다. &#96;?freeze… |
| [근거 없음 분류 · q897-report.md](q897-report.md) | 목표는 심사자가 시나리오 표의 각 주장을 실행 근거와 시험으로 확인할 수 있게 하는 것이다. 감사자는 분류표의 원래 주장, 실제 출력과 수정… |
| [기준 · q898-report.md](q898-report.md) | 브랜치는 &#96;q898-mesh-readme-evidence&#96;다. 작업 시작 때의 &#96;integration/r21&#96;은 &#96;66c7e54a4c80e57… |
| [목표 · q899-report.md](q899-report.md) | 감사자가 볼 지점&#58; 완료 기록 검사만 수취인 형식 표를 본다. &#96;ALLOWED&#95;RECORDING&#95;NETWORKS&#96;는 &#96;mock&#58;test&#96;, &#96;… |
| [목표 · q900-report.md](q900-report.md) | 감사자가 볼 곳&#58; |
| [목표 · q901-report.md](q901-report.md) | 감사자가 볼 지점&#58; 새 장면 행의 명령, 화면 값, 루트 접두가 시드 42 실행과 같은지. 본편 초 합 300이 유지되는지. 기존 장면 행의… |
| [목표 · q902-report.md](q902-report.md) | 감사자가 볼 지점&#58; 네 문서가 현재 판정으로 인용하는 거부 문장이 &#96;scenario&#95;b3&#95;copurchase.py&#96;의 v1·&#96;mock&#58;test… |
| [목표 · q903-report.md](q903-report.md) | 감사자가 볼 곳&#58; |
| [목표 · q904-report.md](q904-report.md) | 감사자가 볼 지점&#58; 1440×810, 1440×900, 1920×1080, 390×844의 다크와 라이트에서 &#96;declassify.reques… |
| [목표 · q906-report.md](q906-report.md) | 감사자가 볼 지점&#58; 시드 42 감사 화면에서 해시 &#96;c46b063c&#96;, 사유 &#96;ok&#96;, 동작 &#96;private.write&#96; 행의 보기 단추를 누… |
| [러너 exit=143·137 되돌림 개선안 (q626, 적용하지 않음) · queue-runner-143-proposal.md](queue-runner-143-proposal.md) | 대상&#58; &#96;/workspace/kakao-gateway/handoff/queue/runner5.sh&#96; (저장소 밖 파일, 작성 시점 sha256… |
| [R22 배치1 통합 보고 · r22-batch1-report.md](r22-batch1-report.md) | q472-mcp-expected-version(9748572), q472-rules-registry, q473-a1-mcp-declass-to… |
| [r22 10차 통합 보고서 · r22-batch10-report.md](r22-batch10-report.md) | 작성&#58; 2026-12-04 KST. 동결은 2026-12-09다. 보안 검증 요청서는 발송하지 않았고 경로는 &#96;handoff/security-… |
| [R22 배치2 통합 보고 · r22-batch2-report.md](r22-batch2-report.md) | 기준&#58; integration/r21 769dc9e. 그 CI는 gate 47123643035 success, LIVE-P23 471236430… |
| [R22 배치3 통합 보고 · r22-batch3-report.md](r22-batch3-report.md) | 기준&#58; integration/r21 716bcf8. 통합 팁 38fd1df(이 보고서 커밋 이전). feat/r21-multihost와 같은… |
| [R22 배치4 통합 보고 · r22-batch4-report.md](r22-batch4-report.md) | 기준&#58; integration/r21 89f9662(배치3 끝). feat/r21-multihost와 같은 커밋으로 push한다. 1차 push… |
| [R22 배치5 통합 보고 · r22-batch5-report.md](r22-batch5-report.md) | 기준&#58; integration/r21 c14071c(배치4b push). 통합 팁 919c868(q558 병합 포함, 이 보고서 커밋 직전).… |
| [R22 배치6 통합 보고 · r22-batch6-report.md](r22-batch6-report.md) | 기준&#58; integration/r21 96d01be(배치5 CI 수정 push, gate와 LIVE-P23 success). 통합 팁 6b38f… |
| [R22 배치7 통합 보고 · r22-batch7-report.md](r22-batch7-report.md) | 기준&#58; integration/r21 6134e95(배치6 CI 수정 push, 전부 success). 통합 팁 1e67bd7(이 보고서 커밋… |
| [R22 배치8 통합 보고 · r22-batch8-report.md](r22-batch8-report.md) | 기준&#58; integration/r21 7bb146b(배치7 push). 통합 팁 b2f8c56(이 보고서 커밋 직전). |
| [r22 배치 9 통합 보고 (복구 작업) · r22-batch9-report.md](r22-batch9-report.md) | 작성&#58; 2026-12-04 (Asia/Seoul). 기준 이전 팁 07ce750. |
| [r22 에이전트 메시징 설계 · r22-messaging-design.md](r22-messaging-design.md) | 기준&#58; &#96;feat/r21-multihost&#96; e9bd3353. mesh 게이트웨이 노드(&#96;mesh/gateway&#95;node.py&#96;)에 비서 간… |
| [r22 에이전트 메시징 최종 보고 · r22-messaging-report.md](r22-messaging-report.md) | 브랜치 &#96;feat/r22-messaging&#96;, 기준 &#96;feat/r21-multihost&#96; e9bd3353(PR #8 병합 커밋). 설계는 &#96;h… |
| [보고서 r22-msg-cli · r22-msg-cli-report.md](r22-msg-cli-report.md) | r22-msg-srv 87db433e를 병합한 상태에서 실행했다. |
| [r22-msg-docs 보고서 · r22-msg-docs-report.md](r22-msg-docs-report.md) | 이 보고서의 결과 절은 위 커밋 다음에 커밋한다. |
| [메시지 서버 작업 보고서 · r22-msg-srv-report.md](r22-msg-srv-report.md) | &#91;x&#93; HTTP 계약을 확인하고 메시지 순수 함수를 구현했다. |
| [r23-w5 게이트 실패 정리 · r23-w5-gate-report.md](r23-w5-gate-report.md) | 기준 커밋은 &#96;5af6c08d&#96;이고 gateway 트리는 &#96;2ede608b&#96;다. |
| [r23-w6 리뷰 발견 처리 보고서 · r23-w6-review-report.md](r23-w6-review-report.md) | &#96;.dockerignore&#96;, &#96;deploy/Dockerfile.dockerignore&#96;, &#96;deploy/BUILDER.md&#96;, &#96;deploy… |
| [원문 확인 · r24-a-text-worker.md](r24-a-text-worker.md) | 진행 상태&#58; 작업 완료, 전체 테스트 169개 통과·통합 조정 대상 3개 실패 |
| [R24 작업 B 인계 · r24-b-guard-worker.md](r24-b-guard-worker.md) | 진행 상태&#58; 작업 B 완료, 이미지 COPY 항목 통합 대기 |
| [q646 리허설 명령 재실행 · rehearsal-rerun-1204.md](rehearsal-rerun-1204.md) | 기준 HEAD는 &#96;7a08aa94b8f88f976ec0d2ae660dfe798beabb82&#96;이다. 실행일은 2026-12-04이다. 인터프리터… |
| [새 복제본에서 M1&#126;M8·B3 재현 · repro-clean-r22.md](repro-clean-r22.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD&#96;는 &#96;ad92f5a8078… |
| [실행 경로 · roots-load-flake.md](roots-load-flake.md) | &#96;gateway/tests/test&#95;scenario&#95;roots&#95;env&#95;independence.py&#96;는 시드 42로 16개 런과 네 환경 조합을… |
| [시나리오 실행 시간 · scenario-timing-matrix.md](scenario-timing-matrix.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;의 결과는 &#96;5b03e7871… |
| [SDK 재시도와 시간 제한 · sdk-retry-policy.md](sdk-retry-policy.md) | OpenAI, Anthropic, Gemini 어댑터를 만들 때 &#96;timeout&#96;과 &#96;retries&#96;를 키워드 인자로 전달한다. 기존 세션과… |
| [q826 pytest 실행 시간 · slow-tests-report.md](slow-tests-report.md) | 기준은 &#96;integration/r21&#96;의 &#96;c9193776cdd54fa5c064ff20e6fe76982ca6dd35&#96;다. &#96;gateway/te… |
| [r22 문체 점검 목록 · style-scan-r22.md](style-scan-r22.md) | 기준 커밋은 &#96;feat/r21-multihost&#96;의 &#96;ef4a43ba79f8875323cd45d385abee67abf27aa8&#96;이다. 이 커밋… |
| [워크스루 분류 재확인 (2026-12-04) · walkthrough-triage-recheck-1204.md](walkthrough-triage-recheck-1204.md) | 작업 시작 때 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD&#96;는 &#96;1f60570a0a663… |
| [워크스루 어긋남 처리 현황 · walkthrough-triage-status.md](walkthrough-triage-status.md) | 기준은 &#96;integration/r21&#96;과 &#96;feat/r21-multihost&#96;의 &#96;a446cfd06874b270bad229b4073913faa… |
| [xfail 목록 · xfail-inventory.md](xfail-inventory.md) | 작업 시작 시 &#96;integration/r21&#96;과 &#96;git -C /workspace/kakao-gateway/wt-r21 rev-parse HE… |
