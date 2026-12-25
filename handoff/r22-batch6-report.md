# R22 배치6 통합 보고

기준: integration/r21 96d01be(배치5 CI 수정 push, gate와 LIVE-P23 success). 통합 팁 6b38ff3(이 보고서 커밋 직전).

## 브랜치 판정
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q560 README 환경 변수·규칙 개수 | 수락 | README.md, mesh/README.md |
| q561 기획서 01·03 근거 없음 행 | 수락 | 문장 끝 근거·표시 부착. 사실 내용은 그대로 |
| q562 기획서 00 근거 없음 83행 | 수락 | |
| q563, q564 기획서 02 앞뒤 절반 | 수락 | proposal/02_impl_status.md 같은 표 세 행에서 충돌. q563 쪽(표시가 더 붙은 문장)을 택함 |
| q565 M9 주인 2명 옵션 | 수락 | `--owners 2`, run_id m9-2owner, 핀 추가(LIVE-P480·P481). 기본 3명 M9 루트와 픽스처 바이트 불변을 시험이 확인 |
| q566 새 복제본 README 따라하기 | 수락 | 문서만 |
| q567 빌더 문서 따라하기 | 수락 | 문서만 |
| q568 x402 화면 메인넷 이름 기동 거부 | 수락 | 허용 mock:test, eip155:84532 외에는 종료 코드 2. LIVE-P452 xfail 해제 |
| q569 deploy-smoke 컨테이너 안 점검 | 수락 | docker exec로 endpoint_check demo 점검. 실행은 CI에서만 확인 |
| q570 docs/README 표제 | 수락 | |
| q571 감사 요청서 핀 시험 | 수락 | LIVE-P491. 요청서 P23 값은 핀과 같게 유지 |
| q572 요청서 누락 점검 | 수락 | 누락 4건 발견 -> q581로 요청서에 추가. 요청서는 보내지 않았다 |

## 병합 중 고친 곳
- security/properties.md 충돌 2회(q569, q571): 합집합. 속성 ID 중복 0건
- q565가 런을 늘려 gateway/tests/test_scenario_roots.py(LIVE-P204 집합)와 README 런 표가 실패. 집합에 M9-2owner를 더하고 README 행에 이름 추가
- P23 핀을 두 번 재계산하고 요청서 P23 값도 같이 갱신. 최종 핀 c36dba3dbf4624916ea6a52268e42060ab67a864

## 불변 확인
- gateway/gateway 변경 0건. 변이 검사 해당 없음
- mesh 변경은 mesh/scenarios/m9_plaza.py(--owners)와 README뿐. 기본 M9 루트 불변(ci_gate roots의 M9=match, mesh/tests 픽스처 바이트 시험)
- M1 18단계 루트, S1~S3 핀 ROOTS 3/3 불변

## 게이트
- ci_gate.sh --skip-mutants(GATE_DIFF_BASE=716bcf8) 6b38ff3: OVERALL PASS. pytest 1503 passed, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean
- git diff --check 716bcf8..HEAD: 통과
- final4.sh 6b38ff3: DONE OVERALL=PASS(pytest 1485 x2, web 101, sdk 75, deploy 51, mesh 99, web-mesh 24, ci_attacks 1362 passed·12 xfail_strict, repro 10/10, ROOTS 3/3, P23 c36dba3d 일치, gitleaks 0/0, diff --check 통과)
- ci_scenario_roots.py: 13개 런(M3~M9, M8-kakao, M9-2owner, B3 4종) 각각 두 번 실행해 핀과 일치

## 큐
- 새로 넣음: q581 요청서 누락 추가, q582 README·mesh/README M9 2명 런, q583 녹화 순서표 2명 값, q584 기획서 표시 개수 스크립트, q585 따라하기 결과 분류
- 이전에 넣고 진행 중이거나 끝남: q573 핀 목록, q574 영상 대본 일관성, q575 Host 거절 계약 시험, q576 ci_gate --list, q577 절차서·점검 항목 일치 시험, q578 장면 PNG 쌍, q579 동결 뒤 수정 절차서, q580 M9 축소 판단 시트(다음 통합 대상)

## 동결(12/9) 전 남은 일
- 12/6 저녁 x402 축소 판단과 12/7 24:00 M9 축소: q565 핀은 준비됨, 값 반영은 q583, 판단 시트는 q580
- 기획서-실행 일치: 근거 표시 개수 확인(q584), 숫자 불일치 수정(q554 제안), README 2행
- 재녹화: 저장소 밖 장면 09~11 촬영(q533 지시서, q559 자막 초안)
- 빌더 엔드포인트: 컨테이너 안 점검 단계가 CI에서 실행되는지 이번 push의 Builder container smoke로 확인
- 12/7 보안 감사: 요청서는 보내지 않았다. 누락 4건 반영은 q581

## CI 결과
- af59963: Builder container smoke 실패. q569의 컨테이너 안 단계가 토큰 표 없이 컨테이너를 띄워 30초 안에 준비되지 않았다(이미지 빌드와 이전 MCP 표면 단계는 통과). 기존 단계와 같은 토큰 표 마운트를 더하고 준비 실패 때 컨테이너 로그를 출력하도록 고침(6134e95)
- 6134e95: gate, LIVE-P23, Builder container smoke가 integration/r21과 feat/r21-multihost 모두 success. 이 실행에서 이미지 안 `python deploy/endpoint_check.py --surface demo`(목록 밖 Host의 400, invalid_host 본문, application/json 확인 포함)가 통과해 q548의 COPY 변경이 확인됐다
