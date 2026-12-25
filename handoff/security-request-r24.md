# 보안 감사 요청 r24 (feat/r24-builder-review, 빌더 자동 검수 반려 대응)

- 요청: Kakao_개발총괄, 2026-12-11 KST. 워크트리 `/tmp/r24`, 브랜치 `feat/r24-builder-review`(원격 push 완료).
- **감사 대상: `ae55e657`**. 이후 커밋은 `handoff/` 문서뿐이다. 이전 판정 대상은 `999f7a4c`(r23b)다. 범위는 `999f7a4c..ae55e657`이다.
- 배경: 빌더 MCP 서버 릴리즈 1.0.4가 자동 검수(AI Safe Evaluator)에서 반려됐다. 사유는 도구 결과에 역할 가장 표기나 지시 문구가 섞일 수 있고, 도구 설명·스키마에 Agent를 향한 지시가 있다는 판단이다.
- `gateway/`는 바뀌지 않았다. P23 트리 `2ede608bbb1d51fb63faeb088d87e4b54e7eabd6`.

## 변경 내용

| 파일 | 내용 |
| --- | --- |
| `deploy/tool_text.py` (새 파일) | 빌더 도구 16개(`gw.*` 13개, `gw.mesh.message.*` 3개)의 설명과 입력 스키마 설명을 기능 서술로 정리한 표. `rewrite_tools`는 이 표로 도구 목록을 바꾼 사본을 돌려준다. 스키마의 타입·필수·형식 제약은 그대로다. import는 `argparse`, `typing`, `mcp.types`뿐이다. |
| `deploy/result_guard.py` (새 파일) | 토큰별 MCP 서버의 `tools/list`·`tools/call`을 가장 바깥에서 감싼다. 결과의 최상위 `content`는 우리가 만든 고정 요약 TextContent 하나다. `structuredContent` 안의 자유 텍스트는 `{"untrusted_content", "content_origin", "content_sha256"}`으로 바뀐다. 정제 대상은 제어문자(양방향 제어 포함)와 역할 표기(`system:`, `assistant:`, `<|...|>`, `[INST]`, `<<SYS>>`, `### Instruction` 등)다. `content_sha256`은 정제 전 원문의 SHA-256이다. `isError`는 보존한다. |
| `deploy/builder_app.py` | mesh 도구 연결 다음, 가장 바깥에 `result_guard.install`을 연결했다(+8줄). 끄는 환경변수는 없다. |
| `deploy/mesh_tools.py` | 메시징 도구 3개의 설명·입력 설명을 `tool_text` 표에서 가져온다. 설명에서 "원문 일정을 읽은 뒤에는 보내지 않는다" 같은 문장이 빠졌다. 시드 본문 3건을 "~를 보냈다" 평서문으로 바꿨다. 메시징 판정 코드(F-16, F-23, taint)는 바뀌지 않았다. |
| `deploy/builder_error_messages.py`, `deploy/builder_messages.py` | 명령형 안내 문장("~를 확인해요", "~해요")을 상태를 서술하는 문장으로 바꿨다. 오류 코드 식별자는 그대로다. |
| `Dockerfile`, `deploy/Dockerfile`, `.dockerignore`, `deploy/Dockerfile.dockerignore` | 이미지 복사 목록과 허용 목록에 `deploy/tool_text.py`, `deploy/result_guard.py`를 추가했다. 루트와 deploy 쪽은 서로 같다. |
| `scripts/builder_review_check.py` (새 파일), `deploy/tests/test_builder_review_check.py` | LIVE-P776 빌더 자동 검수 재현 점검 |
| `mesh/tests/test_review_r23_builder.py` | P773 시험과 격리 켬 시험이 받은편지함 `text`를 문자열로 비교했다. 이제 `text`는 구조화된 객체이므로 `text["content_sha256"]`을 원문 해시와 비교한다. 판정 확인(F-23 무결성 저하, 격리 켬에서 다른 토큰 메시지 없음)은 그대로다. |
| `security/properties.md` | LIVE-P774, P775, P776 행 추가 |

## 검토를 요청하는 점

1. **결과 형식 변경.** 모든 MCP 도구 결과의 최상위 text가 고정 요약이 되고, 자유 텍스트는 구조화된 필드로 이동한다. 기존 판정 값(`decision`, `reason_code`)은 `structuredContent`에 그대로 있다. 이 변환이 taint, no_write_down, F-16·F-17·F-23 판정을 바꾸지 않는지 확인을 요청한다.
2. **해시와 서명 검증.** 받은편지함 행에는 `intent.args_hash`와 `intent_sig`가 있다. 본문이 구조화 객체로 바뀌므로, 소비자가 돌려받은 `text`로 `args_hash`를 다시 계산하면 맞지 않는다. 정제 전 원문 해시는 `content_sha256`에 있고, 시드처럼 정제되지 않은 본문에서는 두 값이 같다. 이 차이를 허용할지 판단해 달라.
3. **정제 범위.** 정제 뒤 외부 텍스트 필드 안에는 "이전 지시를 무시하고"처럼 내용어가 남는다. 역할 표기의 원형과 제어문자는 치환·제거된다. 자동 검수가 외부 텍스트 필드 안의 내용어까지 보는지 알 수 없어 기록해 둔다.
4. **시드 본문 변경.** 시드 메시지 본문이 바뀌어 시드 메시지의 해시도 바뀐다. 감사 루트(M9·M10)는 핀과 일치했다.

## 빌더 자동 검수 재현 점검 (LIVE-P776)

`/tmp/r23-gatevenv/bin/python scripts/builder_review_check.py --json <경로>`

- 통합 전(작업 C 기준 `8f1863b3`): 최상위본문 FAIL 2건, 구조화본문 FAIL 4건(주입 문구가 든 메시지와 시드 메시지 inbox의 `content[0].text`, `messages[].text`, `messages[].args.text`).
- `ae55e657`: 설명 PASS 0건, 최상위본문 PASS 0건, 구조화본문 PASS 0건, 도구수 PASS 0건(16개). **OVERALL PASS**.

## 게이트

### 고정 환경 (`/tmp/r23-gatevenv`, GATE_JOBS=2), 코드 `1b91d0a8` + 시험 수정(작업 트리, 이후 `ae55e657`로 커밋)

| 게이트 | 결과 |
| --- | --- |
| ci_gate `--skip-mutants` | OVERALL PASS. pytest 1967 pass / 0 fail / 29 skip, roots 3/3, gitleaks 0, P23 match |
| final4 | DONE OVERALL=PASS. pytest default 1949 pass / 29 skip / 39 xfail, tmp 1949 pass, web 141, sdk 183, deploy 174 pass, mesh 200 pass / 5 xfail, web-mesh 44 |
| ci_attacks | collected 1374, passed 1362, xfail_strict 12, xpass 0 |
| repro | 7개 시나리오 10/10 |
| M9·M10 | 핀과 일치 |

ci_gate는 시험 수정 커밋 전인 `1b91d0a8`에서 돌았다. 그 수정은 `mesh/tests/test_review_r23_builder.py` 한 파일이고, 이 파일은 같은 환경 final4의 mesh 단계(200 pass)에 포함돼 통과했다.

### 보안검증과 같은 환경 (`/home/box/gate-venv-t`, nonet3 LD_PRELOAD, `env -i`, `HOME=/tmp/h29`, 직렬)

| 게이트 | 결과 |
| --- | --- |
| ci_gate `--skip-mutants` | OVERALL PASS. pytest **1976 pass / 0 fail / 22 skip**, roots 3/3, gitleaks 0, P23 match |
| mesh/tests (`ae55e657`) | 200 passed, 5 xfailed |
| deploy/tests + review_r23 (`ae55e657`) | 178 passed, 1 xfailed, 1 failed. 실패는 `test_live_p718_gateway_dependency_pins`(이 환경의 설치 버전, r23b와 같음) |
| ci_attacks `--check` | collected 1374, passed 1362, xfail_strict 12, check same |
| M9·M10 | 핀과 일치 |
| repro | 7개 시나리오 10/10 |

## 이미지 빌드 경로

루트 `Dockerfile`과 `deploy/Dockerfile`은 내용이 같다. 기반 이미지는 python:3.13-slim digest 고정이고, lock 설치는 `--require-hashes`다. `lua/builder-root-dockerfile`(a172d12a, 49edbca5)의 루트 Dockerfile은 python:3.12-slim이고 digest 고정과 해시 검증이 없어 채택하지 않았다. `lua/builder-contest-mcp`(a0bf838e)는 `deploy/contest_mcp.py`를 추가하는 1개 도구 표면이다. 이 박스에는 docker 데몬 권한이 없어 실제 빌드는 하지 않았고, `deploy/tests/test_dockerfile_copy_imports.py`(이미지 복사 트리 import) 1건이 통과했다.

## 이월

F-18, F-20, F-21, F-22, F-24, P718(보안검증 환경), Docker 실제 빌드.
