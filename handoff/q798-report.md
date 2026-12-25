보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/builder_rehearsal_1207.sh` | 로컬 점검 순서, 기록한 PID만 종료, 루프백 호출, 부모 환경의 자격 값을 넘기지 않음, 출력에 토큰이 없는지 |
| `handoff/builder-rehearsal-1207.md` | 코드 점검 13항, 실행 결과, 실패 두 줄, 2026-12-07부터 2026-12-11 요일 |
| `gateway/tests/test_builder_rehearsal_1207.py` | `--list` 고정 순서, 잘못된 옵션의 종료 코드 2, 달력 요일 |
| `security/properties.md` | LIVE-P645 정의와 시험 노드 |
| `handoff/q798-report.md` | 기준 커밋, 검증 명령, 단계 커밋 |

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`다. 이 커밋은 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 동결일은 2026-12-09다. 브랜치는 `q798-builder-freeze-rehearsal-1207`이다. push는 하지 않았다.

로그인, 배포, 키 등록, 외부 전송은 하지 않았다. 제품 코드 `gateway/gateway`와 기존 시험의 기대값, M1 18단계 감사 루트, 공식 S1~S3 핀은 유지했다. 주인 확인과 서명은 채팅 도구로 바꾸지 않았다. 신원은 연결 토큰 표에서 읽고 모사 응답에 토큰을 싣지 않는다.

## 실행 결과

`--json` 실행은 2026-12-04 17:09:07 KST에 시작해 2026-12-04 17:09:24 KST에 끝났다. 종료 코드는 1이다. 직전 사람 읽기 출력과 이름·판정이 같다. 표는 `handoff/builder-rehearsal-1207.md`에 있다.

통과 11행, 실패 2행이다.

git-build-deploy는 deploy 폴더 컨텍스트에 Dockerfile의 COPY 원본이 없어 `copy-sources=fail`이다.

mcp-conformance는 별칭을 끈 도구 이름 13개가 점을 포함해 `tool_names`에서 실패했다. `dots`와 `invalid`는 13이다.

이 두 실패의 제품 코드는 고치지 않았다.

임시 포트의 도구 목록은 기본 13개, 시연 도구를 켠 실행은 19개다. `/agent/v1/run` 모사 입력 `일정`은 두 실행 모두 `판정=allow 사유=ok`다. `GET /link/audit`는 200이다.

## 검증

| 실행 | 관측 결과 |
| --- | --- |
| `python -m pytest gateway/tests/test_builder_rehearsal_1207.py -q -n 4` | 3개 통과. Python은 `/home/box/gate-venv-t/bin/python`이다. |
| 같은 인터프리터로 속성 경로·표 형식·노드·문서 ID·설계 참조 시험 | 통과. |
| `gateway/tests/test_scripts_help.py`, `test_docs_whitespace.py`, `test_handoff_links_exist.py`, `test_report_headers.py`와 예행 연습 시험 | 8개 통과. |
| `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | OVERALL PASS. pytest 1732 passed, 0 failed, 1 skipped, 0 errors. mutants 단계는 SKIP이다. |

제품 코드 `gateway/gateway`를 바꾸지 않아 변이 검사 대상이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 단계 커밋

| SHA | 변경 |
| --- | --- |
| `8307104066cb10da98c8832df0faf308016f9e3c` | 보고서 초안 |
| `753c23b6f3a79d5d11921ef68cceca1e854d88fd` | 예행 연습 스크립트 |
| `670a24d52ad62e7ccd9d2703af5e695165d7d19f` | 결과 문서, LIVE-P645, 시험 |
| `cf1d3105bb13e0730d7ea30b3129a7ed40282b02` | 검증 결과 보고서 |
