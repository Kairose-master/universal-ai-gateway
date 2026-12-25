진행 상태: 작업 B 완료, 이미지 COPY 항목 통합 대기

# R24 작업 B 인계

## 변경 파일

| 파일 | 변경 이유 |
| --- | --- |
| `deploy/result_guard.py` | 토큰별 MCP 호출 결과에 고정 텍스트 요약을 넣고, 자유 텍스트는 출처 및 정제 전 SHA-256과 함께 구조화한다. 제어문자, 역할 표기, 지정 지시문을 정제하고 키 충돌 시 항목을 보존한다. |
| `deploy/builder_app.py` | 메시징 도구 연결 후 결과 정제를 항상 설치하고, 작업 A의 `rewrite_tools`가 있으면 목록 핸들러에 전달한다. |
| `deploy/tests/test_builder_messages.py` | 구조화된 요약과 오류 상세의 `untrusted_content`에서 기존 공개 문구를 검증한다. |
| `deploy/tests/test_result_guard.py` | 인증된 전송과 수신을 거쳐 본문 정제, 원문 해시, 기존 거부 판정을 검증한다. |
| `deploy/tool_probe.py` | 수신 메시지의 `text.untrusted_content`를 확인하고 기존 상태와 판정 코드를 검사한다. |
| `scripts/builder_mcp_smoke.py` | 단일 MCP 텍스트 요약과 구조화된 결과의 기존 판정을 검사한다. |
| `handoff/r24-b-guard-worker.md` | 검증 결과와 통합 항목을 기록한다. |

## 보안 속성

| ID | 속성 | 테스트 |
| --- | --- | --- |
| LIVE-P775 | 빌더 MCP 메시지 수신은 텍스트 요약 한 개를 반환하고 본문과 원문 해시를 구조화한다. L3 읽기 이후 메시지 전송의 `deny / no_write_down` 판정을 유지한다. | `deploy/tests/test_result_guard.py::test_live_p775_guards_inbox_text_and_preserves_taint_denial` |

## 통합 시 확인 사항

- `deploy/Dockerfile`의 명시적 COPY 목록과 적용되는 Docker 컨텍스트 허용 목록에 `deploy/result_guard.py`를 포함한다. 작업 A의 `deploy/tool_text.py`도 이미지에 포함한 뒤 목록과 호출을 함께 검증한다.
- 통합 브랜치의 `security/properties.md`와 인계 색인에 LIVE-P775와 이 보고서를 반영한다.
- 메시지 본문은 `messages[].text.untrusted_content`와 `messages[].args.text.untrusted_content`에서 읽는다. `content_sha256`은 정제 전 본문을 기준으로 한다.

## 테스트 결과

- 지정한 전체 deploy 테스트는 171건 통과, 1건 실패했다. `test_dockerfile_copy_imports`의 복사 목록에 새 모듈이 빠져 빌더 초기화에서 import 오류가 발생했다.
- 이미지 COPY 검사 한 건을 제외한 deploy 테스트 재실행에서 171건이 통과했다.
- 임시 이미지 디렉터리에 `deploy/result_guard.py`를 추가해 기존 이미지 import 검사를 실행했고 1건 통과했다.
- 최종 코드의 LIVE-P775, 메시지 문구, 인증 프로브 집중 검증은 7건 통과했다.
- 루프백 MCP 스모크는 기본 이름과 밑줄 별칭에서 각각 통과했다. 두 실행 모두 달력 읽기 판정은 `allow / ok`였다.
- 텍스트 JSON 대체 경로, 오류 요약의 원문 격리, 키 정제 후 충돌 보존을 확인했다.
