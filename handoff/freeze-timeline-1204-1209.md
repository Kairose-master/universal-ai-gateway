# 2026-12-04~2026-12-09 동결 일정표 출처: `plan.md:39`, `handoff/freeze-checklist-1209.md:1`

동결일은 2026-12-09이다. 속성 ID는 (속성 ID 없음)이다. 날짜가 적힌 줄은 `rg -n '12/[4-9]|2026-12-0[4-9]'`로 골랐다. 출처: `handoff/freeze-checklist-1209.md:3`

## 12/4 출처: `plan.md:429`

### 결정 출처: `plan.md:419`

- 12/4 가이드를 읽기 전에는 엔드포인트 형식을 확정하지 않는다. 그날 A/B/C 중 하나를 고르고 일정만 그에 맞춘다. 출처: `plan.md:419`
- 12/4(금) 할 일은 가이드 정독(배포 형식, 외부 MCP/DB/컨테이너, 토큰 한도, 기획서 양식·설명회), A/B/C 결정, 최소 스모크 배포 시도이다. 완료 기준은 배포 방식 문서화와 엔드포인트 발급이다. 담당은 개발총괄, 기획서이다. 출처: `plan.md:429`
- 빌더 플랫폼 오픈은 2026-12-04(금) 예정이고, 오픈 시각은 공지사항으로 안내한다. 출처: `plan.md:39`
- 빌더는 12/4(금) 오픈 예정이다. 이용 방법과 개발·배포 기술 가이드는 빌더 오픈에 맞춰 전용 페이지에 올린다. 출처: `plan.md:93`
- 엔드포인트 URL 형식, 인증 방식, 외부 MCP 연결 허용 범위, 컨테이너 배포 가능 여부는 12/4 가이드 전에는 확정할 수 없다. 일정은 A/B/C 분기로 대응한다. 출처: `plan.md:102`
- 12/4 당일 대응은 가이드 정독과 스모크 배포이다. 출처: `plan.md:488`
- 빌더 연동·배포의 담당은 Kakao_개발총괄이고, 의존에 12/4 가이드가 있다. 출처: `plan.md:451`
- mesh 12/4 목표는 빌더 가이드 반영(r20), q450·q451 검토, q452 공격 시험(grok)이다. 출처: `mesh/DESIGN.md:167`
- q450의 CLI는 claude, q451의 CLI는 codex, q452의 CLI는 grok이다. 출처: `mesh/DESIGN.md:175`, `mesh/DESIGN.md:176`, `mesh/DESIGN.md:177`
- qa 테스트 계획의 담당은 Kakao_QA·데모이다. 출처: `qa/test-plan.md:4`
- qa 일정표의 빌더 가이드 칸은 2026-12-04이다. 가이드를 읽기 전에는 배포 경로 형식을 확정하지 않는다. A/B/C는 plan 7.2이다. 출처: `qa/test-plan.md:39`
- 12/4에 가이드를 읽고 A/B/C를 고른다. C안이면 5.8절이다. 출처: `qa/test-plan.md:149`
- 배포 문서는 12/4 개발·배포 가이드를 확인한 뒤 plan 7.2의 A/B/C 중 하나를 선택한다고 적는다. 출처: `gateway/docs/deploy.md:41`
- x402 축소 판단의 시각은 2026-12-06 저녁이다. 출처: `handoff/freeze-checklist-1209.md:47`
- M9 주인 2명 대체안의 시각은 2026-12-07 24:00 (Asia/Seoul)이다. 출처: `handoff/freeze-checklist-1209.md:48`

### 녹화·재녹화 출처: `qa/video-storyboard.md:291`

- 스토리보드의 담당은 Kakao_QA·데모이다. 출처: `qa/video-storyboard.md:6`
- 12/4 빌더 가이드에서 Claude Code CLI를 배포 엔드포인트에 붙이는 형식과 C안 여부를 본다. C안이어도 `steps_*`는 `/demo/run` 출력을 그대로 쓴다. 출처: `qa/video-storyboard.md:291`
- C04의 배포 URL·빌더 쪽 연결 형식은 12/4 가이드 후 같은 클라이언트로 바꿔 찍을 수 있다. 출처: `qa/video-storyboard.md:138`
- 빌더 C안의 장면 축소는 12/4 가이드 후 편집으로 대응할 수 있다. 확정 출력은 10회 재현 통과 후 받는다. 출처: `qa/video-storyboard.md:265`
- 재녹화 준비 시트의 날짜 줄은 동결 2026-12-09이다. 출처: `handoff/rerecord-readiness-0911.md:3`
- 녹화 순서표의 날짜 줄은 2026-12-07 24:00 KST 주인 2명 축소 제목이다. 출처: `handoff/memory-split/recording-order-r22-final.md:127`
- 녹화 순서표 제목은 12월 10일 녹화 순서표 최종본이다. 출처: `handoff/memory-split/recording-order-r22-final.md:1`

### 문서 출처: `docs/builder.md:139`

- `docs/builder.md`의 12/4 확인 항목은 엔드포인트 형식, 배포 경로, 인증과 접근 정보, MCP 이름과 도구 메타데이터, 요청 제한과 세션, 제출 뒤 운영이다. 출처: `docs/builder.md:139`, `docs/builder.md:143`, `docs/builder.md:144`, `docs/builder.md:145`, `docs/builder.md:146`, `docs/builder.md:147`, `docs/builder.md:148`
- 12/4 표의 빌더 사양은 확인 대기 중이다. 출처: `docs/builder.md:173`
- 공개 호스트 이름, 인증 방식, 포트·바인드 주소 값은 12/4 가이드를 확인한 뒤 정한다. 출처: `deploy/BUILDER.md:9`
- 배포 문서의 12/4 빌더 오픈 후 확인은 프로토콜, 허용 범위와 A/B/C, 인증, MCP 이름 규칙, 요청 제한, 12/21까지 유지 방법이다. 출처: `gateway/docs/deploy.md:49`, `gateway/docs/deploy.md:51`, `gateway/docs/deploy.md:52`, `gateway/docs/deploy.md:53`, `gateway/docs/deploy.md:54`, `gateway/docs/deploy.md:55`, `gateway/docs/deploy.md:56`
- 기획서 목차의 확인 시각은 2026-12-04 02:19:08 Asia/Seoul이다. 출처: `proposal/00_toc.md:5`
- 기획서에 적는 수치의 최종 고정은 12/4 빌더 배포 뒤다. 출처: `proposal/00_toc.md:122`
- 빌더 운영 엔드포인트 URL과 배포 형식(A/B/C, 12/4 가이드)은 비우거나 미정으로 둔다. 출처: `proposal/00_toc.md:158`
- 전용 페이지 공지를 12/4 이전에도 확인한다. 출처: `proposal/00_toc.md:159`
- 구현 상태 표의 열 이름은 2026-12-04 상태이다. 출처: `proposal/02_impl_status.md:11`
- 빌더 배포 인스턴스의 기동 값은 12/4 가이드 뒤에 정한다. 출처: `proposal/02_impl_status.md:117`
- 빌더 엔드포인트·형식 A/B/C와 심사용 경로 설정은 12/4 이후이다. 출처: `proposal/02_impl_status.md:157`
- 외부 연결 방식은 12/4 빌더 가이드 확인 후 결정한다. 출처: `proposal/02_impl_status.md:159`, `proposal/02_impl_status.md:236`
- 스토리보드 파일은 이 작업에서 수정하지 않았다 (기록 시점 값, 2026-12-04). 출처: `proposal/02_impl_status.md:284`
- 근거 표시 우선순위 표의 근거 경로는 2026-12-04에 `test -e`로 확인했고, 경로는 모두 있었다. 출처: `handoff/proposal-marks-priority.md:63`
- 우선순위 14행의 표시에 (기록 시점 값, 2026-12-04)가 있다. 출처: `handoff/proposal-marks-priority.md:82`
- 공식 일정 자료에 12/4 빌더 배포 뒤 최종 고정이 적혀 있다. 출처: `handoff/proposal-marks-priority.md:119`
- 토큰 한도는 12/4 공지에서 확인한다. 출처: `plan.md:495`
- MCP 연결 방식은 12/4 가이드 후 확정한다. 출처: `plan.md:539`
- 12/3 밤 버퍼는 테스트가 덜 끝나면 12/4 오전에 로컬 테스트를 우선하고, 빌더 가이드 정독은 오픈 직후 최우선으로 둔다. 출처: `plan.md:415`

### 게이트 출처: `handoff/freeze-checklist-1209.md:1`

- `handoff/freeze-checklist-1209.md`의 제목 날짜는 2026-12-09이다. 출처: `handoff/freeze-checklist-1209.md:1`
- `docs/freeze-checklist.md`는 2026-12-04에 명령 표를 실행했다고 적는다. 출처: `docs/freeze-checklist.md:3`
- 그 표 13행의 재녹화 명령 기록 시각은 2026-12-04 03:17:37 KST이다. 명령은 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord`이다. 출처: `docs/freeze-checklist.md:26`
- 공식 10회 재현 명령은 `scripts/repro_10x.sh`이다. 같은 줄은 12/4 이후의 동등 경로를 적는다. 출처: `qa/test-plan.md:26`
- 요청서 302행부터 305행은 2026-12-04 03:38대의 roots, M9, P23, `DONE OVERALL=PASS` 로그이다. 출처: `handoff/security-audit-r22-request.md:302`, `handoff/security-audit-r22-request.md:303`, `handoff/security-audit-r22-request.md:304`, `handoff/security-audit-r22-request.md:305`

### 보안 검증 요청서 출처: `handoff/security-audit-r22-request.md:3`

- 보안 검증 요청서 경로는 `handoff/security-audit-r22-request.md`이다. 제목의 날짜는 12/7이다. 출처: `handoff/security-audit-r22-request.md:3`, `handoff/freeze-checklist-1209.md:49`

## 12/5 출처: `plan.md:430`

### 결정 출처: `plan.md:430`

- 12/5(토) 할 일은 빌더에 최소 버전 배포, MCP 어댑터 연결, S1을 엔드포인트에서 실행하는 일이다. 완료 기준은 엔드포인트에서 S1 `/demo/run` 또는 동등 경로 통과이다. 담당은 개발총괄, QA이다. 출처: `plan.md:430`
- qa 일정표의 배포 재현은 2026-12-05부터이다. 배포 URL은 12/4 이후 확정이다. 출처: `qa/test-plan.md:40`
- 12/5부터 같은 `scenario`/`seed`/IR 해시로 배포 URL을 친다. 로컬 `verdict_hash`·`audit_root`와 배포본이 같아야 한다. 출처: `qa/test-plan.md:150`
- 12/5 이후는 총괄이 올려 둔 엔드포인트를 재현만 한다. 출처: `qa/test-plan.md:159`
- Kakao_QA·데모 지시의 재현은 12/5부터 배포 엔드포인트이다. 출처: `plan.md:472`, `plan.md:474`
- mesh 12/5 목표는 q453 채팅 화면 연결(ui-visibility 병합 뒤)과 M1 재현 게이트이다. 출처: `mesh/DESIGN.md:168`
- q453의 CLI는 codex이다. 출처: `mesh/DESIGN.md:178`
- x402 축소 판단의 시각은 12/6 저녁이다. 출처: `handoff/x402-reduction-options-1206.md:3`, `handoff/x402-status-1206.md:3`
- M9 주인 2명 대체안의 시각은 2026-12-07 24:00 KST이다. 출처: `mesh/README.md:177`

### 녹화·재녹화 출처: `handoff/memory-split/recording-order-r22-final.md:127`

- 녹화 순서표의 날짜 줄은 2026-12-07 24:00 KST 주인 2명 축소 제목이다. 출처: `handoff/memory-split/recording-order-r22-final.md:127`
- 재녹화 준비 시트의 날짜 줄은 동결 2026-12-09이다. 출처: `handoff/rerecord-readiness-0911.md:3`
- 녹화 순서표 제목은 12월 10일 녹화 순서표 최종본이다. 출처: `handoff/memory-split/recording-order-r22-final.md:1`

### 문서 출처: `handoff/proposal-marks-priority.md:3`

- 기획서 근거 표시 우선순위의 동결일은 2026-12-09이다. 출처: `handoff/proposal-marks-priority.md:3`
- 빌더 확인 절의 날짜는 12/4이다. 출처: `docs/builder.md:139`, `gateway/docs/deploy.md:49`
- 빌더 배포 엔드포인트 점검 절차의 동결일은 2026-12-09이다. 출처: `docs/builder-endpoint-runbook.md:3`

### 게이트 출처: `mesh/DESIGN.md:168`

- 12/5의 게이트 이름은 M1 재현 게이트이다. 출처: `mesh/DESIGN.md:168`
- 엔드포인트가 준비되기 전에는 실행하지 않는다. 12/5 이후에는 배포 URL로 같은 스크립트를 돌린다. 출처: `qa/test-plan.md:397`
- `handoff/freeze-checklist-1209.md`의 명령 목록이 속한 제목 날짜는 2026-12-09이다. 출처: `handoff/freeze-checklist-1209.md:1`
- S1 통과가 12/5의 완료 기준이다. 출처: `plan.md:430`

### 보안 검증 요청서 출처: `handoff/security-audit-r22-request.md:3`

- 보안 검증 요청서 경로는 `handoff/security-audit-r22-request.md`이다. 제목의 날짜는 12/7이다. 출처: `handoff/security-audit-r22-request.md:3`, `handoff/freeze-checklist-1209.md:49`

## 12/6 출처: `plan.md:431`

### 결정 출처: `handoff/freeze-checklist-1209.md:47`

- 2026-12-06 저녁의 기록은 x402 축소 판단이다. 배치6은 이 시각의 판단과 12/7 24:00 M9 축소를 한 줄에 적고, q565 핀과 q583 값 반영, 판단 시트 q580을 가리킨다. 배치8은 12/6 저녁 x402 판단의 상태표를 q597로 적는다. 출처: `handoff/freeze-checklist-1209.md:47`
- `x402-reduction-options-1206.md` 3행은 `12/6 저녁 판단의 입력이다. 결정은 적지 않는다.`라고 적는다. 구성요소 상태는 `x402-status-1206.md`(q597)에 있다. 출처: `handoff/x402-reduction-options-1206.md:3`
- `x402-status-1206.md` 3행은 12/6 저녁 판단의 입력이라고 적는다. 출처: `handoff/x402-status-1206.md:3`
- 판단 시트의 12/6 항목은 x402 완료 범위와 x402 화면 네트워크이다. 출처: `handoff/m9-fallback-decision.md:3`
- 12/6 저녁 x402 축소 판단과 12/7 24:00 M9 축소의 기록은 q565 핀은 준비됨, 값 반영은 q583, 판단 시트는 q580이다. 출처: `handoff/r22-batch6-report.md:42`
- 12/6 저녁 x402 판단은 상태표 q597, 12/7 24:00 M9 축소 시트 q589이다. 출처: `handoff/r22-batch8-report.md:33`
- x402 축소 결정 시각은 12/6 저녁이고, 입력은 `x402-status-1206.md`, `x402-reduction-options-1206.md`이다. 출처: `handoff/r22-batch9-report.md:50`
- 12/6(일) 할 일은 S2 격리·철회를 배포본에 반영하는 일이다. 완료 기준은 엔드포인트에서 S2 통과이다. 담당은 개발총괄, 보안검증, QA이다. 출처: `plan.md:431`
- mesh 12/6–7 목표는 다른 머신(클라우드 VM 2대)에서 같은 명령을 확인하는 일이다. 계정·VM 사용은 사용자 확인 뒤이다. 출처: `mesh/DESIGN.md:169`

### 녹화·재녹화 출처: `handoff/x402-reduction-options-1206.md:3`

- 12/6 저녁 입력의 선택지 A에서 녹화 순서 변화는 없음이다. 출처: `handoff/x402-reduction-options-1206.md:3`, `handoff/x402-reduction-options-1206.md:29`, `handoff/x402-reduction-options-1206.md:37`
- 선택지 B에서 녹화 순서 변화는 없음이다. 출처: `handoff/x402-reduction-options-1206.md:41`, `handoff/x402-reduction-options-1206.md:52`
- 선택지 C에서 녹화 순서 변화는 `recording-order-r22-final.md` 25·26행이 빠지고 27행 판정 문장에서 B3 x402 루트가 빠지는 것이다. 출처: `handoff/x402-reduction-options-1206.md:57`, `handoff/x402-reduction-options-1206.md:60`, `handoff/x402-reduction-options-1206.md:65`
- 재녹화 준비 시트의 날짜 줄은 동결 2026-12-09이다. 출처: `handoff/rerecord-readiness-0911.md:3`
- 녹화 순서표의 날짜 줄은 2026-12-07 24:00 KST 주인 2명 축소 제목이다. 출처: `handoff/memory-split/recording-order-r22-final.md:127`

### 문서 출처: `handoff/m9-fallback-decision.md:3`

- 12/6에 해당하는 문서 항목은 판단 시트의 x402 완료 범위와 x402 화면 네트워크이다. 출처: `handoff/m9-fallback-decision.md:3`
- 기획서 근거 표시 우선순위의 동결일은 2026-12-09이다. 출처: `handoff/proposal-marks-priority.md:3`
- 빌더 문서의 확인 날짜로 적힌 줄은 12/4이다. 출처: `docs/builder.md:139`, `deploy/BUILDER.md:9`, `gateway/docs/deploy.md:49`

### 게이트 출처: `plan.md:431`

- 12/6의 완료 기준은 엔드포인트에서 S2 통과이다. 출처: `plan.md:431`
- `handoff/freeze-checklist-1209.md`의 명령 목록이 속한 제목 날짜는 2026-12-09이다. 출처: `handoff/freeze-checklist-1209.md:1`

### 보안 검증 요청서 출처: `handoff/security-audit-r22-request.md:3`

- 보안 검증 요청서 경로는 `handoff/security-audit-r22-request.md`이다. 제목의 날짜는 12/7이다. 출처: `handoff/security-audit-r22-request.md:3`, `handoff/freeze-checklist-1209.md:49`

## 12/7 출처: `handoff/freeze-checklist-1209.md:48`

### 결정 출처: `handoff/freeze-checklist-1209.md:48`

- 2026-12-07 24:00 (Asia/Seoul)의 기록은 M9 주인 2명 대체안이다. q500은 이 시각까지 3명 런이 integration/r21에 없으면 주인 A·B와 포트 9111/9112만 남기고, `PROFILE_SLOTS`와 `OWNERS`에서 C를 빼고, 서명 누락을 주인 B로 바꾸며, 핀과 픽스처를 다시 만든다고 적는다. 출처: `handoff/freeze-checklist-1209.md:48`, `handoff/q500-report.md:118`
- 2026-12-07 24:00(Asia/Seoul)에 M9를 주인 A·B 두 명으로 촬영하기로 정하면 절차서의 0~8단계를 순서대로 실행한다. 출처: `handoff/m9-two-owner-switch-plan.md:3`
- 절차 122행은 판단 시트에 `## 2026-12-07 결정` 절을 덧붙이는 printf이다. 본문은 M9를 주인 2명(A, B)으로 촬영한다고 적는다. 출처: `handoff/m9-two-owner-switch-plan.md:122`
- 촬영용 실행은 고정 포트 게이트웨이 9100, 공용 9101, 개인 A 9111, 개인 B 9112를 쓴다. 같은 줄은 2026-12-07 24:00(Asia/Seoul) 결정으로 주인 2명 구성을 쓴다고 적는다. 출처: `handoff/m9-two-owner-switch-plan.md:245`
- 순서표의 축소 시한은 2026-12-07 24:00(Asia/Seoul)이고 대상은 주인 A·B, 포트 9111/9112이다. 출처: `handoff/m9-fallback-decision.md:11`
- M9-2owner 문장은 2026-12-07 24:00 KST까지 주인 3명 M9가 integration/r21에 들어가지 않으면 주인 2명 구성으로 축소하고 B의 서명 누락을 검사한다고 적는다. 출처: `mesh/README.md:177`
- 12/7(월) 할 일은 S3(우회 거부, 승인 화면, capability, 멱등, marking 위 T2 `fire`)이다. 완료 기준은 엔드포인트에서 S3 통과이다. 담당은 개발총괄, 보안검증, QA이다. 출처: `plan.md:432`
- 코어 엔진 완료 기준에 배포본 통과 (12/7)가 있다. 담당은 Kakao_개발총괄이다. 출처: `plan.md:448`
- 실브라우저를 S3에 넣을지는 12/7 오전에 정한다. 출처: `plan.md:565`
- qa 시험 계획의 실브라우저 결정 시각은 12/7 오전이다. 출처: `qa/test-plan.md:328`, `qa/test-plan.md:670`
- mesh 12/6–7 목표는 VM 2대에서 같은 명령을 확인하는 일이다. 출처: `mesh/DESIGN.md:169`
- 2026-12-07의 점검표 행은 보안 검증 요청서 경로를 적는다. 출처: `handoff/freeze-checklist-1209.md:49`

### 녹화·재녹화 출처: `handoff/memory-split/recording-order-r22-final.md:127`

- 녹화 순서표의 절 제목은 2026-12-07 24:00 KST 주인 2명 축소이다. 주인 A와 B로 촬영할 때 그 아래 값을 적용하고, 결과 파일은 `$RUN/mesh-run-m9-2owner.json`이다. 출처: `handoff/memory-split/recording-order-r22-final.md:127`, `handoff/memory-split/recording-order-r22-final.md:129`
- 2명 구성 명령은 `mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports`이다. 출처: `handoff/memory-split/recording-order-r22-final.md:133`
- M9-0의 2명 구성 포트는 게이트웨이 9100, 공용 9101, 주인 A 9111, 주인 B 9112이다. 출처: `handoff/memory-split/recording-order-r22-final.md:138`
- M9-8은 `scripts/ci_scenario_roots.py M9-2owner`로 같은 시드의 두 실행을 네 핀과 대조한다. 출처: `handoff/memory-split/recording-order-r22-final.md:146`
- 배치5 남은 일은 12/7 24:00 KST 주인 2명 축소 값을 `recording-order-r22-final.md`에 반영하고 `m9-plaza-scene.md`를 수정하는 일이다. 출처: `handoff/r22-batch5-report.md:42`, `handoff/m9-fallback-decision.md:15`
- 절차서의 기대 출력은 2026-12-04 복제본 시험에서 얻은 값이다. 출처: `handoff/m9-two-owner-switch-plan.md:30`
- 12/7 오전에 실브라우저 방침이 바뀌면 해당 컷만 개정·재촬영한다. 출처: `qa/video-storyboard.md:254`, `qa/video-storyboard.md:266`, `qa/video-storyboard.md:292`
- 실브라우저는 기본적으로 반영하지 않는다(12/7 오전에 바뀔 수 있음). 출처: `qa/video-storyboard.md:29`, `qa/video-storyboard.md:57`, `qa/video-storyboard.md:285`
- 재녹화 준비 시트의 날짜 줄은 동결 2026-12-09이다. 출처: `handoff/rerecord-readiness-0911.md:3`

### 문서 출처: `handoff/proposal-marks-priority.md:3`

- 기획서 근거 표시 우선순위 파일의 날짜 줄은 동결 2026-12-09, 확인 2026-12-04, 기록 시점 2026-12-04, 공식 일정 12/9·12/10·12/4이다. 출처: `handoff/proposal-marks-priority.md:3`, `handoff/proposal-marks-priority.md:63`, `handoff/proposal-marks-priority.md:82`, `handoff/proposal-marks-priority.md:119`
- 빌더 문서의 확인 날짜로 적힌 줄은 12/4이다. 출처: `docs/builder.md:139`, `gateway/docs/deploy.md:49`
- 판단 시트는 12/7 24:00 축소 시한과 순서표 반영을 적는다. 출처: `handoff/m9-fallback-decision.md:11`, `handoff/m9-fallback-decision.md:15`

### 게이트 출처: `plan.md:432`

- 12/7의 완료 기준은 엔드포인트에서 S3 통과(직접 접속 거부, 승인 전 marking 불변, 재전송 멱등)이다. 출처: `plan.md:432`
- `handoff/freeze-checklist-1209.md`의 명령 목록이 속한 제목 날짜는 2026-12-09이다. 출처: `handoff/freeze-checklist-1209.md:1`

### 보안 검증 요청서 출처: `handoff/freeze-checklist-1209.md:49`

- 2026-12-07 행의 경로는 `handoff/security-audit-r22-request.md`이다. 출처: `handoff/freeze-checklist-1209.md:49`
- 요청서 제목은 12/7 보안 감사 요청 (r20~r22)이다. 출처: `handoff/security-audit-r22-request.md:3`
- 요청서 5행의 동결은 2026-12-09이다. 같은 줄은 12/7 감사 대상을 적는다. 출처: `handoff/security-audit-r22-request.md:5`

## 12/8 출처: `plan.md:433`

### 결정 출처: `plan.md:433`

- 12/8(화) 할 일은 재현성이다. seed 42, IR 픽스처, 판정 JSON, 루트 해시를 10회 연속 동일하게 하고, LLM 호출 0을 확인한다. 합격 후에만 선택으로 로컬 EVM marking 대조를 검토한다. 완료 기준은 10회 동일이고, EVM 대조는 없어도 합격이다. 담당은 QA·데모, 코드리뷰이다. 출처: `plan.md:433`
- qa 일정표의 10회 공식 재현은 2026-12-08 목표 (plan 7.2)이고, seed 42, 각 S1–S3 10회 동일이다. 출처: `qa/test-plan.md:41`
- 로컬 devnode와 생성 Solidity로 같은 IR을 한 번 더 돌리는 조건은 12/8의 `/demo/run` 10회 동일 합격 이후이다. 출처: `plan.md:279`, `proposal/02_impl_status.md:173`
- 선택 경로는 12/8 합격 전 착수 금지이다. 출처: `plan.md:501`
- mesh 12/8–9 목표는 r21 보안 감사(8절 1~6), 수정, 12/9 동결이다. 출처: `mesh/DESIGN.md:170`
- x402 축소 판단의 시각은 12/6 저녁이다. 출처: `handoff/x402-reduction-options-1206.md:3`
- M9 주인 2명 대체안의 시각은 2026-12-07 24:00이다. 출처: `handoff/m9-two-owner-switch-plan.md:3`

### 녹화·재녹화 출처: `handoff/rerecord-readiness-0911.md:3`

- 재녹화 준비 시트의 날짜 줄은 동결 2026-12-09이다. 출처: `handoff/rerecord-readiness-0911.md:3`
- 녹화 순서표의 날짜 줄은 2026-12-07 24:00 KST 주인 2명 축소 제목이다. 출처: `handoff/memory-split/recording-order-r22-final.md:127`
- 녹화 순서표 제목은 12월 10일 녹화 순서표 최종본이다. 출처: `handoff/memory-split/recording-order-r22-final.md:1`
- 1차 녹화의 목표 일정은 12/9이다. 출처: `qa/video-storyboard.md:210`

### 문서 출처: `proposal/02_impl_status.md:173`

- 구현 상태의 devnode 행은 12/8 `/demo/run` 10회 동일 합격 이후를 조건으로 적는다. 출처: `proposal/02_impl_status.md:173`
- 기획서 근거 표시의 동결일은 2026-12-09이다. 동결 전에 근거를 붙이는 순서는 그 파일의 순서 열이다. 출처: `handoff/proposal-marks-priority.md:3`, `handoff/proposal-marks-priority.md:55`
- 빌더 확인 절의 날짜는 12/4이고, 점검 절차서의 동결일은 2026-12-09이다. 출처: `docs/builder.md:139`, `docs/builder-endpoint-runbook.md:3`
- 내용 초고를 12/9 전에 완성하고 양식만 이식한다. 출처: `plan.md:497`

### 게이트 출처: `qa/test-plan.md:41`

- 2026-12-08 목표의 10회 공식 재현은 seed 42, 각 S1–S3 10회 동일이다. 출처: `qa/test-plan.md:41`
- 같은 기준의 명령 이름은 `scripts/repro_10x.sh`이다. 그 줄은 12/4 이후 동등 경로를 함께 적는다. 출처: `qa/test-plan.md:26`
- `handoff/freeze-checklist-1209.md`의 명령 목록이 속한 제목 날짜는 2026-12-09이다. 시드 42로 등록 런을 각각 두 번 실행하는 명령은 그 점검표 14행이다. 출처: `handoff/freeze-checklist-1209.md:1`, `handoff/freeze-checklist-1209.md:14`
- mesh 12/8–9에 r21 보안 감사가 있다. 출처: `mesh/DESIGN.md:170`

### 보안 검증 요청서 출처: `handoff/security-audit-r22-request.md:5`

- 보안 검증 요청서 경로는 `handoff/security-audit-r22-request.md`이다. 제목의 날짜는 12/7이고, 5행의 동결은 2026-12-09이다. 출처: `handoff/security-audit-r22-request.md:3`, `handoff/security-audit-r22-request.md:5`, `handoff/freeze-checklist-1209.md:49`

## 12/9 출처: `plan.md:434`

### 결정 출처: `plan.md:434`

- 12/9(수) 할 일은 제공 양식의 기획서 PDF, 사용 모델·MCP·도구 명시, 테스트 시나리오 표와 `/demo/run` id 대조, 증빙(라이선스) 부록, 영상 스토리보드·1차 녹화이다. 완료 기준은 PDF 초고와 시나리오 1:1 대조표이다. 담당은 기획서, 개발총괄, QA이다. 출처: `plan.md:434`
- Kakao_기획서의 일정은 12/9 초고, 12/10 최종이다. 출처: `plan.md:476`, `plan.md:478`
- 기획서 PDF 워크스트림의 담당은 Kakao_기획서이다. 출처: `plan.md:452`
- 시연 영상과 재현 QA의 담당은 Kakao_QA·데모이다. 출처: `plan.md:453`
- 목차의 이후 일정(계획)은 12/9 초고, 12/10 최종이다. 출처: `proposal/00_toc.md:9`
- 공식 일정 자료는 12/9 초고, 12/10 최종, 12/4 빌더 배포 뒤 최종 고정이다. 출처: `handoff/proposal-marks-priority.md:119`
- mesh 12/8–9의 마지막 항목은 12/9 동결이다. 출처: `mesh/DESIGN.md:170`
- 동결일은 2026-12-09이다. 출처: `handoff/freeze-checklist-1209.md:3`, `docs/freeze-checklist.md:1`, `docs/builder-endpoint-runbook.md:3`
- x402 축소 판단의 시각은 2026-12-06 저녁이다. 출처: `handoff/freeze-checklist-1209.md:47`
- M9 주인 2명 대체안의 시각은 2026-12-07 24:00 (Asia/Seoul)이다. 출처: `handoff/freeze-checklist-1209.md:48`

### 녹화·재녹화 출처: `qa/video-storyboard.md:210`

- 목표 일정은 12/9 1차 녹화, 12/10 내부 마감 최종본이다. 본촬영 조건은 로컬 `/demo/run`이 S1–S3에 대해 `pass: true`이고 각 시나리오 10회 `audit_root`가 같은 때이다. 출처: `qa/video-storyboard.md:210`
- 12/9 할 일에 영상 스토리보드·1차 녹화가 있다. 출처: `plan.md:434`
- 재녹화 준비 시트의 동결은 2026-12-09이다. 장면 09는 02:15.18–02:49.67, 장면 10은 02:49.67–03:06.58, 장면 11은 03:06.58–03:24.79이다. 출처: `handoff/rerecord-readiness-0911.md:3`, `handoff/rerecord-readiness-0911.md:13`, `handoff/rerecord-readiness-0911.md:14`, `handoff/rerecord-readiness-0911.md:15`
- 순서표 M1 행의 재녹화 칸은 장면 09·10의 그 시각을 적고, 감사 루트 대조 행의 재녹화 칸은 장면 11의 그 시각을 적는다. 출처: `handoff/memory-split/recording-order-r22-final.md:11`, `handoff/memory-split/recording-order-r22-final.md:27`
- 동결(12/9) 전 남은 일의 재녹화는 저장소 밖 장면 09~11 촬영(q533 지시서, q559 자막 초안)이다. 출처: `handoff/r22-batch5-report.md:40`, `handoff/r22-batch5-report.md:43`
- 동결(12/9) 전 남은 일의 영상은 저장소 밖 장면 09~11 재촬영이다. 출처: `handoff/r22-batch8-report.md:32`, `handoff/r22-batch8-report.md:35`
- 장면 09~11 재녹화의 어긋남 3건은 q619이다. 출처: `handoff/r22-batch9-report.md:50`
- 점검표의 재녹화 장면 09~11도 같은 시각을 적는다. 출처: `handoff/freeze-checklist-1209.md:53`
- 2명 축소 절의 날짜는 2026-12-07 24:00 KST이다. 출처: `handoff/memory-split/recording-order-r22-final.md:127`

### 문서 출처: `handoff/proposal-marks-priority.md:55`

- 동결 전에 근거를 붙이는 순서는 저장소 시험이 판정·승인·기동 거부를 검사하는 문장, 시나리오 소스·규칙·보고서가 동작 범위를 가리키는 문장, 증거 로그·미디어·스모크·기록 파일이 같은 경로에 있는 문장이다. 출처: `handoff/proposal-marks-priority.md:55`, `handoff/proposal-marks-priority.md:57`, `handoff/proposal-marks-priority.md:58`, `handoff/proposal-marks-priority.md:59`
- 같은 시드 재현 확인 명령은 `gateway/tests/test_demo_run.py::test_ten_runs_identical` 하나다. 표는 28행이다. 출처: `handoff/proposal-marks-priority.md:61`, `handoff/proposal-marks-priority.md:98`
- 동결(12/9) 전 남은 일의 기획서는 근거 표시 우선순위 q591, 숫자 불일치(q554 제안)이고, 반영은 아직 브리프 없음이다. 출처: `handoff/r22-batch8-report.md:32`, `handoff/r22-batch8-report.md:36`
- 동결(12/9) 전 남은 일의 기획서-실행 일치는 q561~q564 병합 뒤 점검표 갱신, q554 숫자 불일치 수정, README 7행·mesh/README 46행(q560)이다. 출처: `handoff/r22-batch5-report.md:40`, `handoff/r22-batch5-report.md:41`
- 기획서 표시(q618 등)는 동결 전 남은 일에 있다. 출처: `handoff/r22-batch9-report.md:48`, `handoff/r22-batch9-report.md:50`
- 점검표의 기획서 표시는 네 표시의 파일별 집계 `scripts/proposal_marks.py`와 정의 행 LIVE-P495, 숫자 불일치 반영 q598을 가리킨다. 출처: `handoff/freeze-checklist-1209.md:55`
- 빌더 문서 남은 일은 q592~q595와 컨테이너 안 mcp 표면 q596이다. 출처: `handoff/r22-batch8-report.md:34`
- 빌더 엔드포인트 남은 일은 q548, q569, 실제 호스트 점검(배포 때)이다. 출처: `handoff/r22-batch5-report.md:44`
- 점검표의 빌더 문서는 `deploy/BUILDER.md`, `docs/builder-endpoint-runbook.md`, `gateway/docs/deploy.md`의 `docs/builder.md` 링크, 컨테이너 스모크의 MCP 표면 단계를 가리킨다. 출처: `handoff/freeze-checklist-1209.md:57`
- 빌더 배포 엔드포인트 점검 절차의 동결일은 2026-12-09이다. 배포 당일 표면 명령은 `--surface mcp`와 `--surface demo`이다. 출처: `docs/builder-endpoint-runbook.md:3`, `docs/builder-endpoint-runbook.md:13`, `docs/builder-endpoint-runbook.md:14`
- 내용 초고를 12/9 전에 완성한다. 출처: `plan.md:497`

### 게이트 출처: `handoff/freeze-checklist-1209.md:11`

- 명령은 저장소 루트에서 실행한다. 출처: `handoff/freeze-checklist-1209.md:3`
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_DIFF_BASE=716bcf8 scripts/ci_gate.sh --skip-mutants` 출처: `handoff/freeze-checklist-1209.md:11`
- `LOGDIR="$(mktemp -d)" PY=/home/box/gate-venv-t/bin/python bash scripts/final4.sh` 출처: `handoff/freeze-checklist-1209.md:12`
- `git diff --check HEAD`와 `git diff --check 716bcf8...HEAD` 출처: `handoff/freeze-checklist-1209.md:13`
- `/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py` 시드 42로 등록 런을 각각 두 번 실행해 두 감사 루트와 `scripts/scenario_roots.json`을 대조한다. 출처: `handoff/freeze-checklist-1209.md:14`
- `git rev-parse HEAD:gateway`와 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only p23` 출처: `handoff/freeze-checklist-1209.md:15`
- P23 기록 위치는 `.github/workflows/live-p23.yml`의 `expected_tree=`와 `handoff/security-audit-r22-request.md` 266행 `expected=`, 267행 `actual=`이다. 출처: `handoff/freeze-checklist-1209.md:19`, `handoff/freeze-checklist-1209.md:20`
- `git rev-parse integration/r21 feat/r21-multihost` 출처: `handoff/freeze-checklist-1209.md:27`
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 출처: `handoff/freeze-checklist-1209.md:35`, `handoff/freeze-checklist-1209.md:36`
- `cd gateway && for i in 1 2 3; do /home/box/gate-venv-t/bin/python -m pytest tests/test_c11_leak_bits.py::test_p76_leak_bits -q -n 4 || break; done` 출처: `handoff/freeze-checklist-1209.md:66`
- `cd gateway && /home/box/gate-venv-t/bin/python -m pytest tests/test_readme_commands_exist.py -q -n 4` 출처: `handoff/freeze-checklist-1209.md:76`
- `docs/freeze-checklist.md`의 명령 표에만 있는 항목은 그 문서의 순서 번호를 그대로 쓰고, 이 점검표는 명령을 다시 적지 않는다. 출처: `handoff/freeze-checklist-1209.md:83`
- docs 순서 1, 2, 3, 4, 5, 7, 8, 10, 11, 13과 final4 단계 표가 그 목록이다. 출처: `handoff/freeze-checklist-1209.md:87`, `handoff/freeze-checklist-1209.md:88`, `handoff/freeze-checklist-1209.md:89`, `handoff/freeze-checklist-1209.md:90`, `handoff/freeze-checklist-1209.md:91`, `handoff/freeze-checklist-1209.md:92`, `handoff/freeze-checklist-1209.md:93`, `handoff/freeze-checklist-1209.md:94`, `handoff/freeze-checklist-1209.md:95`, `handoff/freeze-checklist-1209.md:96`, `handoff/freeze-checklist-1209.md:97`
- docs 점검표 9번의 실행 항목 수 12개와 6번의 P23 값은 q613 기준과 다르고, 현재 값은 (a)의 13개와 `c1f5ad9…`이다. 출처: `handoff/freeze-checklist-1209.md:99`

### 보안 검증 요청서 출처: `handoff/security-audit-r22-request.md:5`

- 보안 검증 요청서 경로는 `handoff/security-audit-r22-request.md`이다. 제목의 날짜는 12/7이고, 5행의 동결은 2026-12-09이다. 출처: `handoff/security-audit-r22-request.md:3`, `handoff/security-audit-r22-request.md:5`, `handoff/freeze-checklist-1209.md:49`

## 아직 담당이 정해지지 않은 항목 출처: `plan.md:427`

담당 열의 헤더는 날짜, 할 일, 완료 기준, 담당이다. 아래 표는 출처 줄에 담당이 없거나 날짜가 없는 항목이다. 출처: `plan.md:427`

| 항목 | 출처의 날짜 | 출처의 담당 | 출처: `plan.md:427` |
| --- | --- | --- | --- | <!-- 출처: `plan.md:427` -->
| 빌더 플랫폼 오픈 | 2026-12-04 | 표기 없음 | 출처: `plan.md:39` |
| 12/3 밤 버퍼와 12/4 오전 로컬 테스트 | 12/3, 12/4 | 표기 없음 | 출처: `plan.md:415` |
| 12/4 가이드 전 엔드포인트 형식 | 12/4 | 표기 없음 | 출처: `plan.md:102`, `plan.md:419` |
| 12/4 당일 가이드 정독·스모크 | 12/4 | 표기 없음 | 출처: `plan.md:488` |
| 토큰 한도 공지 확인 | 12/4 | 표기 없음 | 출처: `plan.md:495` |
| 내용 초고를 12/9 전에 완성 | 12/9 | 표기 없음 | 출처: `plan.md:497` |
| devnode·EVM 선택 경로 | 12/8 | 표기 없음 | 출처: `plan.md:279`, `plan.md:501`, `proposal/02_impl_status.md:173` |
| MCP 연결 방식 | 12/4 | 표기 없음 | 출처: `plan.md:539` |
| 실브라우저를 S3에 넣을지 | 12/7 | 표기 없음 | 출처: `plan.md:565` |
| 빌더 12/4 확인 항목 | 12/4 | 표기 없음 | 출처: `docs/builder.md:139`, `deploy/BUILDER.md:9`, `gateway/docs/deploy.md:41`, `gateway/docs/deploy.md:49` |
| 빌더 배포 엔드포인트 점검 절차 | 2026-12-09 | 표기 없음 | 출처: `docs/builder-endpoint-runbook.md:3` |
| 기획서 목차의 12/9 초고와 12/4 고정·가이드 | 12/9, 12/4 | 표기 없음 | 출처: `proposal/00_toc.md:9`, `proposal/00_toc.md:122`, `proposal/00_toc.md:158`, `proposal/00_toc.md:159` |
| 구현 상태의 12/4 가이드 행과 12/8 devnode 행 | 12/4, 12/8 | 표기 없음 | 출처: `proposal/02_impl_status.md:117`, `proposal/02_impl_status.md:157`, `proposal/02_impl_status.md:159`, `proposal/02_impl_status.md:173` |
| x402 12/6 저녁 판단 입력 | 12/6 | 표기 없음 | 출처: `handoff/x402-reduction-options-1206.md:3`, `handoff/x402-status-1206.md:3`, `handoff/m9-fallback-decision.md:3` |
| M9 주인 2명 대체안과 전환 절차 | 2026-12-07 | 표기 없음 | 출처: `handoff/freeze-checklist-1209.md:48`, `handoff/m9-two-owner-switch-plan.md:3`, `handoff/q500-report.md:118`, `mesh/README.md:177` |
| 녹화 순서표 | 12월 10일, 2026-12-07 | 표기 없음 | 출처: `handoff/memory-split/recording-order-r22-final.md:1`, `handoff/memory-split/recording-order-r22-final.md:127` |
| 재녹화 장면 09~11 | 2026-12-09 | 표기 없음 | 출처: `handoff/rerecord-readiness-0911.md:3`, `handoff/r22-batch5-report.md:43` |
| 근거 후보 순서 14 | 2026-12-04 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:82` |
| 근거 후보 순서 16~24 | 2026-12-01 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:84`, `handoff/proposal-marks-priority.md:85`, `handoff/proposal-marks-priority.md:86`, `handoff/proposal-marks-priority.md:87`, `handoff/proposal-marks-priority.md:88`, `handoff/proposal-marks-priority.md:89`, `handoff/proposal-marks-priority.md:90`, `handoff/proposal-marks-priority.md:91`, `handoff/proposal-marks-priority.md:92` |
| 근거 후보 순서 1~13, 15, 25~28 | 날짜 표기 없음 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:69`, `handoff/proposal-marks-priority.md:70`, `handoff/proposal-marks-priority.md:71`, `handoff/proposal-marks-priority.md:72`, `handoff/proposal-marks-priority.md:73`, `handoff/proposal-marks-priority.md:74`, `handoff/proposal-marks-priority.md:75`, `handoff/proposal-marks-priority.md:76`, `handoff/proposal-marks-priority.md:77`, `handoff/proposal-marks-priority.md:78`, `handoff/proposal-marks-priority.md:79`, `handoff/proposal-marks-priority.md:80`, `handoff/proposal-marks-priority.md:81`, `handoff/proposal-marks-priority.md:83`, `handoff/proposal-marks-priority.md:93`, `handoff/proposal-marks-priority.md:94`, `handoff/proposal-marks-priority.md:95`, `handoff/proposal-marks-priority.md:96` |
| 표는 28행 | 날짜 표기 없음 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:98` |
| 제출 시 외부 근거의 공식 양식, 공식 페이지 원문, 공식 배점, 비밀정보 제외와 연결 정보 칸, 공고 필수 항목, 사용자 조사, 픽스처 생성 기록, 제출 상태 용어, 제출 범위, 라이선스 전문, 코드 이식 범위 | 날짜 표기 없음 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:116`, `handoff/proposal-marks-priority.md:117`, `handoff/proposal-marks-priority.md:118`, `handoff/proposal-marks-priority.md:120`, `handoff/proposal-marks-priority.md:121`, `handoff/proposal-marks-priority.md:122`, `handoff/proposal-marks-priority.md:124`, `handoff/proposal-marks-priority.md:125`, `handoff/proposal-marks-priority.md:126`, `handoff/proposal-marks-priority.md:127`, `handoff/proposal-marks-priority.md:128` |
| 인용 원문 | 2025-06-16 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:123` |
| 공식 일정 자료 | 12/9, 12/10, 12/4 | 표기 없음 | 출처: `handoff/proposal-marks-priority.md:119` |
| 동결 점검표의 게이트 명령 | 2026-12-09 | 표기 없음 | 출처: `handoff/freeze-checklist-1209.md:1`, `handoff/freeze-checklist-1209.md:11` |
| 보안 검증 요청서 | 12/7, 2026-12-09 | 표기 없음 | 출처: `handoff/security-audit-r22-request.md:3`, `handoff/security-audit-r22-request.md:5` |
| mesh 12/6–7 VM 확인, 12/8–9 보안 감사 | 12/6–7, 12/8–9 | 표기 없음 | 출처: `mesh/DESIGN.md:169`, `mesh/DESIGN.md:170` |
| final4에 mesh 게이트 세 줄을 더하는 일 | 날짜 표기 없음 | 개발총괄 | 출처: `mesh/DESIGN.md:153` |
| 동결(12/9) 전 기획서-실행 일치와 빌더 엔드포인트 | 12/9 | 표기 없음 | 출처: `handoff/r22-batch5-report.md:40`, `handoff/r22-batch5-report.md:41`, `handoff/r22-batch5-report.md:44` |
| 동결(12/9) 전 빌더 문서 q592~q595, q596 | 12/9 | 표기 없음 | 출처: `handoff/r22-batch8-report.md:32`, `handoff/r22-batch8-report.md:34` |
| 동결(12/9) 전 근거 표시 우선순위 q591, 숫자 불일치(q554 제안) | 12/9 | 아직 브리프 없음 | 출처: `handoff/r22-batch8-report.md:32`, `handoff/r22-batch8-report.md:36` |
