보안 감사 대상

변경 파일: `mesh/mcp_adapter.py`, `mesh/README.md`, `mesh/tests/test_mcp_approval_file.py`, `security/properties.md`, `handoff/q493-report.md`.

기준은 `integration/r21`의 `716bcf87af874d5d11192bd011215510dfc3f6b6`(r22 묶음 2 병합 뒤)이다. 작업 브랜치는 `q493-mcp-approval-file-perms`다. push하지 않았다.

## 감사 지점

`declass_commit_body`는 `approval_file`을 `_load_approval_file`로 읽는다. 검사가 어긋나면 `_ApprovalRejected`이고, `invoke_tool`은 `{"reason_code": "bad_request"}`를 돌려준다. `is_error`는 True다. 예외 인수는 비어 있고 응답에 경로와 파일 내용은 없다. 이 경로에서 `mesh.mcp_adapter.call`은 실행되지 않는다.

1. `MESH_APPROVAL_DIR`에 값이 있으면 `path.resolve()`가 `Path(MESH_APPROVAL_DIR).resolve()` 아래인 파일만 진행한다. 폴더 경로 자신, `..`로 폴더 밖을 가리키는 경로, 폴더 이름에 접두만 같은 경로는 거절한다. 변수가 없거나 빈 문자열이면 이 포함 검사는 생략하고 아래 파일 조건만 적용한다.
2. `os.lstat`에서 심볼릭 링크를 거절한다. 일반 파일이고 `st_uid == os.getuid()`이며 `st_mode & 0o077 == 0`이고 `st_size <= 65536`인 파일만 연다.
3. 열기 플래그는 `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`다. `fstat`으로 같은 조건을 다시 확인하고, 읽은 바이트가 65536을 넘으면 거절한다.
4. 통과한 문서가 JSON 객체이면 `proposal_hash`, `approval`, `approval_sig`를 읽고, 본문의 `proposal_hash`는 도구 인자 값으로 둔 뒤 개인 노드 `POST /v1/private/declassify/commit`으로 보낸다. JSON 객체가 아니면 응답은 `invalid_tool_input`이고 노드 호출은 0건이다.
5. `mode & 0o077 == 0`이므로 0400과 0600은 이 권한 조건을 통과한다. `mesh.owner_cli sign-declass`는 `write_private_json`으로 0600 파일을 쓴다.
6. 없는 경로는 `lstat` 실패로 `bad_request`다.
7. 부모 디렉터리의 소유와 권한은 이번 검사 범위 밖이다.

남의 소유 시험은 이 프로세스의 `chown`이 `EPERM`이라 `os.lstat` 결과의 `st_uid`를 65534로 바꿔 비교한다. 비교 기준은 `os.getuid()`다.

## 시험

| 시험 | 속성 | 확인 |
|---|---|---|
| `test_live_p280_group_or_other_mode_is_bad_request` | LIVE-P280 | 0644 파일은 `bad_request`다. 승인 폴더 안이어도 같다. 개인 노드 호출은 0건이다. |
| `test_live_p281_symlink_is_bad_request` | LIVE-P281 | 0600 일반 파일을 가리키는 심볼릭 링크는 `bad_request`다. 개인 노드 호출은 0건이다. |
| `test_live_p282_other_owner_is_bad_request` | LIVE-P282 | `st_uid`가 현재 사용자와 다른 0600 파일은 `bad_request`다. 개인 노드 호출은 0건이다. |
| `test_live_p283_over_64kib_is_bad_request_and_exact_limit_is_read` | LIVE-P283 | 65537바이트는 `bad_request`이고 호출은 0건이다. 65536바이트 JSON은 개인 노드로 간다. |
| `test_live_p284_absolute_path_outside_approval_dir_is_bad_request` | LIVE-P284 | 승인 폴더 밖 절대 경로와 `approvals-extra` 접두 경로는 `bad_request`다. 호출은 0건이다. |
| `test_live_p285_dotdot_outside_approval_dir_is_bad_request` | LIVE-P285 | `승인폴더/../outside.json`은 `bad_request`다. 호출은 0건이다. |
| `test_live_p286_rejection_body_is_reason_code_only` | LIVE-P286 | 거절 응답은 `{"reason_code": "bad_request"}`다. 경로 토큰과 파일 본문 토큰은 응답에 없다. |
| `test_live_p287_without_approval_dir_owner_file_is_sent` | LIVE-P287 | 변수가 없을 때 0600과 0400 파일은 개인 노드 `declassify/commit`으로 간다. |
| `test_live_p288_file_inside_approval_dir_is_sent` | LIVE-P288 | 승인 폴더 아래 0600 파일과 폴더 안에 남는 `..` 경로는 개인 노드로 간다. |
| `test_live_p289_sign_declass_file_repeats_audit_root` | LIVE-P289 | `sign-declass`가 쓴 0600 파일로 커밋은 200 `allow`다. 시드 42, `run_id` `m1`로 두 번 실행하면 노드별 감사 루트와 허용 응답이 같다. |

같은 시드로 두 번 돌리는 시나리오 시험은 LIVE-P289 하나다. 정의는 `security/properties.md`의 LIVE-P280~LIVE-P289다.

기존 `mesh/tests/test_mcp_adapter.py`의 기대값은 그대로다. `mesh/shared_node.py`와 그 밖 `mesh/*.py`는 수정하지 않았다.

## 실행

- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_mcp_approval_file.py -q -n 4` → 10 passed
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest mesh/tests -q -n 4` → 56 passed
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` → pytest PASS, 1464 passed, 0 failed, 1 skipped, 0 errors

`gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`는 실행하지 않았다. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. `mesh/tests` 통과로 그 핀 시험은 유지된다.

구현 커밋: `91e5ad394b6981a704e61ff2ac425ec53a9f5f4a`
