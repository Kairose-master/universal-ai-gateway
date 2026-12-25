보안 감사 대상

- 변경 파일: `mesh/tests/test_harness_fault.py`, `security/properties.md`, `handoff/q765-report.md`.
- 감사 지점: `web/harness/api.py`의 `handle`은 `advance`·`confirm`의 `RuntimeError`를 호출자에게 전달한다. 재현은 아래 결함 세 줄과 `--runxfail` 명령이다.
- 감사 지점: 단계 3 대기에서 shared를 종료한 뒤 주인 A 확인은 HTTP 200, `ok: true`이고 단계 판정은 노드가 낸 `deny` / `shared_unreachable` / `[502]`이다. 단계 3은 done, next는 4다. 판정값은 기존 노드 응답 그대로다.
- 감사 지점: 노드 종료는 그 실행이 띄운 `mesh.node` 자식의 PID만 `SIGKILL`한다. `PPid`가 시험 프로세스이고 명령줄에 `mesh.node`와 해당 작업 디렉터리가 있을 때만 종료한다.
- `gateway/gateway`와 기존 시험 기대값은 변경이 없다. 제품 코드 결함은 고치지 않았다.

작업 사본은 `/workspace/kakao-gateway/wt-q765`, 브랜치는 `q765-harness-plaza-fault-injection`이다. 작업 시작 시 `integration/r21` HEAD는 `8dd0d3390c64545b80f149837003278c94bf0f83`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `32f2e5394171363611e4b89356d4b598bc509375`이다. `f10a873`은 두 HEAD의 조상이다. 동결일은 2026-12-09이다.

추가 속성 ID는 (속성 ID 없음)이다. 새 속성은 LIVE-P612 하나다. 같은 시드로 두 번 돌려 감사 루트를 비교하는 시험은 `test_live_p612_same_seed_audit_root` 하나다.

## 노드 기동·종료와 오류 응답

`HarnessPlazaRun` 생성은 노드를 띄우지 않는다. 첫 `advance`가 `_M9Nodes`를 만든다. `_M9Nodes`는 빈 디렉터리에 `mesh.launch.init`으로 시드 42 묶음을 쓰고, `start_topology_nodes`가 위상 노드마다 `python -m mesh.node` 자식을 띄운 뒤 `/healthz` 200을 기다린다. 세 주인 노드 순서는 `private-A`, `gateway`, `shared`, `private-B`, `private-C`이다. 핸들은 `_M9Nodes.processes`에 있다. 기동 중 실패하면 그때까지 띄운 자식만 `stop_all`로 종료한다.

`close`는 `_closed`를 세운 뒤 `stop_all`을 한 번 호출한다. `stop_all`은 넘긴 `Popen`만 `terminate`하고, 5초 안에 끝나지 않으면 `kill`한다. `advance`와 `confirm`은 `BaseException`을 만나면 `close`를 호출한 뒤 그 예외를 호출자에게 전달한다(`mesh/harness_plaza.py` 306–308행, 332–334행).

`_M9Nodes.execute`는 비서 결과의 http 목록에 0이 있으면 `RuntimeError("M9 {n}단계 노드 요청 실패")`를 올린다(197–199행). `mesh.assistant._request`는 직접 호출한 노드의 `OSError`를 http 0, `reason_code` `unreachable`로 바꾼다(`mesh/assistant.py` 33–34행). 게이트웨이 `_commit`은 shared의 `OSError`를 502 `shared_unreachable`로 바꾼다(`mesh/gateway_node.py` 83–87행). 502는 http 목록에서 참이므로 `execute`가 그 판정을 단계 결과에 넣고 위치를 진행한다. `_response`의 `ok`는 true다.

`handle`의 기존 오류는 본문 4096바이트 초과 413 `body_too_large`, 경로 오류 404 `not_found`, 메서드 불일치 405 `method_not_allowed`, JSON 오류 400 `invalid_json`, `attach`·`confirm`의 `ValueError`와 잘못된 reset 주인 수 400 `invalid_input`이다. `confirm`의 `ValueError`는 400 `invalid_input`이다(125–129행). `advance`·`state`·`audit`·`reset`에서 난 그 밖의 예외는 `handle`을 통과해 호출자에게 간다(130–132행). 성공 응답은 200과 정렬된 JSON이다. 헤더는 `Cache-Control: no-store`, CSP `default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`이다.

`RunStore.reset`은 다음 세대 디렉터리에 새 `HarnessPlazaRun`을 만들고 이전 실행을 `close`한 뒤 이전 디렉터리를 지운다. 새 실행은 다음 `advance` 전까지 노드를 띄우지 않는다. `_closed`이면 `state`의 남은 단계는 `blocked`다.

감사 조회는 `mesh.harness_audit`가 디스크의 감사 파일을 읽는다. 체인 검증에 실패한 노드의 레코드는 행에서 빠지고 `ok`는 false다.

기존 `mesh/tests/test_harness_plaza.py`, `test_harness_integration.py`, `test_harness_invariants.py`는 실행 중 노드 종료를 다루지 않는다. 기대값은 유지했다.

## 장애 표

측정은 실제 `RunStore`와 `handle`이다. 시드 42, 주인 세 명, 어댑터 `openai`·`anthropic`·`mcp`. 1차 `advance`로 노드를 띄우고 단계 3 확인 대기(next 3, `confirm_by` owner-A)에 도달한 뒤 자식을 종료했다. 단계 4 측정은 주인 A 확인으로 next 4 ready가 된 뒤 `private-B`를 종료하고 `advance`했다. 단계 10 측정은 주인 A·B·C 확인과 그 사이 `advance`로 next 10 ready가 된 뒤 `shared`를 종료하고 `advance`했다. 오류 코드 칸의 없음은 JSON에 `error` 필드가 없다는 뜻이다.

| 행 | 장애 | 호출 | HTTP | 오류 코드 | 이후 state | reset 복구 | 결함 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 단계 3 대기 중 shared 종료 | GET /plaza/api/state | 200 | 없음 | 종료 전과 같음. next 3, 단계 3 `waiting_confirm`, `confirm_by` owner-A, 단계 1·2 done | 이 호출 뒤 reset은 표 6 | 없음 |
| 2 | 단계 3 대기 중 private-A 종료 | GET /plaza/api/state | 200 | 없음 | 표 1과 같음 | 표 6 | 없음 |
| 3 | 표 1·2와 같은 종료 뒤 advance | POST /plaza/api/advance | 200 | 없음 | `ok: true`, `waiting_confirm`, steps `[]`, state는 종료 전과 같음 | 표 6 | 없음 |
| 4 | 단계 4 ready에서 private-B 종료 뒤 advance | POST /plaza/api/advance | 응답 없음 | `RuntimeError` `M9 4단계 노드 요청 실패` | 뒤이은 GET state는 200. next 4, done false, 단계 1–3 done, 단계 4 `blocked` | 표 6. 복구됨 | 예외 누수 |
| 5 | 단계 10 ready에서 shared 종료 뒤 advance | POST /plaza/api/advance | 응답 없음 | `RuntimeError` `M9 10단계 노드 요청 실패` | 뒤이은 GET state는 200. next 10, done false, 단계 1–9 done, 단계 10 `blocked` | 표 6. 복구됨 | 예외 누수 |
| 6 | 위 각 종료 뒤 reset | POST /plaza/api/reset | 200 | 없음 | 연결 전 상태와 같음. attached `{}`, next 1, done false, 전 단계 `blocked`, seed 42 | 복구됨. shared 대기 종료와 표 4 뒤에는 다시 연결한 advance가 단계 3 확인 대기까지 진행하고 단계 1은 `allow/ok/[200]`, 단계 2는 `pending/pending_owner_approval/[202]` | 없음 |
| 7 | 위 각 종료 뒤 audit | GET /plaza/api/audit | 200 | 없음 | 요약 `ok: true`, 노드 다섯. 표 1·2·8은 감사 행 4, links 0. 표 4는 감사 행 10, links 4. 표 5는 감사 행 30, links 12. 표 9는 감사 행 9, links 2 | 조회 뒤 state는 조회 전과 같다. 이후 reset은 표 6 | 없음 |
| 8 | 단계 3 대기 중 private-A 종료 뒤 주인 A 확인 | POST /plaza/api/confirm | 응답 없음 | `RuntimeError` `M9 3단계 노드 요청 실패` | 뒤이은 GET state는 200. next 3, done false, 단계 1·2 done, 단계 3 `blocked` | 표 6. 복구됨 | 예외 누수 |
| 9 | 단계 3 대기 중 shared 종료 뒤 주인 A 확인 | POST /plaza/api/confirm | 200 | 없음. 단계 `reason_code`는 `shared_unreachable` | `ok: true`, `ready`. 단계 3은 `deny`, `shared_unreachable`, http `[502]`, status done. next 4, 단계 4 ready | 표 6. 복구됨 | 없음 |

200 응답은 위 보안 헤더를 유지했다. 응답 본문의 개인 원문 `보드게임 동호회 원문-A7f3 목요일 저녁 모임`, `산책 코스 원문-B9c2 한강 북단 5km`, `커피 취향 원문-C4d1 산미 강한 원두`는 0건이다.

표 4를 시드 42로 두 번 실행한 다섯 노드 감사 루트는 같았다.

- private-A `sha256:cbbfce97300c4d2eedd5b2b057f312d8d38c9fec4cafa1f475d23847dcb62a5b`
- gateway `sha256:52bd3d7541d1d56f992c3a9b7c8ea6bb9535fb0899a20953a0eea7664d5d928d`
- shared `sha256:5f82dd78075de1e1a98a470b69858d299c5d1dd46482c149da2205a2f90958dd`
- private-B `sha256:0000000000000000000000000000000000000000000000000000000000000000`
- private-C `sha256:0000000000000000000000000000000000000000000000000000000000000000`

## 결함과 재현

결함은 표 4, 표 5, 표 8이다. `handle`은 `RuntimeError`를 호출자에게 전달한다. 예외 처리 경로는 `close`를 호출하므로 남은 단계는 `blocked`가 되고, 그 뒤 `reset`은 연결 전 상태를 반환한다. 제품 코드는 수정하지 않았다. 세 시험은 `xfail(strict=True, raises=AssertionError)`이다.

```bash
cd /workspace/kakao-gateway/wt-q765
/home/box/gate-venv-t/bin/python -m pytest \
  mesh/tests/test_harness_fault.py::test_live_p612_advance_private_dead_error \
  mesh/tests/test_harness_fault.py::test_live_p612_advance_shared_dead_error \
  mesh/tests/test_harness_fault.py::test_live_p612_confirm_private_dead_error \
  -q --runxfail --tb=line -p no:cacheprovider
```

이 명령은 2026-12-04에 7.45초, 3 failed로 끝났다. 실패 메시지는 각각 `RuntimeError` `M9 4단계 노드 요청 실패`, `M9 10단계 노드 요청 실패`, `M9 3단계 노드 요청 실패`이다.

표 9는 결함 표시가 없다. 노드가 낸 `deny` / `shared_unreachable` / 502를 단계 결과에 기록하고 위치를 진행한다. `test_live_p612_confirm_shared_unreachable`이 그 값을 고정한다.

## 검증

- `python -m pytest mesh/tests/test_harness_fault.py -q -p no:cacheprovider`는 커밋된 파일에서 6.96초, 7 passed, 3 xfailed, 종료 코드 0이다. 90초 안이다.
- 같은 파일을 `-q -n 4 -p no:cacheprovider`로 실행하면 13.66초, 7 passed, 3 xfailed, 종료 코드 0이다.
- `gateway/tests/test_properties_table_format.py`, `test_properties_nodes_exist.py`, `test_properties_test_paths.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 새 시험과 함께 실행해 종료 코드 0을 확인했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 2026-12-04T14:58:34+09:00에 시작해 15:01:15+09:00에 PASS했다. 1642 passed, 0 failed, 1 skipped, 0 errors, 약 161초. mutants·roots·gitleaks·p23·rerecord·diffcheck는 SKIP이다. 이 단계는 `gateway/` 시험이며 `mesh/tests/test_harness_fault.py`는 위 별도 명령으로 확인했다.
- `8dd0d3390c64545b80f149837003278c94bf0f83` 이후 변경 파일은 `handoff/q765-report.md`, `mesh/tests/test_harness_fault.py`, `security/properties.md`이다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값의 차이는 0이다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다.

## 커밋

- 보고서 초안 `86019f47875f3a0b3accb8b97dfed082ef477006`
- 시험 `0d5b0965b4ccfeb30fa35bb000e3a8e27fcc754f`
- LIVE-P612 정의 `ef8e9c626950baabb02b1fdfdcbd6abf5ef85f3f`
- 측정 보고서 `25acb4f8c54008714d4fe108b37e1afcbc6715ce`
