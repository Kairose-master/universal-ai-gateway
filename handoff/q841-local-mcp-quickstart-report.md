# q841 로컬 MCP 퀵스타트 보고서

브랜치 `feat/local-mcp-quickstart`(기준: `feat/r21-multihost`의 b0a93fd). 사용자 컴퓨터(macOS, Linux)에서 API 키 없이 로그인된 Claude Code와 Codex를 `mesh.mcp_adapter`로 게이트웨이에 연결하는 원클릭 스크립트를 추가했다.

## 변경 파일
- `scripts/local_mcp_quickstart.sh`(새 파일): `setup`, `up`, `creds`, `register`, `status`, `down`.
- `mesh/tests/test_local_quickstart_orphans.py`(새 파일): LIVE-R841, up·down 반복 뒤 고아 프로세스 0.
- `mesh/README.md`: "내 컴퓨터에서 한 번에 연결" 절 추가.
- 기존 mesh 코드와 gateway 트리는 수정하지 않았다. 노드 기동은 `mesh.launch init`과 `mesh.node`를, 연결은 `mesh.mcp_adapter`를, 기밀 해제 서명은 `mesh.owner_cli`를 그대로 쓴다.

## 설계
- 상태 디렉터리 기본값 `~/.kakao-gateway/local`(`--dir`, `KG_LOCAL_DIR`). 묶음은 `bundle/`, 로그는 `logs/`, 프로세스 그룹은 `pids`에 둔다.
- `up`은 포트 사용 여부를 먼저 확인하고, 작업 제어(`set -m`)로 노드마다 새 프로세스 그룹을 만든다. macOS에 없는 `setsid`는 쓰지 않는다. `/healthz` 응답까지 기다린다.
- `creds`는 `machine-A/secrets.json`의 비서 항목에서 `owner`, `token`, `intent_key`만 0600 `assistant.json`으로 쓴다. 값은 출력하지 않는다.
- `register`는 기본 dry-run이다. `--apply`는 `claude mcp add --scope user`와 `$CODEX_HOME/config.toml` 덧붙이기를 한다. 기존 항목이 있으면 덮어쓰지 않고 안내한다.
- `down`은 pid 파일의 그룹만 `kill -TERM -- -PGID`(killpg)로 정리하고 5초 뒤 남으면 KILL한다. 종료 전에 명령줄이 `mesh.node`와 이 상태 묶음 경로를 포함하는지 확인한다. pkill은 쓰지 않는다.

## 박스 검증(Linux, Python 3.13)
1. `up`: 9100, 9101, 9111에서 `/healthz` 200. 프로세스 그룹 번호가 리더 pid와 같다.
2. `creds`: `assistant.json` 모드 600, 최상위 필드 `owner`, `token`, `intent_key`.
3. `register` dry-run: claude 명령과 TOML 항목 출력, 파일 변경 없음.
4. `register --apply`(임시 HOME, 임시 CODEX_HOME): `claude mcp list`가 `mesh-memory: ✔ Connected`, `codex mcp list`가 `mesh_memory enabled`. 같은 명령을 다시 실행하면 두 CLI 모두 "이미 있어 덮어쓰지 않는다"로 끝난다.
5. 등록 환경과 같은 값으로 stdio 어댑터에 접속: 도구 6개 조회, `shared_read` allow, `shared_write` allow 뒤 읽기에 반영, `private_write` allow, `declass_request` pending. 소유자 CLI 서명 뒤 `declass_commit(approval_file)` allow로 `avail-tue-pm`이 공용(L1)에 생성.
6. `down`: 노드 3개 종료, 재호출 시 "실행 중인 노드가 없다", 재`up` 가능. 종료 후 `mesh.node` 프로세스 0, 포트 해제.
7. `setup`: 새 `gateway/.venv`에 의존성 설치 8초, 이후 기본 Python 선택으로 `up`·`creds`·`register`·`down` 통과.
8. LIVE-R841 시험 통과(2.9초): up→creds→down을 두 번 반복하고 `mesh.node` 0개, `pids` 파일 제거를 확인한다.

## 발견과 수정
- 종료 직후 재기동에서 포트 점검이 TIME_WAIT 때문에 실패했다. 점검 소켓에 `SO_REUSEADDR`를 설정해 노드 서버(`HTTPServer`)와 같은 조건으로 맞췄다.

## 한계
- macOS에서는 실행하지 않았다. bash 3.2 호환(배열 비어 있을 때 `${arr[@]+...}`, `setsid` 미사용, `ps -o pgid=`/`command=`)으로 작성했다.
- Windows는 지원하지 않는다(WSL 사용).
- `setup`은 PyPI 접속이 필요하다. Python 3.11 이상이 없으면 안내만 한다.
- 개인 노드는 비서 A 하나다. 비서 B와 두 사람 시연은 이 스크립트 범위 밖이다.
- 하네스 웹 화면이 사용자의 Claude Code를 직접 붙잡는 기능은 포함하지 않는다.
