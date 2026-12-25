보안 감사 대상

- `scripts/harness_to_mesh_state.py`의 내보내기 필드 선택, 상태 검증, 출력 파일 보호를 확인한다.
- `gateway/tests/test_harness_to_mesh_state.py`의 LIVE-P602 검증과 재현 시험을 확인한다.
- `handoff/harness-to-mesh-state.md`의 실행 절차와 `security/properties.md`의 LIVE-P602 정의를 확인한다.
- 이 보고서에 필드 대응과 실제 실행 결과를 기록한다.

작업 시작 시 `wt-r21` HEAD와 `integration/r21`은 모두 `b18b59a341ddbc1650a44ccb4014000dcb9b0391`이다. `f10a873`이 기준의 조상임을 확인했다.

## 필드 대응

`web/mesh/fixtures/m9-state.json`의 지도 형식을 사용한다. `web/mesh/server.py`의 `CheckHandler`는 `steps`, `nodes`, `shared_entries`가 배열이고 `checks`, `taint`가 객체인지 검사한다. `/api/state?since=N`은 정수 `step`이 N보다 큰 이벤트를 반환한다. 화면은 각 이벤트의 경로, 종류, 판정, 사유, 요약을 읽는다. 입력 계약은 `web/harness/api.py`의 `handle`과 `RunStore`에서 확인했다.

| 내보내기 필드 | 지도 상태 필드 |
| --- | --- |
| `seed`, `state.seed` | 두 값이 일치하는지 확인하고 `seed`에 쓴다. |
| `state.run_id`, `state.owners` | `run_id`, `owners` 및 M9 노드 식별 정보에 반영한다. |
| `state.steps[].n, kind, label, status` | M9 단계 정의와 대조하고 완료 단계의 `step, kind, summary_ko` 및 경로를 만든다. |
| `audit.rows[].node, seq, actor, op, decision, reason, hash8` | 노드별 건수를 세고 단계에 대응하는 감사 행에서 `decision, reason_code, node_record_hash`를 가져온다. |
| `audit.summary.nodes` | 노드별 `audit_root`, `audit_known`을 만든다. 루트는 내보내기의 16자 값을 유지한다. |
| `audit.summary.ok, links` | `checks.chains_ok, checks.links`에 쓴다. |
| `audit.summary.rows` | 행 개수를 대조한다. |
| 제공 필드 없음 | `taint`는 빈 객체, `shared_entries`는 빈 배열로 둔다. 병원 언급 건수는 미확인으로 표시한다. |

대응이 없는 필드는 버린다. 어댑터 기록, 확인 대기 주인, 감사 교차 참조 해시, 그 밖의 입력 확장 필드는 출력에 포함하지 않는다. 공용 본문, 오염도 이력, 서명 명단, HTTP 응답 번호 및 전체 해시도 이 내보내기에서 가져올 수 없다.

## 실제 실행 대조

`/home/box/gate-venv-t/bin/python -c 'from pathlib import Path; from web.harness.tests.test_export import _run; from tempfile import TemporaryDirectory; d = TemporaryDirectory(); pending, complete, decisions, roots = _run(Path(d.name)); Path("/tmp/q754-evidence/complete.json").write_bytes(complete)'`로 재현한다. `_run`은 실제 `RunStore`와 `handle`을 통해 연결·진행·주인 확인 후 `GET /plaza/api/export`를 호출한다.

| 확인 | 실제 결과 |
| --- | --- |
| 상태와 시드 | `m9`, 시드 42, 주인 A·B·C, 완료 단계 18개. 확인 대기 내보내기에는 완료 단계 2개. |
| 감사 행과 판정 | 감사 행 53개. 감사 요약은 체인 정상, 노드 5개, 교차 연결 16개. 개인 A 6건, 게이트웨이 31건, 공용 8건, 개인 B·C 각 4건. |
| 지도 단계 | 2번은 `pending_owner_approval`, 15번은 `missing_owner_signature`, 17·18번은 `no_write_down`. |
| 누락 필드 | 공용 항목과 오염도는 비어 있다. 병원 언급 건수는 미확인이다. |
| 재현 | `complete.json`을 `first.json`, `second.json`으로 변환하여 `cmp`가 종료 코드 0을 반환했다. 두 지도 상태의 SHA-256은 `c197a195c453a3b992833fa7776e55c88af612c1b5061222064d5594df5d5e4a`다. |
| 서버 검증 | `web/mesh/server.py --state /tmp/q754-evidence/first.json --check`에서 `GET /` 및 `GET /api/state`가 200을 반환했다. `--port 0`으로 별도 서버를 띄워 `GET /api/state`의 8,062바이트가 파일과 일치함을 확인했다. 띄운 서버 PID만 종료했다. |

내보내기의 SHA-256은 `609d2516f145bb86bd90944d5e2bfced2cfeecb004fe5853acbfc892daa9035a`다. 내보내기와 변환 결과는 `/tmp/q754-evidence`에 보관했다.

## 대상 시험과 핀

- `cd gateway && python -m pytest tests/test_harness_to_mesh_state.py tests/test_scripts_help.py -q`는 프로젝트 가상환경에서 8건 모두 통과했다.
- 위 시험 두 파일과 `tests/test_docs_property_ids_defined.py`, `tests/test_design_docs_property_refs.py`를 `-q -n 4`로 실행하여 125건이 통과했다.
- 실제 빌더·하네스·지도 계약 점검은 저장소 루트에서 `/home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_plaza_e2e.py mesh/tests/test_harness_integration.py web/harness/tests/test_export.py web/mesh/tests -q -n 4`로 실행하여 49건이 통과했다.
- `gateway`에서 `/home/box/gate-venv-t/bin/python -m pytest tests/test_demo_bundle.py::test_m1_recording_roots_repeat tests/live/test_official_roots.py -q -n 4`로 M1 재현과 공식 S1~S3 핀 4건이 통과했다.
- 두 주인 실측은 `RunStore(..., owners=2)`를 `mesh.harness_plaza._auto`로 완료한 뒤 `handle`의 내보내기를 변환했다. `m9-2owner`에는 완료 단계 14개, 교차 연결 12개, 체인 정상 판정이 있었다. 단계 번호와 판정·사유는 실행 결과와 일치했다.
- 실제 3주인 상태 파일을 `web/mesh/static/memory_map.js`의 `drawItems(state, 18, "?view=trio")`에 전달했을 때 노드 5개와 경로 18개가 생성되고 마지막 단계에는 No Write Down 사유가 표시됐다.

`gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다. 적용한 게이트 단계는 `pytest`다.

수용 파일을 포함한 구현 SHA는 `586c04b5b72dba8027533733f808ddd9441da766`이다.

## 전체 게이트에서 확인한 기준 실패

`GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`의 첫 실행은 1,641건 통과, 4건 실패, 1건 건너뜀, 30건 xfail이었다. 아래 명령을 작업 시작 커밋 `b18b59a341ddbc1650a44ccb4014000dcb9b0391`의 별도 작업 사본에서 실행하여 실패 3건을 재현했다.

```sh
cd gateway
/home/box/gate-venv-t/bin/python -m pytest -q -n 4 \
  tests/test_harness_browser_smoke.py::test_live_p595_browser_chain_verdict \
  tests/test_harness_plaza_pin.py::test_live_p594_pin_matches_real_run \
  tests/test_harness_plaza_pin.py::test_live_p594_changed_pin_exits_one \
  tests/test_rec_day_check.py::test_live_p554_occupied_port
```

- 브라우저 체인 시험은 strict XPASS다. 기존 xfail의 사유는 세 번째 개인 노드의 교차 연결 누락이다. 현재 기준의 감사 요약은 개인 C 체인을 포함하고 기존 단언이 통과한다.
- 하네스 핀 시험 두 건은 기준의 `owners2: null`과 실제 두 주인 실행 해시의 불일치로 실패한다. 첫 시험은 `owners2`, 시험용 3주인 핀을 바꾼 두 번째 시험은 `owners3 owners2`를 보고한다. 저장소 루트에서 `/home/box/gate-venv-t/bin/python scripts/harness_plaza_pin_check.py`로 첫 불일치를 재현할 수 있다.
- 포트 점검의 첫 실패는 루프백 19171–19190에서 빈 포트를 얻지 못한 오류였다. 기준 재실행에서는 통과했다.

해당 기존 시험과 핀을 수정하지 않았다. 새 변환 시험에서 결함으로 인해 xfail 처리가 필요한 단언은 발견되지 않았다.

최종 구현으로 같은 전체 게이트를 다시 실행했다. 1,643건 통과, 3건 실패, 1건 건너뜀, 30건 xfail이었다. 실패 세 건은 기준에서 재현된 브라우저 strict XPASS와 하네스 핀 두 건이다. 포트 시험은 통과했다. 최종 로그는 `/tmp/q754-evidence/final-gate/pytest.log`에 있다.
