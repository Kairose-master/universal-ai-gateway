보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/llm_endpoint_probe.py` | 단일 GET 요청, 인증 헤더 경계, 출력 필드와 종료 코드 |
| `gateway/tests/test_llm_endpoint_probe.py` | 루프백 응답, 연결 거부, 외부 문자열 미노출 |
| `handoff/llm-endpoint-probe.md` | 운영 명령과 종료 코드 |
| `security/properties.md` | LIVE-P678 정의와 시험 연결 |
| `handoff/q831-report.md` | 기준 커밋과 검증 기록 |

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `cf42352905677055b44f25bbf110544fb8d7f45c`다. `f10a873`이 기준 커밋의 조상임을 확인했다.

통합 시연 설계와 UI 문제 13건을 확인했다. q831의 명시된 수정 범위는 엔드포인트 점검 스크립트, 시험, 문서, 속성 정의, 보고서다.
