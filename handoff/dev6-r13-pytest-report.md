# 개발6 r13 pytest 실패 정리 (fix/r13-pytest)

작성 09:25 KST. 브랜치 fix/r13-pytest, 기준 fix/flaky-r13-q151 8cee395.

## 결과

- 로컬 .venv 직렬 pytest 511 passed, 0 failed. 기본 환경과 TMPDIR=/tmp 모두 통과. TMPDIR=/tmp 첫 실행 1회에서 1건이 실패했고(시험 ID는 기록하지 못함, 부하 평균 7 이상), 이어진 4회 실행은 모두 통과했다. 재현하지 못했다.
- Actions gate 46778287182 (커밋 4de6603): pytest 511 passed, 0 failed. roots 3/3, gitleaks history=0 tree=0, diffcheck clean. 실패 단계는 P23 하나이다(예상된 실패, 새 트리 ID 아래 기록).
- q94 roots: S1 27183bff058e6df3, S2 5a57d162134cb289, S3 3f48bae765900949 (변동 없음).
- 새 P23 gateway 트리 ID: `9366f62663abeeb52fcb145968798c887254a879` (live-p23.yml은 수정하지 않았다).
- 이전 Actions 실행: 46771577756(r13 654e625) 17건 실패, 46774497291(8cee395) 16건 실패.

## 원인 표

환경 열: 실패가 나는 조건. 로컬 5건은 기본 TMPDIR(/tmp)에서 직렬·병렬 모두 실패한다. HOME 아래 TMPDIR에서는 통과한다.

| 시험 ID | 로컬/Actions | 환경 조건 | 원인 | 수정 파일 |
|---|---|---|---|---|
| test_demo_harness.py::test_official_scenario_hashes, ::test_x1_result_hash, ::test_x1_external_injection_is_blocked | 로컬, Actions | 작업 경로 조상에 /tmp(1777 root)가 있을 때. TMPDIR=/tmp 배포도 같다 | `_check_trusted_file`이 sticky 여부와 무관하게 group/other 쓰기 비트가 있는 조상을 거부한다. 0700 mkdtemp도 조상 /tmp 때문에 거부된다 | gateway/gateway/external_mcp.py |
| test_workflow_replay.py::test_workflow_hashes, ::test_replay_screen_schema_and_cursors | 로컬, Actions | 위와 같다 | 위와 같다 | 위와 같다 |
| tests/live/test_p19_isolation.py 3건 (preserves_owner_signatures, recovers_stale_socket_and_preserves_live_listener, serves_next_connection_before_incomplete_frame) | 로컬 `-n 4`, Actions(xdist) | pytest -n 4(xdist)에서 tmp_path가 `/tmp/pytest-of-<user>/pytest-N/popen-gwK/<시험명 30자>/`가 된다. 소켓 이름 `signer-<pid>-<ns>.sock`을 붙이면 경로가 112바이트(runner 사용자 가정)로 AF_UNIX 한도 107바이트를 넘는다. 직렬 실행은 102바이트로 통과한다 | 95b8f14의 소켓 이름이 길다 | gateway/tests/live/test_p19_isolation.py (이름 `s<ns>.sock`) |
| test_h1_properties, test_h2_properties, test_h4_properties(3), test_h5_properties, test_commit_rollback 등 (실행마다 1~7건, 무작위) | 로컬 `-n 4` 재현. Actions 17건에 포함된 것으로 추정 | xdist 워커가 test_run_supervisor.py 뒤에 이 시험들을 실행할 때 | supervised_flow 픽스처가 judge 토큰 표를 gateway.types 전역(`_connection_tokens`, `_token_to_owner`)에 적재하고 되돌리지 않는다. 모듈 import 때 잡은 DEMO_TOKENS가 이후 `AuthenticationError: unknown or missing connection token`을 낸다. 직렬 순서에서는 중간의 다른 시험이 전역을 다시 적재해 가려진다 | gateway/tests/live/test_run_supervisor.py (전역 monkeypatch.setattr로 복원) |
| test_external_mcp.py::test_live_p55_executable_bytes_and_argv_are_pinned[True] | Actions만 | runner의 python이 /opt/hostedtoolcache/Python/3.13.18/x64/bin 아래에 있다. namei 결과 /opt, hostedtoolcache, Python, 3.13.18, x64, bin이 모두 drwxrwxrwx(sticky 없음)이다 | 인터프리터 경로 조상이 sticky 없는 world-writable이라 새 검사가 계속 거부한다(의도된 동작) | .github/workflows/gate.yml (venv --copies를 $HOME 아래에 만들어 python 복사본 사용) |
| test_c11_metrics.py::test_p76_opt_in_and_reproducible_contract | Actions만 | 위와 같다. gateway/scripts/metrics.py가 `sys.executable` 경로로 외부 서버를 등록한다 | 위와 같다 | .github/workflows/gate.yml |

Actions 17건의 시험 이름은 654e625 실행 로그에 남아 있지 않다(gate 로그에 표만 있었다). 17건은 로컬 재현 합계와 맞춘 추정이다: /tmp 5 + p19 소켓 길이 3 + 토큰 전역 오염 7 + runner 인터프리터 경로 2 = 17. 이번 변경으로 ci_gate.sh가 실패 단계의 FAILED 시험 ID를 job 로그에 출력한다(46777433761 실행에서 실제 확인).

UI/UX 시험이 654e625에서 통과한 이유: 이 시험들은 gateway pytest의 외부 MCP 검사 경로를 거치지 않는다. 개발1 환경에서 gateway 시험이 통과한 조건(TMPDIR, 작업 경로)은 확인하지 못했다.

AF_UNIX 경로 길이: 위 p19 3건이 해당한다. 소켓 이름을 줄여 해결했다. TMPDIR을 긴 경로로 지정하면 같은 한도에 걸린다(과거 TMPDIR=/home/box/dev6-q151-tmp에서 확인).

## 제품 코드 변경 (r13 보안감사 항목)

gateway/gateway/external_mcp.py, 함수 `_check_trusted_file` (hunk 두 곳, 파일 33~60행 부근). 커밋 695ba39.

```diff
@@ -33,6 +33,10 @@ TOTAL_TIMEOUT_SECONDS = 10
 def _check_trusted_file(path: Path) -> None:
     path = path.absolute()
     checked = set()
+    # The file and the directory directly above it must belong to root or the running user
+    # and carry no group/other write bit. Farther ancestors follow the same rule, except that
+    # a root-owned directory with the sticky bit (such as /tmp) is accepted.
+    strict = {path, path.parent}

     def check(entry: Path) -> None:
         if entry in checked:
@@ -41,10 +45,17 @@ def _check_trusted_file(path: Path) -> None:
         if entry != entry.parent:
             check(entry.parent)
         if entry.is_symlink():
-            check(entry.parent / entry.readlink())
+            target = entry.parent / entry.readlink()
+            strict.update((target, target.parent))
+            check(target)
         metadata = os.stat(entry)
-        if metadata.st_uid not in (0, os.geteuid()) or metadata.st_mode & 0o022:
+        if metadata.st_uid not in (0, os.geteuid()):
             raise ValueError(f"unsafe external MCP path ownership or permissions: {entry}")
+        if metadata.st_mode & 0o022:
+            sticky_root = (entry not in strict and metadata.st_uid == 0
+                           and stat.S_ISDIR(metadata.st_mode) and metadata.st_mode & stat.S_ISVTX)
+            if not sticky_root:
+                raise ValueError(f"unsafe external MCP path ownership or permissions: {entry}")

     check(path)
     if not stat.S_ISREG(os.stat(path).st_mode):
```

완화 범위는 root 소유이고 sticky 비트가 있는 디렉터리이면서 등록 파일·명령·인수 파일과 그 바로 위 디렉터리가 아닌 조상 하나의 경우뿐이다. 파일과 바로 위 디렉터리는 기존 규칙(소유자 root 또는 실행 사용자, group/other 쓰기 금지)을 유지한다. symlink 대상과 그 바로 위 디렉터리도 같은 규칙을 받는다. sticky 없는 world-writable 조상, 실행 사용자 소유의 sticky 777 조상은 계속 거부한다. 이 변경으로 gateway 트리가 바뀌어 P23 트리 ID가 달라졌다.

## 추가 시험 (LIVE-P58, gateway/tests/live/test_external_mcp.py)

- `test_live_p58_accepts_private_directory_below_root_sticky_tmp`: /tmp 아래 0700 디렉터리의 파일을 허용한다. /tmp가 root 소유 sticky가 아니면 skip한다. 변경 전 코드에서 실패함을 확인했다.
- `test_live_p58_rejects_world_writable_ancestor_without_sticky_bit`: 조상이 777이거나 실행 사용자 소유 1777이면 거부한다.
- `test_live_p58_rejects_writable_directory_directly_above_file_below_sticky_tmp[0o770, 0o707]`: /tmp 아래에서도 바로 위 디렉터리에 group 또는 other 쓰기가 있으면 거부한다.

## 하네스 변경

demo_run.py와 workflows.py의 mkdtemp는 바꾸지 않았다. 제품 검사 수정으로 기본 TemporaryDirectory(0700)가 /tmp 아래에서 통과한다.

## CI 변경

- scripts/ci_gate.sh: 실패한 단계의 FAILED/ERROR 줄(없으면 로그 끝 15줄)을 job 로그에 출력한다.
- .github/workflows/gate.yml(gate job만): `python -m venv --copies $HOME/gate-venv`에 설치하고 GATE_PYTHON으로 지정한다. 설치 전에 `namei -m`으로 runner 인터프리터 경로 권한을 출력한다. mutants job은 그대로다.

## dev1/send-c4-on-r13 병합 충돌 (git merge-tree)

- e9e6069(요청 시점)와 현재 origin/dev1/send-c4-on-r13(e10941a) 모두 같은 결과다.
- gateway/tests/live/test_external_mcp.py: import 블록 한 곳(20~27행)의 충돌이다. HEAD는 `_check_trusted_file`을 import하고, 상대는 `uncertain`, `hash_json`을 import한다. 두 import 집합의 합집합으로 해소하면 된다.
- gateway/docs/live-regression-attacks.json: 충돌한다. 이 충돌은 이 브랜치의 변경과 무관하게 기준 8cee395(9964041의 갱신본)와 e9e6069 사이에 이미 있다. 병합 뒤 `scripts/ci_attacks.py`로 재생성하면 된다.
- gateway/gateway/external_mcp.py: 충돌 없음(e9e6069가 이 파일을 8cee395 대비 바꾸지 않았다).
- origin/dev1/extmcp-on-c4-r13(2e013dc)와 origin/dev7/c4-on-send-r13(9b10b85)는 security/live-regression/attacks/test_attacks17.py, test_attacks_extmcp.py에서 충돌한다(이 브랜치가 건드리지 않는 파일).

## 남은 항목

- test_attacks_c4.py 제외는 유지했다(c4 병합 전까지).
- p19 EADDRINUSE 중복 signer 종료 대기는 xdist 4 워커 부하에서 간헐적으로 20초 타임아웃이 난다(로컬 -n 4 반복 중 1/6, test_p19_signer_recovers_stale_socket_and_preserves_live_listener). Actions 46778287182에서는 통과했다. scripts/signer_server.py는 수정하지 않았다.
