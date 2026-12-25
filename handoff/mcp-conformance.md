# 빌더 MCP 클라이언트 호환 점검

저장소 루트에서 게이트웨이 의존성이 설치된 Python으로 실행한다.

```bash
python scripts/mcp_conformance_check.py --help
python scripts/mcp_conformance_check.py
python scripts/mcp_conformance_check.py --alias
python scripts/mcp_conformance_check.py --alias --json
```

기본 실행은 원래 이름을 검사한다. `--alias`는 자식 프로세스에 `BUILDER_TOOL_NAME_ALIAS=1`을 설정하고 같은 항목을 검사한다. `--json`은 키를 정렬한 JSON 객체를 출력한다. `alias`는 별칭 설정이고 `checks`는 점검 항목 배열이다. 각 항목에는 `id`, `status`와 상태 코드, 개수 같은 관측값이 있다.

| 판정 | 의미 |
| --- | --- |
| PASS | 확인 조건이 충족됐다. |
| WARN | 끝 슬래시나 브라우저 선요청처럼 특정 클라이언트 또는 호출 방식에서 호환 차이가 생긴다. |
| FAIL | 점검기의 필수 조건이 어긋났거나 로컬 실행을 완료하지 못했다. |

FAIL이 하나라도 있으면 종료 코드 1, PASS와 WARN만 있으면 0, 사용 오류는 2다. 현재 기본 실행은 점이 들어간 도구 이름 13개 때문에 1을 반환한다. 별칭 실행은 이름 규칙 위반 0개로 0을 반환한다. 두 실행에서 빈 서버 버전, 끝 슬래시와 OPTIONS 경고가 나온다.

점검기는 부모가 선점한 루프백 포트에서 빌더 MCP 앱과 기본 호스트 검증을 갖춘 자식 서버를 실행한다. 합성 토큰과 임시 SQLite 상태를 실행마다 만들고 종료 시 이 프로세스와 임시 상태를 정리한다. 초기화에서 제시하는 MCP 버전은 2025-06-18이다. 초기화 세션으로 알림과 도구 목록을 요청하고 SSE 또는 JSON 응답을 확인한다. 출력에는 시각, 포트, 파일 경로, 토큰 값, 세션 값, 원본 응답 본문을 담지 않는다.

교차 출처 선요청은 로컬 호스트 출처를 모의한다. 도구 호출, 배포와 계정 연결은 로컬 점검 범위 밖이다. 빌더 등록 가이드, 관측값과 결함별 영향은 [q770 보고서](q770-report.md)에 있다.
