# R22 배치1 통합 보고

## 브랜치 판정
- q472-mcp-expected-version(9748572), q472-rules-registry, q473-a1-mcp-declass-tool, q474-a1-register-scripts-recording, q475-b3-copurchase-scenario: 수락
- cloud/b5-kakao-mock(4578b27, KM-P1~P5): 수락. CI 실패는 LIVE-P23 핀뿐이었고 재계산함
- cloud/x402-adapter(4568986 -> d698b4c, X402-P1~P6): 수락. 새 팁은 integration/r21 70d0f1e 병합과 핀 변경뿐이라 핀 충돌은 재계산한 핀으로 해소
- cloud/a3-live-map(4593160, A3-P1~P3): 수락. /api/live-state 응답에 토큰, 서명 키, 개인 본문 없음을 직접 확인

## 충돌 해소
- mesh/mcp_adapter.py, mesh/README.md, mesh/tests/test_mcp_adapter.py: q472(expected_version)와 q473(declass 도구) 합침
- q472-rules-registry 보고서는 q472b-report.md로 개명
- security/properties.md: 양쪽 합집합. q473의 LIVE-P200~202를 P210~212로 재번호
- live-p23.yml: 재계산한 핀 2783a535 사용

## 게이트
- ci_gate.sh --skip-mutants: PASS (1464 passed)
- final4.sh: DONE OVERALL=PASS (ROOTS 3/3 match, P23 match, gitleaks 0, diff --check 0)
- git diff --check 70d0f1e..HEAD: 통과

## 푸시
- feat/r21-multihost = integration/r21 = 56d5e35
- CI: gate 47123035743 success, LIVE-P23 47123035713 success (integration/r21). feat/r21-multihost는 47123036138, 47123036415

## 보안 감사 추가 파일
- gateway/gateway/kakao_mock/*, gateway/gateway/x402/*, web/mesh/live.py, web/mesh/server.py, web/chat/server.py
- mesh/mcp_adapter.py, mesh/rules/*, mesh/shared_node.py

## 후속
- web/mesh/server.py에 Host 검사 없음(DNS rebinding) -> q487
- shared_node.RESERVED_PREFIXES를 RULES에서 생성 -> q486
- declass_commit approval_file 경로 처리와 0600 확인, httpx 의존성 선언 여부 확인 필요
