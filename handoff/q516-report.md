보안 감사 대상

변경 파일: `web/mesh/live.py`, `web/mesh/tests/test_live_map.py`, `web/mesh/tests/test_live_secret_file.py`, `security/properties.md`, `handoff/q516-report.md`.

## 감사 지점

작업 사본을 만든 때의 `integration/r21`은 `38fd1df87376bacf248d8d2c7f5c3234bb2b428a`다. `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`의 후손이고, 그 사이 변경은 `web/mesh/tests/test_reason_table.py`다. 보고서 작성 시점의 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`다. 작업 브랜치는 `q516-live-viewer-token-file-retry`다. 작업 사본은 `/workspace/kakao-gateway/wt-q516`다. push하지 않았다.

1. `web/mesh/live.py` `_read_secrets`(136–152행)는 바이트를 읽기 전에 `os.lstat`를 호출한다. `FileNotFoundError`이면 None을 반환하고 다음 후보로 간다. 그 밖 `OSError`와 조건 불일치는 `ValueError("viewer token file")`이다. `from None`으로 원인 예외의 파일명을 끊는다.
2. `_secret_meta_ok`(99–108행)는 일반 파일, 심볼릭 링크 아님, `st_uid == os.getuid()`, `st_mode & 0o077 == 0`, `st_size <= 65536`을 요구한다. 이 마스크를 통과하는 모드에는 0400, 0600, 0700이 있다. 0644와 0660은 거절된다.
3. `_read_secret_bytes`(111–133행)는 `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`로 연다. `os.fstat`으로 같은 조건을 다시 확인하고, 읽은 합이 65536바이트를 넘으면 `ValueError("viewer token file")`이다. 열기 실패도 같은 예외다.
4. JSON 객체 실패는 `ValueError("bundle json")`이고 `from None`이다. 디코드 문서가 예외 체인에 남지 않는다.
5. `resolve_bundle`(162–173행)의 후보는 묶음 경로, `viewer/`, 부모 `viewer/`의 `secrets.json`이다. 검사가 어긋난 후보가 있으면 검색을 멈춘다. 묶음 루트의 0644 `secrets.json`이 있으면 같은 묶음의 0600 `viewer/secrets.json`은 읽히지 않고 `/api/live-state`는 404다. 검사를 통과하고 `viewer.token`이 없으면 dict를 `clear`한 뒤 다음 후보로 간다. `hub/secrets.json`이 이 경우다. 폴러가 보관하는 비밀은 뷰어 토큰 문자열이다.
6. `http_response`(658–666행)는 그 `ValueError`를 잡아 404와 `{"error":"not found"}`를 반환한다. 이 바이트는 `MESH_BUNDLE`이 없을 때의 본문과 같다. 예외는 `LivePoller` 생성 중 `resolve_bundle`(524행)에서 나므로 폴러 스레드가 시작되지 않고 `live poll failed` 로그도 없다. 응답과 서버 표준 출력·표준 오류에 경로와 파일 내용은 없다. 폴러가 돌고 있고 성공한 관측이 없으면 `http_pair`(630–633행)가 503 `{"error":"live unavailable"}`을 반환한다.
7. 채팅 서버 `web/chat/server.py` `_serve_mesh`(454–458행)도 같은 `http_response`를 부른다. 파일 검사 실패는 그 함수 안에서 404로 바뀐다.
8. `web/mesh/tests/test_live_map.py`에서 바꾼 곳은 `_bundle`(170–176행)이다. `viewer/secrets.json`을 `os.open(..., 0o600)`으로 쓰고 `chmod(0o600)`한다. 토폴로지 `write_text`와 기존 단언은 유지된다.
9. LIVE-P402는 이 프로세스의 `chown`이 `EPERM`이라 `os.lstat` 결과의 `st_uid`를 65534 또는 65533으로 바꾼다. 모드·링크·크기·로그 시험은 서브프로세스 지도 서버와 부모의 모의 노드를 쓴다.
10. 제품 변경은 `web/mesh/live.py`다. `gateway/gateway`는 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.
11. M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. 같은 시드로 두 번 돌리는 시나리오 시험은 LIVE-P409 하나다. 시드 42, run_id `q516`, 개인 키 `tue-1000` 한 건을 두 디렉터리에서 실행하고 노드별 `audit_root`와 `records`를 비교한다.

## 시험

| 시험 | 속성 | 확인 |
| --- | --- | --- |
| `test_live_p400_group_or_other_mode_is_not_ready` | LIVE-P400 | 0644와 0660은 404 `{"error":"not found"}`다. 루트 0644와 viewer 0600이 같이 있어도 같다. 노드 요청은 0건이다. |
| `test_live_p401_symlink_is_not_ready` | LIVE-P401 | 0600 일반 파일을 가리키는 심볼릭 링크는 404다. 노드 요청은 0건이다. |
| `test_live_p402_other_owner_is_not_ready` | LIVE-P402 | `st_uid`가 `os.getuid()`와 다른 0600 파일은 404다. 노드 요청은 0건이다. |
| `test_live_p403_over_64kib_is_not_ready_and_exact_limit_is_ready` | LIVE-P403 | 65537바이트는 404이고 요청은 0건이다. 65536바이트는 200이고 응답의 토큰·패딩 건수는 0이다. |
| `test_live_p404_directory_is_not_ready` | LIVE-P404 | `secrets.json` 디렉터리는 404다. 노드 요청은 0건이다. |
| `test_live_p405_rejection_body_matches_missing_bundle_and_hides_path` | LIVE-P405 | 거절 본문은 묶음이 없을 때의 `{"error":"not found"}`와 같다. 응답·표준 출력·표준 오류의 경로와 내용 건수는 0이다. |
| `test_live_p406_mode_0400_is_ready` | LIVE-P406 | 0400 일반 파일은 200이다. 응답의 토큰 건수는 0이다. 모의 노드의 `Authorization`은 `Bearer`와 그 토큰이다. |
| `test_live_p407_launch_init_0600_bundle_is_ready` | LIVE-P407 | `mesh.launch init`의 `secrets.json`은 일반 파일, 심볼릭 링크 아님, 현재 사용자 소유, 0600, 64KiB 이하다. 출력 디렉터리·`viewer`·`hub`의 `/api/live-state`는 200이다. |
| `test_live_p408_ready_body_omits_token_and_keys` | LIVE-P408 | 그 200 응답과 서버 로그에서 `token`, `sign_key`, `intent_key`, `approval_key` 값의 건수는 0이다. |
| `test_live_p409_same_seed_repeats_audit_root` | LIVE-P409 | 시드 42로 두 번 실행하면 노드별 `audit_root`와 `records`가 같다. |

정의는 `security/properties.md` 20절 LIVE-P400~LIVE-P409다.

## 실행

- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_secret_file.py -q -n 4` → 10 passed.
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_map.py -q -n 4` → 5 passed. A3-P1과 A3-P3의 기대값은 유지된다.
- `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` → 114 passed.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q516-ci scripts/ci_gate.sh --only pytest` → pytest PASS, 1476 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS. 로그는 `/tmp/q516-ci`다.

`gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

구현 커밋: `ae706e46818cbf7aa127903afb0b7daa97a2011e`
