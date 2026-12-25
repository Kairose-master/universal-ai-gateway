# 12/7 첫 릴리스 전 빌더 점검 예행 연습

기준 커밋은 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 작업 시작 시 `integration/r21`이 이 값이다. 동결일은 2026-12-09다. 스크립트는 `scripts/builder_rehearsal_1207.sh`다. 로그인, 배포, 키 등록, 외부 전송은 하지 않았다. 띄운 프로세스는 그 PID만 종료했다.

`--json` 실행은 2026-12-04 17:09:07 KST에 시작해 2026-12-04 17:09:24 KST에 끝났다. 종료 코드는 1이다. 직전 사람 읽기 출력의 이름과 판정이 이 표와 같다. JSON에 토큰, Bearer, 토큰 표 경로, 로컬 모사 키 문자열은 없다.

## 12/7 이전 코드 점검

1. Agent 플로우 안내서의 광장 도구 이름 여섯 개, curl 자리 표시자, 사용자 확인 대기 표시를 `scripts/builder_agent_guide_check.py`로 확인한다.
2. 오픈 안내문에 적힌 `python scripts/`·`bash scripts/` 명령의 파일과 `--help`, 자리 표시자 밖 http 주소를 `scripts/builder_open_guide_check.py`로 확인한다.
3. 호스팅 런북의 환경 변수 표와 자격 증명 형태를 `scripts/builder_hosting_runbook_check.py`로 확인한다.
4. Git 소스 빌드의 저장소 루트 컨텍스트를 `scripts/builder_git_build_check.py --context root`로 확인한다.
5. Git 소스 빌드의 deploy 폴더 컨텍스트를 `scripts/builder_git_build_check.py --context deploy`로 확인한다.
6. MCP·데모 표면의 로컬 기동, 헬스, 엔드포인트, 시드 42 감사 루트 재실행, 초기화, 자식 종료를 `scripts/builder_prep_check.py`로 확인한다.
7. 인증된 Streamable HTTP의 초기화, 도구 목록, 일정 읽기를 `scripts/builder_mcp_smoke.py`로 확인한다.
8. MCP 클라이언트 호환을 `scripts/mcp_conformance_check.py`로 확인한다. 이름 규칙, 끝 슬래시, 인증 실패 본문, Host 허용 목록이 대상이다.
9. 임시 포트의 Streamable HTTP에서 도구 목록을 한 번 읽는다. 기본 mcp 표면의 도구는 13개이고 시연 도구는 0개다.
10. 같은 서버에 `scripts/builder_run_mimic.py`를 붙여 `/agent/v1/run`에 입력 `일정`을 한 번 보낸다. 호출 클라이언트는 `scripts/builder_endpoint_call.py`이고 주소는 `http://127.0.0.1`이다.
11. `BUILDER_DEMO_TOOLS=1`과 `BUILDER_LINK_ROUTES=1`을 켠 mcp 표면을 한 번 띄운다. 시연 도구 6개가 목록에 있고 전체는 19개다.
12. 같은 기동에서 `/agent/v1/run` 모사 호출을 한 번 더 실행한다.
13. 같은 기동에서 `GET /link/audit`를 한 번 호출한다. 상태 200, HTML, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`를 확인한다. 본문에 폼과 스크립트와 연결 토큰이 없다.

## 실행 결과

| 순서 | 이름 | 결과 | 내용 |
| --- | --- | --- | --- |
| 1 | agent-guide | PASS | |
| 2 | open-guide | PASS | |
| 3 | hosting-runbook | PASS | |
| 4 | git-build-root | PASS | |
| 5 | git-build-deploy | FAIL | copy-sources=fail |
| 6 | prep-check | PASS | |
| 7 | mcp-smoke | PASS | |
| 8 | mcp-conformance | FAIL | FAIL tool_names {"dots": 13, "invalid": 13} |
| 9 | tools-list | PASS | 도구 13 시연 0 |
| 10 | run-mimic | PASS | 판정=allow 사유=ok |
| 11 | demo-link-tools | PASS | 도구 19 시연 6 |
| 12 | demo-link-mimic | PASS | 판정=allow 사유=ok |
| 13 | demo-link-audit | PASS | GET /link/audit 200 |

종합은 FAIL이다. 통과 11행, 실패 2행이다.

## 실패 원인

git-build-deploy: deploy 폴더 컨텍스트에는 Dockerfile의 COPY 원본인 `gateway/`, `deploy/builder_app.py`, `deploy/requirements.lock`이 없다.

mcp-conformance: 별칭을 끈 기본 도구 이름 13개가 점을 포함해 이름 규칙을 통과하지 못한다.

이 두 항목의 제품 코드는 고치지 않았다.

## 사용자 확인 대기 달력

일정은 `handoff/builder-deploy-plan.md`의 12/7 첫 릴리스, 12/8 배포, 12/9 동결에 맞춘다. 비밀번호는 사용자만 설정한다.

| 날짜 | 요일 | 배치 |
| --- | --- | --- |
| 2026-12-07 | 월요일 | 비밀번호 설정, 로그인, 운영자 질문 |
| 2026-12-08 | 화요일 | 배포 단추, 키 등록 |
| 2026-12-09 | 수요일 | 코드 동결 |
| 2026-12-10 | 목요일 | 시연 영상 |
| 2026-12-11 | 금요일 | 기획서, 영상 링크, 운영 엔드포인트 제출 |

2026-12-07 월요일에 초대 메일에서 비밀번호를 설정하고 Builder에 로그인한다. 같은 날 운영자에게 빌드 컨텍스트, 헬스체크 경로, 도구 이름 규칙, 호출자 신원 전달, 검수 소요 시간, 심사 접근 방식을 묻는다. 2026-12-08 화요일에 검수가 끝난 릴리스의 배포 단추를 누르고 API 키를 등록한다. 키 값은 문서와 저장소에 남기지 않는다. 2026-12-09 수요일은 코드 동결이다. 2026-12-10 목요일에 시연 영상을 찍는다. 2026-12-11 금요일 15:00까지 기획서, 영상 링크, 운영 엔드포인트를 제출한다.
