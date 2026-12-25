> 진행: 07:40 KST 완료. 요청서 작성·push 완료(ead63c5e). 다음: 보안검증 요청 전달과 빌더 릴리즈는 사용자 확인 후.

# r24 빌더 자동 검수 반려 대응

빌더 MCP 서버 릴리즈 1.0.4가 자동 검수(AI Safe Evaluator)에서 반려됐다. 사유는 도구 결과에 역할 가장 표기나 지시 문구가 섞일 수 있고, 도구 설명·스키마에 Agent를 향한 지시가 있다는 판단이다. 기준 커밋은 `999f7a4c`(main)이고 작업 브랜치는 `feat/r24-builder-review`다.

## 1. 변경 요약

## 2. 점검 스크립트

## 3. 루트 Dockerfile

## 4. 게이트

## 5. 요청서와 릴리즈 ref

- 통합 코드 `ae55e657`, 문서 포함 원격 HEAD `d94d91f0`. 작업 A·B·C 브랜치를 합쳤다.
- 결과 구조화: 최상위 `content`는 고정 요약 하나, 외부 텍스트는 `untrusted_content`·`content_origin`·`content_sha256`(정제 전 원문 해시) 필드.
- 메시징 도구 3개: 설명의 "원문 일정을 읽은 뒤에는 보내지 않는다" 같은 문장을 "원문 일정 조회 후의 발송은 거부한다"처럼 도구 동작 서술로 바꿨다. 시드 본문 3건은 "~를 보냈다".
- 공식 도구 13개: `deploy/tool_text.py`의 표를 `tools/list` 단계에서 적용한다. `gateway/adapters/mcp_tools.py`는 바꾸지 않았다.
- 오류·시연 문구: 명령형 안내를 상태 서술로 바꿨다.
- 점검 스크립트 `scripts/builder_review_check.py`: 통합 전 최상위본문 2건·구조화본문 4건 FAIL, 통합 뒤 4개 항목 모두 0건, 도구 16개, OVERALL PASS.
- 루트 Dockerfile과 deploy/Dockerfile은 같다. lua 브랜치의 루트 Dockerfile은 digest 고정과 해시 검증이 없어 쓰지 않았다. 두 파일에 `deploy/tool_text.py`, `deploy/result_guard.py`를 추가했다. 두 모듈은 이미지에 없는 모듈을 import하지 않는다. docker 실제 빌드는 하지 않았고 이미지 복사 트리 import 시험 1건이 통과했다.
- 요청서: `handoff/security-request-r24.md`. 보내지 않았다.
