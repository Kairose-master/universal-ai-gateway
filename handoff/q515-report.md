보안 감사 대상

## 변경 파일

- `handoff/q515-report.md`

`web/mesh/live.py`, `web/mesh/tests/test_live_secret_file.py`, `security/properties.md`는 이 브랜치에서 그대로다. 제품 파일은 integration/r21 `ad92f5a80781da73b04e2deac4e961f146a32e7e`와 같다.

## 감사 지점

기준은 작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`의 `ad92f5a80781da73b04e2deac4e961f146a32e7e`다. 작업 브랜치는 `q515-live-viewer-token-file`다. 작업 사본은 `/workspace/kakao-gateway/wt-q515`다. push하지 않았다.

`web/mesh/live.py`의 `resolve_bundle`(95–114행)은 `MESH_BUNDLE` 폴더, 그 `viewer/`, 부모 `viewer/`의 `secrets.json`을 `_read_json`(81–85행)으로 읽고 `_viewer_token`(88–92행)으로 `viewer.token`을 고른다. 읽기 전에 일반 파일, 현재 사용자 소유, `mode & 0o077 == 0`, 64KiB 이하를 보는 검사는 없다. `Path.is_file`은 심볼릭 링크를 따라간다. `http_response`(595–603행)는 묶음 디렉터리가 없거나 `resolve_bundle`이 `OSError`, `ValueError`, `KeyError`, `json.JSONDecodeError`이면 404 `{"error":"not found"}`를 준다. 폴러가 있고 성공한 관측이 없으면 `http_pair`(567–571행)가 503 `{"error":"live unavailable"}`을 준다.

`web/mesh/tests/test_live_map.py` `_bundle`(170–171행)은 `viewer/secrets.json`을 `Path.write_text`로 쓴다. 이 프로세스의 umask는 `0022`다. 같은 호출로 만든 파일의 모드는 `0644`다. `test_A3_P1_live_response_omits_planted_secrets`는 `_wait_live`(221–233행)에서 `/api/live-state` 200을 기대한다. 이 함수는 503만 다시 보고, 그 밖 상태 코드는 즉시 실패다. `test_A3_P3_same_records_same_state_with_injected_clock`는 398행에서 `LivePoller`를 만든다. 생성자 461행이 `resolve_bundle`을 부른 뒤, 같은 기록의 상태 JSON이 두 번 같기를 기대한다.

확인용으로 비밀 파일을 읽기 전에 `os.lstat`로 심볼릭 링크, 일반 파일, `st_uid == os.getuid()`, `st_mode & 0o077 == 0`, `st_size <= 65536`을 보고 어긋나면 `ValueError`를 올리게 한 다음 기존 시험을 실행했다. `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_map.py::test_A3_P1_live_response_omits_planted_secrets web/mesh/tests/test_live_map.py::test_A3_P3_same_records_same_state_with_injected_clock web/mesh/tests/test_live_map.py::test_A3_P1_node_endpoints_omit_private_body -q -n 4`의 결과는 2 failed, 1 passed다.

- `test_A3_P1_live_response_omits_planted_secrets`는 `HTTP Error 404: Not Found`다.
- `test_A3_P3_same_records_same_state_with_injected_clock`는 `LivePoller` 생성 중 `ValueError`다.
- `test_A3_P1_node_endpoints_omit_private_body`는 통과했다. 이 시험은 `mesh.launch.init`이 만든 0600 묶음을 노드 `dispatch`로 읽고 `/api/live-state`를 부르지 않는다.

0644 거절을 남기면 위 두 시험의 기대 응답이 바뀐다. 기대값은 200과 동일한 상태 JSON이다. 시험 파일 수정은 이번 수정 범위 밖이다. 기존 시험의 기대값을 유지하라는 조건으로 확인용 변경을 되돌렸다. `web/mesh/live.py`는 기준 커밋과 같다.

LIVE-P400~LIVE-P409 정의, `web/mesh/tests/test_live_secret_file.py`, 같은 시드를 두 번 돌리는 시나리오 시험은 넣지 않았다.

M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 그대로다. `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 검증

- 되돌린 트리에서 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest web/mesh/tests/test_live_map.py -q -n 4` → 5 passed.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q515-ci scripts/ci_gate.sh --only pytest` → pytest PASS, 1476 passed, 0 failed, 1 skipped, 0 errors, OVERALL PASS. 로그는 `/tmp/q515-ci`다.

## 커밋

이 보고서를 처음 기록한 커밋의 SHA다.

커밋: `4d6385bb1b497f7ced912ed1b00b525584a24f72`
