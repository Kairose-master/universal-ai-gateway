보안 감사 대상

| 변경 파일 | 감사자가 확인할 지점 |
| --- | --- |
| `scripts/mcp_conformance_check.py` | 루프백 리스너, 합성 토큰 격리, 401 응답 비교, 출력 필드 |
| `gateway/tests/test_mcp_conformance_check.py` | 재실행 일치, 토큰 미출력, 확인된 호환 결함의 strict xfail |
| `handoff/mcp-conformance.md` | 로컬 실행 방법과 종료 코드 |
| `security/properties.md` | LIVE-P617과 시험 노드 |
| `handoff/q770-report.md` | 관측값, 해석, 재현 근거 |

작업 기준 `integration/r21`은 `b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398`이며 `f10a873`을 포함한다. 작업 시작 시 `wt-r21` HEAD는 `75200ad4fdb693df9dfb24eed868fa908142738f`이다. 동결일은 2026-12-09다.

## 점검 항목

12월 4일 공급자 가이드의 MCP Server, 릴리즈, 릴리즈 Endpoint 호출 문서를 읽었다. 직접 등록은 Dockerfile과 브랜치를 지정한 Git 빌드 또는 이미지 등록을 쓰며 환경 변수 10개, 시크릿 5개와 컨테이너 포트를 지정한다. 외부 연결은 공인 Streamable HTTP 주소에서 도구 목록을 읽고 인증 헤더를 최대 10개 설정한다. 도구 설명은 에이전트가 읽으며 가이드는 명확한 한국어를 요청한다. 릴리즈 검수와 배포는 각각 별도 단계이며 릴리즈 Endpoint 문서의 Agent POST 예시는 호출 경로와 인증 헤더를 구별한다.

| 항목 | 근거 | 로컬 요청과 관측값 |
| --- | --- | --- |
| 초기화와 연결 식별 | 조사 2절·Q2, MCP 어댑터 세션 관리자 | 초기화 200, 프로토콜 2025-06-18, 세션 헤더 있음, 서버 버전 빈 문자열이다. |
| 표준 경로와 끝 슬래시 | 조사 2절·H6, 빌더의 경로 허용 집합 | 인증된 초기화는 `/mcp`에서 200, `/mcp/`에서 404다. |
| 이름·설명 | 조사 Q8, MCP 어댑터 도구 명세와 별칭 미들웨어 | 두 모드 모두 13개와 빈 설명 0개다. 기본은 위반 및 점 포함 각각 13개, 별칭은 각각 0개다. |
| OPTIONS | 조사 Q12, MCP 어댑터 인증 | 브라우저 선요청은 401이고 CORS 허용 헤더가 없다. |
| HEAD | 조사 2절, 빌더의 HEAD 처리 | `HEAD /healthz`는 200이고 본문이 비어 있다. |
| 토큰 실패 | 조사 2절, MCP 어댑터 인증 | 누락과 오입력 모두 401이고 동일한 일반 오류 JSON을 반환한다. |
| 전송 형식 | 조사 H7·Q2, MCP 어댑터와 별칭 미들웨어 | POST 초기화와 목록 응답이 모두 SSE다. |
| 호스트 검증 | 조사 H3, 빌더 진입점의 HostCheck | 기본 허용 목록 밖 Host를 넣은 루프백 요청은 400이다. |

## 실행 결과

| 실행 | 첫 실행 | 두 번째 실행 | 종료 코드 | JSON 바이트 일치 |
| --- | ---: | ---: | ---: | --- |
| 기본 텍스트 | 1.035초 | — | 1 | — |
| 별칭 텍스트 | 0.905초 | — | 0 | — |
| 기본 JSON | 1.339초 | 1.014초 | 1 | 일치 |
| 별칭 JSON | 0.983초 | 1.012초 | 0 | 일치 |

`python scripts/mcp_conformance_check.py`

```text
별칭 꺼짐
WARN initialize {"http": 200, "protocol_matches": true, "server_version_present": false}
PASS session_header {"present": true}
PASS tools_list {"count": 13, "http": 200, "initialized_http": 202}
FAIL tool_names {"dots": 13, "invalid": 13}
PASS tool_descriptions {"empty": 0}
WARN trailing_slash {"canonical_http": 200, "slash_http": 404}
WARN options {"cors": false, "http": 401}
PASS head_healthz {"empty_body": true, "http": 200}
PASS auth_401 {"generic": true, "identical": true, "missing_http": 401, "wrong_http": 401}
PASS transport {"initialize": "SSE", "tools_list": "SSE"}
PASS host_check {"http": 400}
```

`python scripts/mcp_conformance_check.py --alias`

```text
별칭 켜짐
WARN initialize {"http": 200, "protocol_matches": true, "server_version_present": false}
PASS session_header {"present": true}
PASS tools_list {"count": 13, "http": 200, "initialized_http": 202}
PASS tool_names {"dots": 0, "invalid": 0}
PASS tool_descriptions {"empty": 0}
WARN trailing_slash {"canonical_http": 200, "slash_http": 404}
WARN options {"cors": false, "http": 401}
PASS head_healthz {"empty_body": true, "http": 200}
PASS auth_401 {"generic": true, "identical": true, "missing_http": 401, "wrong_http": 401}
PASS transport {"initialize": "SSE", "tools_list": "SSE"}
PASS host_check {"http": 400}
```

| 판정 | 원인 | 영향 | 권장 조치 |
| --- | --- | --- | --- |
| WARN 초기화 | MCP 어댑터가 SDK 서버에 버전을 지정하지 않아 `serverInfo.version`이 빈 문자열이다. 프로토콜 버전 2025-06-18과 도구 기능은 확인됐다. | 서버 버전으로 진단하거나 호환성을 분기하는 클라이언트에 버전 정보가 없다. | 릴리즈에서 정한 서버 버전을 SDK에 명시한다. |
| FAIL 기본 도구 이름 | 기본 목록의 이름 13개에 모두 점이 있다. 별칭 변환 뒤에는 위반 0개다. | 지정된 문자 집합을 적용하는 클라이언트가 기본 이름을 등록하거나 호출할 수 없다. | 해당 클라이언트와 연결할 때 `BUILDER_TOOL_NAME_ALIAS=1`로 목록을 제공한다. |
| WARN 끝 슬래시 | 빌더 허용 집합에는 `/mcp`만 있고 하위 어댑터는 끝 슬래시를 제거한 뒤 비교한다. | 끝 슬래시를 덧붙이는 클라이언트의 초기화가 404로 끝난다. | 연결 URL은 `/mcp`로 지정한다. 두 경로를 지원할 때 동일한 인증·별칭 처리를 검증한다. |
| WARN OPTIONS | 무인증 선요청에 기존 Bearer 인증이 적용되어 401이고 CORS 허용 헤더가 없다. | 브라우저의 교차 출처 POST가 선요청에서 막힌다. 서버 간 요청에는 이 선요청이 없다. | 브라우저 지원이 필요하면 허용 출처·메서드·헤더와 세션 헤더 노출 범위를 감사한 뒤 선요청 정책을 정한다. 실제 MCP 요청에는 기존 인증을 적용한다. |

조사 2절의 HEAD 404는 현재 기준에서 HEAD 200 및 빈 본문으로 확인됐다. H3은 기본 허용 목록 밖 Host가 400으로 거부됐다. H7은 POST 응답이 실제 SSE 프레임을 담는 점까지 확인했다. GET 구독의 연결 한도와 유휴 만료는 이 실행 범위 밖이다. 공급자 가이드에서 Streamable HTTP 요구를 확인했으며 특정 클라이언트의 세션 헤더 처리와 SSE 수신은 로컬 클라이언트로 재현한 범위까지 확인했다. 설명 검사는 빈 문자열과 공백만 있는 문자열을 센다. 가이드의 한국어 설명 품질은 코드 검토 항목이다.

사용자 가이드의 MCP 사용 및 내부 연결 문서는 연결 상태와 목록 이름을 확인하도록 안내하며 마켓플레이스 API 키 헤더로 `x-api-key`를 지정한다. 이번 점검에서 직접 띄운 빌더 표면은 기존 `Authorization: Bearer` 계약을 사용했다. 두 모드의 목록 응답에서 설명 13개 모두에 한글이 들어 있었다.

## 시험과 감사 핀

| 확인 | 결과 |
| --- | --- |
| `cd gateway && python -m pytest tests/test_mcp_conformance_check.py tests/test_scripts_help.py -q` | 통과. 4건 통과, 알려진 호환 차이 4건 strict xfail. |
| `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py` | 위 두 시험과 함께 4개 워커로 실행해 통과했다. |
| `scripts/ci_gate.sh --only pytest` | 통과. 1660건 통과, 1건 건너뜀, 34건 xfail, 106.25초. |
| M1 18단계 핀 | 기존 시드 42 재현 시험과 18단계 핀 비교 시험이 통과했다. |
| 공식 S1~S3 q94 핀 | `scripts/ci_audit_roots.py`에서 3개 루트가 모두 일치했다. |

첫 전체 검사는 격리 과정에서 사용자 네임스페이스가 루트 디렉터리 소유 UID를 바꿔 표시했다. 기준 복제본과 작업 사본에서 실패 26건 및 오류 35건의 시험 노드가 동일했다. 재실행은 파일 소유권과 실행 UID를 보존하며 루프백만 있는 네트워크 네임스페이스를 사용했고 전체 pytest가 통과했다.

제품 코드와 기존 시험 기대값에 변경이 없어 변이 검사는 필요하지 않다. 배포, 계정 연결, 외부 연결과 push도 수행하지 않았다.

## 커밋

| 범위 | 커밋 |
| --- | --- |
| 보고서 초안 | `b1ff042` |
| 점검기 최초 구현 | `d3d99a7` |
| 임시 SQLite 격리 | `efa2989` |
| 초기화 버전 판정 | `6981b6f` |
| 실행 결과와 결함 | `da67f5f` |
| 시험과 LIVE-P617 | `52e35a3` |
| 사용법 | `7510ce1` |
| 전체 검사에서 확인한 작업 트리 | `b6872b435df0f41e840e6215af368c08f7411d1f` |
| 최종 검증 결과를 담은 보고서 | `0e4ecbf504b3df49bf1175ac9f6e60668d5f9f22` |
