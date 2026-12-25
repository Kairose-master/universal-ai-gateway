# R22 배치5 통합 보고

기준: integration/r21 c14071c(배치4b push). 통합 팁 919c868(q558 병합 포함, 이 보고서 커밋 직전). 게이트는 969ac2f에서 돌렸고 919c868과 gateway/ 트리가 같다. feat/r21-multihost와 같은 커밋으로 push한다.

## 브랜치 판정
| 브랜치 | 판정 | 비고 |
| --- | --- | --- |
| q548 빌더 이미지 endpoint_check | 수락 | Dockerfile COPY와 dockerignore에 endpoint_check.py 추가. 목록 밖 Host 점검이 400, 본문 `{"error":"invalid_host"}` 바이트, application/json을 함께 요구. LIVE-P470. docker CLI가 없어 이미지 안 실행은 미검증이므로 Builder container smoke CI 결과로 확인(아래) |
| q549 재녹화 점검 후속 | 수락 | docs/freeze-checklist.md에 재녹화 단계 실측 시간 |
| q550 문서 명령 실행 점검 | 수락 | 네 문서의 빠른 명령 12개. LIVE-P471 |
| q551 녹화일 리허설 | 수락 | 문서만 |
| q552 감사 요청서 갱신 | 병합만 | handoff/security-audit-r22-request.md. 첫 줄 '초안, 발송 전 사용자 확인 필요'. 보안검증에 보내지 않았다 |
| q553 smoke_local과 endpoint_check 연결 | 수락 | 스모크가 demo 표면 점검을 부름. LIVE-P472 |
| q554 기획서 숫자 대조 | 수락 | 30행, 문서만 |
| q555 문체 점검 | 수락 | 대비 부정 0건, 과장 표현 0건, 제안 2줄(docs/README.md 9·16행) |
| q556 점검표·final4 단계 일치 시험 | 수락 | LIVE-P473 |
| q557 속성 표 형식 시험 | 수락 | LIVE-P474. P01b, P02b, P04-lite, P11c 네 행의 위치를 같은 절 본문 정의로 옮김(주장과 시험 경로는 그대로) |
| q559 재녹화 자막 초안 | 수락 | 문서만 |
| q558 동결 점검 예행 | 수락 | 문서만. 병합 때는 gateway/ 트리가 같아 핀과 게이트 결과가 그대로 유효 |

## 병합 중 고친 곳
- security/properties.md 충돌 3회(q553, q556, q557): 합집합. 속성 ID 중복 0건, 충돌 표지 0건
- P23 핀 재계산: 9099738853ecf514800854c5ce651bdd1b120076

## 불변 확인
- gateway/gateway, mesh, web 변경 0건(c14071c..HEAD). 변이 검사 해당 없음
- M1 18단계 루트, S1~S3 핀 ROOTS 3/3, M9 match 불변

## 게이트
- ci_gate.sh --skip-mutants(GATE_DIFF_BASE=716bcf8): OVERALL PASS. pytest 1501 passed, ROOTS 3/3, M9 match, gitleaks 0/0, p23 일치, rerecord PASS, diffcheck clean
- git diff --check 716bcf8..HEAD: 통과
- final4.sh 969ac2f: DONE OVERALL=PASS(pytest 1483 x2, web 101, sdk 75, deploy 51, mesh 98, web-mesh 24, ci_attacks 1362 passed·12 xfail_strict, repro 10/10, ROOTS 3/3, P23 9099738853 일치, gitleaks 0/0, diff --check 통과)
- Builder container smoke: 아래 CI 절에 기록(q548의 이미지 빌드와 COPY 확인). 컨테이너 안 endpoint_check 실행은 q569가 워크플로 단계로 추가

## 큐
- 이번 통합에 넣지 않고 끝난 브리프(6차 통합 대상): q560 README 환경 변수·규칙 개수, q561~q564 기획서 근거 없음 행 처리(01·03, 00, 02 앞뒤 절반), q565 M9 주인 2명 옵션과 핀, q568 x402 화면 메인넷 이름 기동 거부(LIVE-P452 xfail 해제)
- 진행 중: q566 새 복제본 README 따라하기, q567 빌더 문서 따라하기
- 새로 넣음: q569 deploy-smoke에 컨테이너 안 endpoint_check, q570 docs/README 표제 수정, q571 감사 요청서 핀 시험, q572 요청서 변경 목록 누락 점검, q573 핀 목록, q574 영상 대본 일관성

## 동결(12/9) 전 남은 일
- 기획서-실행 일치: q561~q564 병합 뒤 점검표 갱신, q554 숫자 불일치 수정, README 7행·mesh/README 46행(q560)
- 녹화 순서: 12/7 24:00 KST 주인 2명 축소 값(q565 결과를 recording-order-r22-final.md에 반영), m9-plaza-scene.md 수정
- 재녹화: 저장소 밖 장면 09~11 촬영(q533 지시서, q559 자막 초안)
- 빌더 엔드포인트: q548 Builder container smoke 확인, q569 컨테이너 안 점검, 실제 호스트 점검은 배포 때
- 열린 결함: x402 화면의 메인넷 이름 거부(LIVE-P452, q568)
- 12/7 보안 감사: 요청서 handoff/security-audit-r22-request.md는 보내지 않았다

## CI 수정(4fd436b 이후)
- 4fd436b의 gate가 test_doc_commands_dryrun.py의 freeze-property-references 명령에서 5초 제한을 넘겨 실패했다(CI 러너가 느림, 로컬 3.8초). 명령 제한을 30초로 올림. gateway/ 트리가 바뀌어 P23 핀을 d0f3c34a8b28babf03b48ad661e81fb03261ed04로 재계산. ci_gate --skip-mutants OVERALL PASS. final4의 다른 단계는 이 변경과 무관해 다시 돌리지 않았다
- Builder container smoke는 4fd436b에서 두 브랜치 모두 success(이미지 빌드 포함, q548의 COPY 변경 반영)
