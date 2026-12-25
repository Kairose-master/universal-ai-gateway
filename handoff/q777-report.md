보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/ci_env_parity.sh` | 자식 환경의 허용 목록, 임시 폴더 소유 범위, 종료 코드 |
| `handoff/ci-env-parity.md` | 러너와 작업 상자의 차이, 실제 재현 결과 |
| `gateway/tests/test_ci_env_parity.py` | 목록, 사용법 오류, 폴더 정리, PATH 격리 |
| `security/properties.md` | LIVE-P624 정의와 시험 연결 |
| `handoff/q777-report.md` | 기준, 재현 명령과 검증 결과 |

작업 시작 시 `wt-r21` HEAD 및 `integration/r21` 기준은 `8609b2a90ebee341b8877c6f78043b03daa6f761`이다. 기준은 `f10a873`을 포함한다.

## 검증과 재현

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ci_env_parity.py -q`에서 7개 시험이 통과했다. `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_report_commit_shas.py`를 포함한 병렬 시험은 125개가 통과했다. 별도 임시 상위 폴더에 실제 설치와 시험을 한 뒤 도구가 생성한 하위 폴더가 남지 않았다.
- `scripts/ci_env_parity.sh --keep --json --tests mesh/tests/test_harness_integration.py deploy/tests/test_plaza_e2e.py sdk/tests/test_plaza_attach.py`는 25개가 통과했다. 실제 단계기, SDK 꽂기, API 및 RunStore, 빌더의 `/plaza`를 사용했다. 기존 통합 시험이 시드 42의 두 실행에서 응답 바이트와 감사 루트를 대조했다. 실제 브라우저는 정적 화면을 조작해 감사 53행, 교차 연결 16개, 체인 판정 `ok`를 읽었다.
- `gateway/tests/test_doc_roots_are_pinned.py`에서 M1 시드 42 두 실행의 기존 핀이 일치했다. `scripts/ci_audit_roots.py`에서 공식 S1~S3이 3개 모두 일치했고 `scripts/ci_scenario_roots.py M9`에서 두 실행과 기존 M9 핀이 일치했다.
- 시스템 Python의 녹화 점검은 `httpx` 누락으로 실패 2개, 통과 3개였다. 새 가상환경에서는 5개를 모두 통과했다. 로컬에서 실제 Chromium 실행을 차단했을 때 기존 브라우저 시험의 건너뜀을 도구가 종료 코드 1로 보고했다. 실행 파일 검색 실패도 종료 코드 1이었다. 명령과 권장 조치는 [환경 대조표](ci-env-parity.md)에 적었다.
- 첫 기본 묶음은 공유 루프백에서 LIVE-P598의 감사 바이트 차이(53행과 55행)와 LIVE-P601의 오염도 조회 실패를 검출했다. 재현은 `scripts/ci_env_parity.sh --tests web/harness/tests/test_audit_view.py::test_live_p598_same_seed_same_roots web/harness/tests/test_verify.py::test_live_p601_recompute_and_reproduce`이다. 가상환경의 같은 시험 명령을 `unshare -Urn`과 `ip link set lo up`으로 사설 루프백에서 실행한 기본 묶음은 통과했고 기존 xfail 4개를 집계했다. `mesh/harness_plaza.py`는 `TMPDIR`에 기동 잠금을 두며 노드의 포트 검색 범위는 호스트에서 공유된다. 이 구조에서는 다른 임시 폴더의 실행과 포트 점유가 경합할 수 있다. 모듈 담당이 호스트 수준 잠금 또는 예약 소켓 전달을 검토한다.
- 첫 전체 게이트 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1716개 통과, 4개 실패, 1개 건너뜀, 34개 xfail이었다. LIVE-P504는 새 도움말의 `Usage` 표기를 추가해 수정했다. LIVE-P602 내보내기 재현, LIVE-P603 시연 재현, LIVE-P554 녹화 점검 JSON 재현은 공유 루프백에서 실패했다. LIVE-P603의 두 번째 실행은 H-2에서 HTTP 500을 받았고 LIVE-P554의 두 응답에서는 실패 항목 수가 달랐다. 개별 재현은 다음과 같다.

```bash
/home/box/gate-venv-t/bin/python -m pytest -q -n 4 \
  gateway/tests/test_harness_to_mesh_state.py::test_live_p602_full_run_reproducibility \
  gateway/tests/test_harness_plaza_rehearsal.py::test_live_p603_rehearsal_reproducible \
  gateway/tests/test_rec_day_check.py::test_live_p554_json_repeat
```

## 기준 모듈의 결함

다음 네 단언은 기준의 strict xfail이다. 새 가상환경에서 `--runxfail`로 실행하면 네 건 모두 실패한다. 기존 단언과 xfail 사유를 유지했다.

```bash
"${clean[@]}" python3 -B -m pytest -q -n 4 --runxfail \
  web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained \
  web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained \
  web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16 \
  web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots
```

- `web/harness/api.py`의 `handle`은 직접 호출에서 `str`과 `None` 본문을 받으면 각각 `AttributeError`, `TypeError`를 호출자에게 전달한다. API 담당이 본문 형식을 경계에서 검사한다.
- 감사 요약의 노드 루트에는 `sha256:` 접두사가 들어간다. UI의 16진수 검사에서 해당 값이 걸러진다. 감사 요약과 UI가 루트 접두사 계약을 맞춘다.
- `"${clean[@]}" python3 -B scripts/image_tree_smoke.py --json`은 종료 코드 1이다. 모사 이미지에 `mesh.harness_audit`, `mesh.harness_plaza`, `sdk.assistant_adapters.plaza_attach`, `web.harness.api`가 빠졌다. `/healthz`는 200, `/plaza`와 광장 흐름은 404다. 배포 담당이 이미지 복사 목록과 모사 이미지 목록을 검토한다.

P23의 `HEAD:gateway`에는 새 시험이 포함돼 워크플로 핀과 다르다. 기존 핀은 그대로 두었다. 제품 코드 `gateway/gateway`를 변경하지 않아 변이 검사가 필요하지 않다. 변이 단계는 실행하지 않았다.

후속 기본 실행 `scripts/ci_env_parity.sh --keep --json`은 종료 코드 0, 통과 123개, 기존 xfail 4개였다. 실제 브라우저 재현 노드가 포함됐다.

## 최종 게이트

- 도움말 계약을 수정한 뒤 일반 사용자 환경에서 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 종료 코드 0으로 완료됐다. 1720개 통과, 1개 건너뜀, 34개 xfail이었다.
- 첫 게이트에서 실패한 LIVE-P602, LIVE-P603, LIVE-P554 세 노드는 사설 루프백에서 따로 재실행해 모두 통과했다. 전체 게이트를 `unshare -Urn` 아래에서 진단 실행했을 때는 1647개 통과, 29개 실패, 13개 건너뜀, 32개 오류였다. 이름공간 내부에서 실행 UID가 0으로 매핑되고 외부 MCP의 기존 경로 소유권 검사가 `/`를 거부했다. 이 진단의 보안 설정은 그대로 유지했다.
- LIVE-P504, LIVE-P624, 속성 정의·참조, 보고서 커밋 검사까지 묶은 확인은 126개가 통과했다. `git diff --check 8609b2a HEAD`도 통과했다.
- `roots_load_repro.sh`의 상자 전용 절대 경로 실패를 확인한 뒤 `PYTHON=python3`과 사설 루프백으로 기존 64개 환경·런 조합을 모두 통과했다.

검증 결과와 요청 산출물을 담은 커밋은 `b2ac3779a4a1c232b7c8dc3de1d309decb731ea5`이다.
