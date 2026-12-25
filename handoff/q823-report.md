보안 감사 대상

- `web/harness/static/harness.js`에서 비서 모드를 적용하는 요청과 단계 실행 요청의 순서를 확인한다.
- `gateway/tests/test_plaza_ui_e2e.py`에서 실제 빌더와 Chromium으로 비서 연결, 단계 진행, 배지를 확인한다.
- `security/properties.md`에서 LIVE-P670의 시험 연결을 확인한다.
- `handoff/q823-report.md`에 재현 명령과 검증 결과를 기록한다.

작업 시작 시 `wt-r21` HEAD와 `integration/r21` 기준은 모두 `c3ffc51425d58708e56d152c7a22a7a9a40df8dc`다. 기준은 `f10a873`을 포함한다.

## 원인과 수정

기준의 `doAdvance`는 실제 AI 선택 상태에서 실행 버튼을 누를 때마다 `POST /plaza/api/run`을 보냈다. 빌더 접근 로그에서 `/attach` 200 세 건 뒤에 `/run` 200 두 건을 확인했다. `/advance` 요청은 0건이었다. `/run`은 계약대로 실행을 새로 만들고 상태를 응답 최상위에 반환한다. 기존 화면은 `payload.state`만 읽어 화면에 연결 배지 세 개를 남겼다. 상세 상태의 연결과 완료 단계는 각각 0건이었다.

기준 커밋에서 `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_ui_e2e.py::test_live_p669_live -q --runxfail`을 실행하면 `LiveRunResetsOnAdvance`가 발생한다. 요청 순서는 임시 pytest 플러그인에서 시험 빌더의 Uvicorn 접근 로그를 켜 확인했다. 요청 본문과 인증 헤더는 수집 범위에서 제외했다.

화면은 비서 모드가 바뀔 때 `/run`으로 실행을 만들고 최상위 상태를 반영한다. 실행 버튼은 `/advance`를 호출한다. 실제 AI를 시작할 수 없으면 HTTP 409의 안내를 보관하고, 실행이나 확인을 시도할 때 이를 표시한다. 이때 화면의 실제 AI 선택을 유지하고 단계 실행과 확인 요청을 보내지 않는다. ‘처음부터’를 누르면 기존 `/reset` 응답과 화면의 재현 선택을 맞춘다.

수정 후 가짜 OpenAI에 연결한 Chromium 시험의 빌더 요청은 `/run` → `/attach` 세 건 → `/advance` → `/confirm` 순이며 모두 200이다. 첫 실행에서 비서 연결과 실행 ID가 유지되고 1·2단계가 완료된다. 3단계는 해당 주인의 확인을 기다린다. 확인 뒤 배지는 순서대로 `ok`, `info`, `ok`다.

## 변경 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `f1135e4e0bb46243a1a4132ae5c915a57093e381` |
| 모드 선택과 단계 실행 분리 | `5d37c1c0084871b352049f388bf26b77497a1938` |
| xfail 해제와 LIVE-P670 정의 | `7521d0359054006a1085161c1f9f4b7b06f67e54` |
| 실제 AI 사용 불가 안내 시점 유지 | `59bd7dc5cc25f8baa2a76bb1666e1f68c396aa86` |

서버의 전송 선택, 확인 서명과 판정은 기존 코드를 사용한다. 변이 검사 대상인 `gateway/gateway` 변경이 없어 변이 검사가 필요 없다.

## 실행 결과

명령은 작업 사본 루트에서 실행했다. pytest와 핀 검사에는 `/home/box/gate-venv-t/bin/python`을 사용했다.

| 확인 | 명령 | 결과 |
| --- | --- | --- |
| 수정 전 Chromium | `python -m pytest gateway/tests/test_plaza_ui_e2e.py -q -rx` | 3건 통과, 실제 AI 실행 초기화 1건 예상 실패 |
| 수정 후 실제 AI와 키 없는 요청 | `python -m pytest gateway/tests/test_plaza_ui_e2e.py::test_live_p669_live gateway/tests/test_plaza_ui_e2e.py::test_live_p669_missing_key -q` | 2건 통과. 가짜 OpenAI로 첫 3단계를 완료했다. 키 없는 요청은 409 뒤 서버 상태를 유지했다. |
| Chromium과 하네스 병렬 시험 | `python -m pytest gateway/tests/test_plaza_ui_e2e.py web/harness -q -rx -n 4 --tb=short` | 종료 코드 0. LIVE-P670 통과. 아래 기존 결함 7건은 예상 실패다. |
| 속성 문서와 M1 핀 | `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged -q -n 4` | 종료 코드 0. 속성 참조와 M1 18단계 핀 일치 |
| 공식 S1~S3와 M9 핀 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only roots` | 공식 핀 3/3과 M9 일치 |
| 하네스 감사 핀 | `python -m scripts.harness_plaza_pin_check` | 주인 3명과 2명 핀 일치 |
| 시드 42 재현 | `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` | 두 실행의 바이트 일치 |

### 기존 예상 실패 재현

`python -m pytest web/harness -q -rx -n 4 -k 'p604_str_body or p604_none_body or p598_node_roots or p597_done_points or p650_step_19 or p658_step19 or p657_step_text'`의 각 선택식은 아래 시험을 가리킨다. 병렬 시험에서 다음 7건을 확인했다. 각 시험은 기준의 `xfail(strict=True)`를 유지한다.

| 시험 | 결함 |
| --- | --- |
| `test_live_p604_str_body_contained` | 문자열 본문에서 `handle`이 `AttributeError`를 호출자에게 전달한다. |
| `test_live_p604_none_body_contained` | `None` 본문에서 `handle`이 `TypeError`를 호출자에게 전달한다. |
| `test_live_p598_node_roots_hex16` | 감사 노드 루트 요약에 접두사가 포함되어 기대한 16자리 16진수 형식과 다르다. |
| `test_live_p597_done_points_to_visible_roots` | 안내가 가리키는 감사 노드 루트 요약이 16자리 16진수 형식 검사를 통과하지 못한다. |
| `test_live_p650_step_19_public_actor` | 19단계 공개 감사 행의 행위자가 `gateway`로 기록된다. |
| `test_live_p658_step19_deny_on_owner_b` | 19단계 공개 감사 행의 행위자가 `gateway`라 주인 B 아바타에 거부 표시가 붙지 않는다. |
| `test_live_p657_step_text_excludes_profile_keys` | 2·5·8단계의 이름과 한국어 요약에 공용 프로필 키가 포함된다. |

### 전체 pytest 게이트

`GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 1819건 통과, 9건 실패, 1건 오류, 1건 건너뜀, 35건 예상 실패로 끝났다.

기준 `c3ffc51425d58708e56d152c7a22a7a9a40df8dc`의 분리 작업 사본에서 `python -m pytest gateway/tests/test_handoff_links_exist.py gateway/tests/test_ui_overhaul_summary.py -q -n 4 --tb=short`를 실행해 아래 세 검사에서 같은 실패를 재현했다.

| 시험 | 기준 사본 재현 결과 |
| --- | --- |
| `test_live_p510_handoff_links_exist` | `handoff/ui-overhaul-summary.md`의 환영 화면 이미지 링크 대상이 없다. |
| `test_live_p663_cited_paths` | 같은 요약에서 인용한 이미지 경로가 존재하지 않는다. |
| `test_live_p663_comparison_pairs` | 요약의 이미지 목록과 작업 사본의 비교 이미지 목록이 다르다. |

나머지 7건은 대기 시간 초과였다. `test_live_p669_setup_panel`과 `test_live_p669_replay`는 Chromium의 대상 탭 생성에서, `test_live_p602_projection`, `test_live_p602_full_run_reproducibility`, `test_x1_result_hash`, `test_p303_personal_limit_strings_are_absent`, `test_qa_6_standalone_recorded_result[S1-P19-S1]`은 하위 프로세스 응답에서 시간이 초과됐다. 기준 사본의 `test_live_p663_harness_keyboard_advance`도 Chromium 대상 탭 생성에서 시간이 초과됐다.

시간 초과가 발생한 하위 프로세스 시험 5건은 해당 시험 노드만 `-q -n 4 --tb=short`로 다시 실행해 모두 통과했다. 앞선 직렬 대상 시험에서 감사 핀 재계산 하위 프로세스가 한 번 실패했고, 별도 실행에서 Chromium 초기 화면과 `Runtime.evaluate` 응답이 시간 초과됐다. 최종 `python -m pytest gateway/tests/test_plaza_ui_e2e.py web/harness -q`는 종료 코드 0이다. Chromium 4건과 하네스가 통과했으며 하네스의 기존 예상 실패 7건을 확인했다.

전체 게이트와 기준 사본 재현을 기록한 보고서 본문의 커밋은 `db7f2ff5a44207bda9a4b2cac44672a1c3f45f74`다.
