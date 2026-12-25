# r23-w6 리뷰 발견 처리 보고서

- 워크트리: `/tmp/r23-w6-review`, 브랜치 `r23-w6-review`, 기준 `5af6c08d`
- 리뷰 원문: `/workspace/kakao-gateway/handoff/review-r23.md`
- `gateway/` 변경 없음(`git diff --stat origin/main -- gateway/` 빈 출력). `scripts/` 변경 없음.

## 항목별 결과

| 항목 | 처리 | 커밋 |
| --- | --- | --- |
| R23-1 | 수정안 a. `demo_tools.attach(app, gateway, resolver=None)`. resolver가 있으면 `mesh_tools._split`과 같은 규칙(`_gateway_of`)으로 세션 묶음 게이트웨이를 꺼내 `run_tool`을 부른다. `builder_app`은 격리 켬에서 `session_resolver.bundle`을 넘긴다. 시연 도구 응답 캐시(`_CACHE`)를 게이트웨이 객체별로 바꿨다. 세션 묶음 게이트웨이는 `run_id`가 같아서 run_id 키로는 세션 사이에 응답이 섞일 수 있었다. mcp 표면에서 `BUILDER_LINK_ROUTES=1`이고 `BUILDER_SESSION_ISOLATION`이 `0`이 아니면 기동을 거부한다. LIVE-P767 루프백 검사는 그 앞에서 그대로 돈다. 속성 LIVE-P772와 시험 `test_live_p772_demo_tools_use_session_bundle`을 더했다. 수정 전 코드에서는 이 시험이 실패함을 확인했다. | `9bd55902` |
| R23-2 | 문서화만 했다. 도구 설명 3개, `deploy/BUILDER.md` 메시징 절, `docs/builder.md`에 격리 켬·끔에서 메시지가 보이는 범위, 재연결 시 초기화, 세션마다 다시 들어가는 시드 메시지를 적었다. "다른 주인의 비서에게"는 "세션 노드의 다른 비서(assistant-B 등)에게"로 고쳤다. 구현하지 않은 이유: 인증된 토큰 하나가 주인 하나이므로 주인 A·B 토큰이 한 노드를 나누려면 인증과 무관한 그룹 식별자가 필요하고, 그 값을 아는 다른 심사위원이 같은 노드에 들어올 수 있다. | `db529719` |
| R23-3 | `BUILDER.md`와 P762에 "도구 경로 Intent 서명은 서버 대리 서명이며 비서 키 보유를 증명하지 않는다"를 적었다. 시드의 `op="seed"` 기록은 하지 않았다. | `a8babd75` |
| R23-4 | `mesh.verify_audit`와 `AuditChain.append`(`check_record`)에는 op 허용 목록이 없어 새 op를 받는다. 상승 때 `op=taint.lift, actor=gateway, key=owner, label=raised` 기록을 남긴다. P763 시험에 거부 기록 바로 앞에 이 기록이 있다는 단언과 그 감사 사본의 `verify_dir` 통과 단언을 더했다. | `121bf7b2`, `dbdb63e9` |
| R23-5 | `BUILDER.md`와 P763에 "mesh → 빌더 방향 taint 전파 없음"을 적었다. | `a8babd75` |
| R23-6 | `SessionBundle.retire()`가 `extras` 값 중 `_directory`가 있는 것에 `cleanup()`을 부른다. P761 시험에 밀려난 묶음의 메시징 디렉터리가 사라졌다는 단언을 더했다(수정 전 실패 확인). | `54f66009` |
| R23-7 | `BUILDER.md`의 `BUILDER_SESSION_MAX` 행과 P761에 "상한은 프로세스 전체에 하나, 밀려난 세션은 안내 없이 새 상태"를 적었다. P761이 상한 속성이라 P762~P765 대신 P761에 적었다. | `a8babd75` |
| R23-8 | 상승·감사 기록·`_save`를 `try`로 감싸고 실패하면 이전 taint로 되돌린 뒤 `node.deny(req, 500, "internal_error")`를 돌려준다. P763 시험에 `_save` 실패 사례를 더했다. | `0ef03228` |
| R23-9 | P766 문구를 "글자 분포 기반 하한 점검"으로 고치고 패턴 토큰이 통과할 수 있다는 한계를 적었다. 고정 문자열 통과 단언을 빼고 16자 블록(`abcdabcdabcdabcd`) 2회 반복 거부 사례를 더했다. 서로 다른 글자 16개 블록의 2회 반복(`0123456789abcdef`×2)은 지금 점검을 통과한다. 그래서 반복 블록 거부 사례에는 글자 종류가 적은 블록을 골랐다. `BUILDER.md`에 `token_urlsafe(32)` 이상 권장을 적었다. | `d224e20c` |
| R23-10 | `test_requirements_lock.py`에 `pins.keys() <= constraints.keys()`를 넣었다. P767 허용 사례 `test_live_p767_links_allow_loopback`(`127.0.0.1`, `::1`, `localhost`)을 더했다. | `ece7676b` |
| R23-11 | P760~P772를 `## 빌더 mcp 표면` 아래 `ID \| 속성 \| 시험` 표 하나로 번호 순서대로 모았다. P766 시험 칸에 두 함수 이름을 적었다. | `dffa5862` |
| R23-12 | `.dockerignore`와 `deploy/Dockerfile.dockerignore`에 `**/*token*.txt`, `.yaml`, `.yml`, `.env` 네 줄을 더했다. 두 파일은 바이트가 같다(`cmp`). | `6456a244` |
| 도움말 | `python -m deploy.session_isolation --help`가 사용법을 출력하고 종료 코드 0이다. import만으로는 부작용이 없다. `test_dockerfile_copy_imports`의 이미지 사본 명령에 이 호출을 더했다. | `6a5eb761` |

## 바꾼 파일

`.dockerignore`, `deploy/Dockerfile.dockerignore`, `deploy/BUILDER.md`, `deploy/builder_app.py`, `deploy/demo_tools.py`, `deploy/mesh_tools.py`, `deploy/session_isolation.py`, `deploy/tests/test_demo_tools.py`, `deploy/tests/test_dockerfile_copy_imports.py`, `deploy/tests/test_link_routes.py`, `deploy/tests/test_mesh_tools.py`, `deploy/tests/test_requirements_lock.py`, `deploy/tests/test_session_isolation.py`, `deploy/tests/test_token_policy.py`, `docs/builder.md`, `security/properties.md`, `handoff/r23-w6-review-report.md`.

기존 시험 조정:

- `deploy/tests/test_link_routes.py`의 `builder_env`에 `BUILDER_SESSION_ISOLATION=0`을 넣었다. 링크 경로가 격리 끔에서만 기동하기 때문이다.
- `deploy/tests/test_demo_tools.py`의 P618 시험 4개(`token_identity`, `no_effect_before_confirm`, `needs_other_owner`, `links_exclude_secrets`)는 기동 게이트웨이 상태를 직접 읽는다. 이 4개는 `BUILDER_SESSION_ISOLATION=0`으로 돈다. 격리 켬 경로는 P772가 본다.
- `test_builder_app.py`에서 격리를 끄고 돌던 두 시험은 그대로 두었다.

## 시험

- `/tmp/r23-gatevenv/bin/python -m pytest -q -p no:cacheprovider -n 2 deploy/tests`: 171 passed.
- `/tmp/r23-gatevenv/bin/python -m pytest -q -p no:cacheprovider -n 2 mesh/tests`: 195 passed, 4 xfailed (122초).
- `gateway/tests/test_properties_test_paths.py`, `test_design_docs_property_refs.py`, `test_x402_sheets_refs.py`: 26 passed.

## 남은 문제

- `gateway/tests/test_builder_git_build_check.py`(LIVE-P614) 3건은 이 환경에 docker가 없어 실패한다. `.dockerignore`를 바꾸기 전 커밋에서도 같은 결과였다.
- R23-1: 링크 경로 거부는 mcp 표면에만 적용했다. demo 표면은 세션 격리를 쓰지 않고 링크가 공식 기록(`official_reader`)을 읽으므로 그대로 두었다. 리허설 스크립트 `scripts/builder_rehearsal_1207.sh`의 demo 경로는 `BUILDER_SURFACE=mcp`, `BUILDER_LINK_ROUTES="$demo_links"`이고 격리 변수를 넘기지 않는다. 링크를 켜면 이제 기동이 거부된다. `scripts/`는 이 작업 범위 밖이므로 담당자가 `BUILDER_SESSION_ISOLATION=0`을 넘기거나 링크를 끄도록 바꿔야 한다. 리뷰의 "남은 확인"에 있는 리허설 demo 경로 1회 실행은 하지 않았다.
- R23-3: 시드 메시지를 감사에서 구별하는 `op="seed"` 기록이나 고정값 시험은 넣지 않았다.
- R23-5: inbox taint를 빌더 게이트웨이로 되돌리는 경로는 없다. 리뷰 제안의 "격리 끔에서 메시징 끄기"도 하지 않았다.
- R23-7: 토큰별 상한이나 `session_state_reset` 표시, 정리 로그는 넣지 않았다.
- R23-8: 감사 기록 뒤 `_save`가 실패하면 `taint.lift` 기록은 남고 메모리 taint는 되돌아간다. 그 바로 뒤에 `internal_error` 거부 기록이 남는다.
- R23-10의 나머지 두 지적(P763 격리 켬 분기의 받은편지함 빈 목록 단언이 항상 참인 점, P765 격리 켬 분기가 서버 시드 send로 연결을 확인하는 점)은 맡은 범위 밖이라 그대로 두었다.
