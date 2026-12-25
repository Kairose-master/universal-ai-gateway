진행 상태: 작업 완료, 전체 테스트 169개 통과·통합 조정 대상 3개 실패

## 원문 확인

게이트웨이 도구와 메시징 도구의 설명, 입력 스키마, 시연 문구와 공개 오류 문구를 확인했다. LIVE-P774는 전체 도구의 설명과 입력 스키마의 설명을 검사한다.

| 속성 ID | 검증 대상 | 테스트 |
| --- | --- | --- |
| LIVE-P774 | 빌더 도구 16개의 중립 문구, 스키마 구조 보존, 원본 보존 | `deploy/tests/test_tool_text.py` |

## 변경 파일과 이유

| 파일 | 변경 이유 |
| --- | --- |
| `deploy/tool_text.py` | 기본 게이트웨이 도구 13개와 메시징 도구 3개의 중립 설명을 등록했다. `rewrite_tools`는 스키마의 설명 문자열을 경로별로 바꾼 사본을 반환한다. |
| `deploy/mesh_tools.py` | 메시징 도구 설명과 입력 스키마 설명에 공통 문구를 적용하고, 시드 본문을 발송 사실을 서술하는 문장으로 바꿨다. |
| `deploy/builder_messages.py` | 시연 도구·입력 설명과 오류·링크 문구를 기능, 허용 형식, 상태를 설명하는 문장으로 바꿨다. `deploy/demo_tools.py`는 이 카탈로그를 사용한다. |
| `deploy/builder_error_messages.py` | 공개 오류의 후속 안내를 현재 상태와 처리 조건을 설명하는 문장으로 바꿨다. |
| `deploy/tests/test_tool_text.py` | LIVE-P774가 16개 도구와 입력 설명 전부, 스키마 구조, 원본 객체 보존, 미등록 도구 반환을 검증한다. |
| `handoff/r24-a-text-worker.md` | 변경 범위, 검증 결과, 통합 사항을 기록했다. |

## 통합 시 주의점

- 작업 B에서 메시징 도구까지 합쳐진 MCP 목록에 `rewrite_tools`를 연결한다. `TOOL_SPECS`의 15개 중 LIVE 전용 `gw.plan.prepare`, `gw.plan.load`를 제외한 13개와 메시징 3개가 등록 범위다.
- 루트와 `deploy/Dockerfile` 양쪽의 명시적 `COPY` 목록에 `deploy/tool_text.py`를 추가한다. `deploy/mesh_tools.py`가 이 모듈을 가져온다.
- 속성 목록에 위 LIVE-P774 행을 반영한다.
- 스키마의 형식 제약과 오류 코드, 시드의 발신·수신 비서, 스레드와 요청 ID를 유지했다. 시드 본문에 기반한 해시와 감사 루트는 새 본문을 반영한다.

## 기존 테스트의 통합 조정

| 테스트 | 필요한 조정 |
| --- | --- |
| `deploy/tests/test_link_routes.py::test_live_p619_confirm_pages` | 167·256행의 대기 문구를 `이 단계는 주인 확인을 기다리고 있어요.`로, 24행의 `_CLI` 기대값을 `주인 확인과 서명은 기존 명령줄 도구에서 진행돼요.`로 갱신한다. |
| `deploy/tests/test_link_routes.py::test_live_p619_confirm_real_pending` | 311행의 대기 문구 기대값을 `이 단계는 주인 확인을 기다리고 있어요.`로 갱신한다. |
| `deploy/tests/test_dockerfile_copy_imports.py::test_dockerfile_copy_imports` | 이미지의 `COPY` 목록에 새 모듈을 포함한다. |

## 검증 결과

- LIVE-P774 단독 실행에서 1개가 통과했다.
- `/tmp/r23-gatevenv/bin/python -m pytest deploy/tests -q -p no:cacheprovider` 실행에서 169개가 통과하고 3개가 실패했다. 실패 3개의 이름과 조정 위치는 위 표에 기록했다.
- `git diff --check`를 통과했다.
