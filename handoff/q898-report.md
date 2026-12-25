보안 감사 대상

- 변경 파일은 `mesh/README.md`, `gateway/tests/test_mesh_readme_refs.py`, `security/properties.md`, `handoff/freeze-status-r22.md`, `handoff/q898-report.md`다.
- 감사자는 분류표 676~682행의 판정 표, `mesh/README.md` 108행 `private_read` 칸, `security/properties.md`의 LIVE-P743, `handoff/freeze-status-r22.md` 27행을 본다. 46행과 그 다음 규칙 표, 동결 상태 31행은 그대로다. 키와 토큰 값은 적지 않는다.
- `gateway/gateway` 제품 코드는 바꾸지 않았다. 변이 검사는 이 변경에 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 기준

브랜치는 `q898-mesh-readme-evidence`다. 작업 시작 때의 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `4588e52283df828e9211c301f78fbc6e98170954`다. 두 커밋 모두 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 자손이다. 동결일은 2026-12-09다.

첫 커밋은 이 보고서의 초안 `765e85987a687c279645e52df69cc74d018184bf`다.

## 판정

분류표는 `docs/proposal-evidence-gaps.md`다. 행 번호는 분류표의 번호이고, 현재 위치는 q889 이후 `mesh/README.md`다.

| 분류 | 현재 위치 | 주장 | 판정 | 근거 |
| --- | --- | --- | --- | --- |
| 676 | 4행 앞문장 | 노드는 표준 라이브러리와 `cryptography`를 쓰고, MCP 어댑터는 MCP SDK를 쓴다 | 일치. 수정 없음 | `mesh/common.py` 24행이 `cryptography`를 가져온다. `mesh/mcp_adapter.py` 14~18행이 `anyio`, `jsonschema`, `mcp`를 가져온다. 노드 모듈의 제3자 의존은 `cryptography`뿐이다 |
| 677 | 4행 뒷문장 | 등급 계산은 `gateway.labels`를 읽기 전용으로 가져온다 | 일치. 수정 없음 | `mesh/gateway_node.py` 8행이 `Label`, `join_labels`, `write_reason`을 가져온다. `mesh/common.py` 28행이 `Label`을 가져온다. `Label`은 frozen dataclass다. mesh는 그 함수의 반환값만 쓴다 |
| 678 | 옛 15행, 현재 16행 | 가상환경 활성화 뒤 `PY=python` | 일치. 수정 없음 | 분류표의 고정 경로는 과거 문장이다. 현재 안내대로 `/home/box/gate-venv-t/bin`을 `PATH`에 두고 `mesh.run_demo`가 종료 코드 0으로 끝났다 |
| 679 | 옛 18행, 현재 19행 | `$PY -m pytest -o addopts= -p no:cacheprovider -q -n 4 mesh/tests` | 일치. 수정 없음 | pytest 도움말에 `-o`, `-p`, `-q`, `-n`이 있다. 박스 메모리 규칙에 따라 같은 명령의 `-n 4`만 `-n 2`로 실행했다. 163 passed, 3 xfailed, 111.74초, 종료 코드 0 |
| 680 | 옛 91행, 현재 108행 | 본문은 도구 응답에 있고, 그 해시가 감사 체인과 노드 로그와 공용 저장소에 남는다 | 불일치. 응답 칸만 수정 | 본문은 도구 응답에 있다. 개인 감사 체인에는 `content_hash`가 있고 본문은 없다. 노드 로그는 `private-A POST /v1/private/read 200`뿐이다. 공용 저장소 파일은 생기지 않았다 |
| 681 | 옛 142행, 현재 159행 | 게이트웨이 `/v1/state`, `/v1/audit`는 viewer이고 거부는 403 `not_viewer` | 일치. 수정 없음 | 루프백 19010. viewer는 200 `ok`. assistant-A, assistant-B, gateway, node-private-A는 403 `not_viewer`. 토큰 없음은 401 `no_token` |
| 682 | 옛 143행, 현재 160행 | 공용 `/v1/shared/read`, `/v1/audit`는 assistant-A/B와 viewer이고 거부는 403 `not_reader` | 일치. 수정 없음 | 루프백 19011. assistant-A, assistant-B, viewer는 200 `ok`. gateway와 node-private-A는 403 `not_reader`. 토큰 없음은 401 `no_token` |

## 실행

인터프리터는 `/home/box/gate-venv-t/bin/python`이다. `PYTHONPATH`는 `gateway:.`다. 노드와 서버는 127.0.0.1의 19000번대 포트에 새 프로세스 그룹으로 띄웠고, 끝나면 그 그룹만 종료했다.

### mesh.run_demo와 mesh.verify_audit

디렉터리는 `/tmp/q898-mesh-demo`다. README 예시의 `/tmp/mesh-demo`와 명령은 같고 경로만 임시 디렉터리다.

- `python -m mesh.run_demo --dir /tmp/q898-mesh-demo --json` 종료 코드 0.
- 표준 출력은 한 줄 JSON 12821바이트다. `mesh-run.json`은 들여쓴 JSON 15509바이트다. README가 가리키는 결과 위치는 `mesh-run.json`이다.
- 단계 번호는 1부터 18까지다. `steps_ok`, `chains_ok`, `meeting_confirmed`는 참이다. `secret_leaks`는 0, `cross_links`는 14다.
- 감사 레코드 수는 private-A 9, gateway 30, shared 7, private-B 7이다.
- `python -m mesh.verify_audit /tmp/q898-mesh-demo --expect /tmp/q898-mesh-demo/mesh-run.json` 종료 코드 0. `ok`는 참, `errors`는 빈 목록, `links`는 14, 노드별 레코드 수는 위와 같다.
- 이 디렉터리를 묶음으로 쓰는 `mesh.node`는 종료 뒤에 남지 않았다.

M1 18단계 감사 루트와 기존 시험의 기대값은 바꾸지 않았다. `mesh/tests`가 기존 기대값으로 통과했다.

### private_read와 인증

`mesh.launch init`의 포트는 gateway 19010, shared 19011, private-A 19012, private-B 19013이다. 시드는 42, run-id는 `q898`이다. init 종료 코드는 0이고 출력 키는 `bundles`, `ok`, `out`, `scheme`이다.

PID와 PGID는 같다. gateway 522458, shared 522459, private-A 522460, private-B 522461. 각 프로세스는 `start_new_session`으로 띄웠다.

개인 쓰기는 HTTP 200 `allow`다. `keys`를 준 개인 읽기와 키를 생략한 개인 읽기도 HTTP 200 `allow`다. 생략한 읽기의 항목 키는 `tue-1000`이다. 응답에 본문이 있다. MCP `private_read`도 HTTP 200 `allow`이고 본문이 있으며 응답에 토큰과 intent 키는 없다.

개인 감사의 `private.read` 허용 기록은 3건이다. HTTP 읽기 둘과 MCP 읽기 하나다. 세 기록 모두 `content_hash`가 있다. 앞부분은 `sha256:34eee7fd1`이다. 감사 본문 포함은 거짓, 해시 포함은 참이다. 노드 로그 3줄은 모두 `private-A POST /v1/private/read 200`이다. 로그의 본문 포함과 해시 포함은 거짓이다. 공용 저장소 파일은 없고 항목 키, 본문, 해시도 없다. 관측 파일의 비밀 검출은 0이다.

종료 후 `alive_after`는 빈 목록이다. 프로세스 그룹에 SIGTERM을 보낸 뒤 남은 프로세스에 SIGKILL을 보냈다.

게이트웨이 `/v1/state`와 `/v1/audit`, 공용 `POST /v1/shared/read`와 `GET /v1/audit`의 행위자별 HTTP와 `reason_code`는 판정 표 681·682행과 같다.

### pytest

문서의 명령은 `-n 4`다. 이 박스에서는 `-n 2`로 한 번만 실행했다. 결과는 163 passed, 3 xfailed, 111.74초, 종료 코드 0이다. 기대값은 고치지 않았다.

## 시험

- `gateway/tests/test_mesh_readme_refs.py` 1 passed, 4.79초, 종료 코드 0. 같은 README를 두 번 읽어 모듈·경로·옵션·명령 집합이 같은지 확인한다.
- `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_properties_table_format.py`, `gateway/tests/test_properties_test_paths.py`를 한 번에 실행해 119 passed, 2.08초, 종료 코드 0.
- 전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`는 돌리지 않았다.

## 커밋

- `765e85987a687c279645e52df69cc74d018184bf` 보고서 초안
- `6f9c4be464abdb6167528667376bc7320bb744cd` `private_read` 응답 칸
- `27d83f28b1ee89d3a61e88767c9d3f2bef8595fd` LIVE-P743 정의와 시험
- `abac9bf167fe5d152dace6e8273ed97948b28018` 동결 상태 27행
- `257a51e6f342dd1ba46f523304b59ddc0c11325a` 판정 표와 실행 기록

## 범위

`declass-request --help`는 `slot-availability.v1`과 `meeting-reply.v1`만 적는다. 이 문장은 분류표 676~682행 밖이라 제품 코드를 고치지 않았다. 46행의 아홉 규칙 표는 유지했다. `handoff/freeze-status-r22.md`의 기준 대비 차이는 27행 한 줄이다. 31행은 기준과 같다.
