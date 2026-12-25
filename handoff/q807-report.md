보안 감사 대상

- `handoff/harness-plaza-operator-guide.md`의 단계 수, 화면 조작, 명령과 거부 사유를 확인한다.
- `handoff/harness-plaza-plan.md`의 계약과 녹화 순서를 확인한다.
- `gateway/tests/test_operator_guide_steps.py`와 `security/properties.md`의 LIVE-P654 연결을 확인한다.
- 이 보고서에서 문서 대조와 실제 실행 결과를 확인한다.

작업 시작 시점의 integration/r21과 wt-r21 HEAD는 모두 `711246797726f0bf910ad8354354ee2b4148900d`다. 동결일은 2026-12-09다.

## 문서 대조표

| 문서 | 기존 설명 | 실제 실행에서 관찰한 값 | 반영 |
| --- | --- | --- | --- |
| 운영자 안내서 | 단계 범위 1~19, 상태를 `blocked`, `waiting_confirm`, `done`으로 안내 | CLI 19단계. 브라우저 첫 화면 `ℹ 막힘`, 3단계 `⏳ 확인 대기`, 마지막 거부에 `✕ 거부` | 단계 수를 제목 아래에 명시하고 API 상태와 화면 문구를 구분한다. |
| 운영자 안내서·설계 메모 | 주인별 확인 버튼, 감사 중심 화면 | Chromium에서 `하네스 광장`, 인라인 확인 카드, `다른 주인이 대신 확인 시도`, `하네스 공용 메모리`를 확인했다. 대리 확인이 `not_your_confirmation`을 표시하고 단계 3 상태를 유지했다. 공용 메모리는 처음 0건, 단계 3 직후 1건, 단계 13 직후 4건이다. | 확인 카드와 공용 메모리를 녹화 순서에 넣는다. |
| 운영자 안내서·설계 메모 | 안내서에는 19단계 철회 거부가 있고 설계 순서표에는 없다 | CLI에서 단계 15 `missing_owner_signature`, 17·18 `no_write_down`, 19 `not_owner` 모두 403이다. Chromium이 같은 사유를 표시하고 19단계 뒤에도 공용 메모리가 4건이다. | 설계에 19단계를 명시하고 마지막 철회 거부를 녹화한다. |
| 운영자 안내서·설계 메모 | 감사 문구 `ok`, 요약 루트 앞 16자 | Chromium에 `체인 검증 ✓ 허용`, 교차 연결 17, 행 수 55가 나온다. 감사 CLI는 `summary.nodes`에 `sha256:`을 포함한 앞 16자, 화면은 16진수 9자를 표시한다. | 화면 문구와 JSON 값을 각각 적는다. |
| deploy/BUILDER.md·운영자 안내서·설계 메모 | 빌더 문서는 `run_local.sh plaza`와 `--plaza`를 설명하고 녹화 사전 점검에는 `--plaza`가 없다 | `bash deploy/run_local.sh plaza --port 8766`은 준비 로그와 광장 URL을 출력했다. `python -m deploy.endpoint_check --base http://127.0.0.1:8766 --surface demo --extra --plaza`는 종료 코드 0, 광장 초기 상태는 19단계다. | 두 문서에서 광장 기동·점검 명령을 맞춘다. |
| handoff/plaza-live-ai.md·설계 메모 | 재현과 실제 AI를 각각 시작 버튼으로 고른다 | Chromium 상단의 `비서` 선택에 `재현(기본)`과 `실제 AI`가 있다. 초기 상세 상태의 `assistant_mode`는 `replay`다. | 안내서와 설계에 현재 선택 UI와 녹화 모드를 적는다. 실제 공급자 호출은 검증 범위 밖이다. |
| 운영자 안내서·설계 메모 | 광장 연출과 감사 판정 필터 안내가 없다 | Chromium에서 `광장`의 `연출 속도`와 감사 필터를 확인했다. `deny` 선택 시 거부 4행이 남는다. | 화면 이름과 거부 행을 찾는 방법을 적는다. |
| 운영자 안내서 | 서버·재현·핀·브라우저 사전 점검 | 단독 서버 점검 `200 2470`, 재현 `repro OK`, 핀 `pin OK owners3 owners2`, 브라우저 결과 `chain_verdict: ok`를 확인했다. | 고정 응답 바이트 수 대신 HTTP 200을 확인하고 감사 수치를 유지한다. |

M1과 S1~S3 핀을 포함한 기존 시험 `mesh/tests/test_scenario_m9.py`, `mesh/tests/test_m9_owner_c.py`에서 20건이 통과했다. 제품 코드 변경이 없어 변이 검사는 필요 없다.

## 검증 기록

- Python 3.13.5 환경에서 안내서 명령을 실행했다. 빌더는 `builder-ready mode=demo port=8766 endpoints=5`와 광장 주소를 출력했다. `python -m deploy.endpoint_check --base http://127.0.0.1:8766 --surface demo --extra --plaza`는 18행이 통과했고 광장 네 행의 HTTP 상태는 200, 200, 400, 404였다.
- 빌더와 단독 서버에서 Chromium으로 주인 A·B·C 연결부터 단계 19까지 진행했다. 초기화 뒤 단계 1의 API 상태는 `blocked`였다. 단독 서버에서 실행 중 기록한 노드 PID 5개의 종료도 확인했다. 안내서의 종료 절차에는 검증한 초기화 후 Ctrl+C 순서를 넣었다.
- `python -m mesh.harness_plaza --dir DIR --auto --json`과 `python -m mesh.harness_audit DIR --json`은 같은 실행 디렉터리의 19단계와 감사 결과를 냈다. `bash scripts/harness_plaza_repro.sh`는 두 실행의 JSON 바이트 일치를 확인했다. `python scripts/ci_audit_roots.py`는 q94의 S1~S3 루트 3개가 모두 일치한다고 보고했다.
- `handle`과 실제 `RunStore`에 연결 전 실행, 등록되지 않은 어댑터, 잘못된 JSON, 없는 경로, 허용하지 않은 메서드, 본문 상한 초과, 두 주인 구성의 주인 C 연결을 요청했다. 순서대로 `blocked`, `invalid_input`, `invalid_json`, `not_found`, `method_not_allowed`, `body_too_large`, `unknown_owner`였다.
- 병렬 통합 시험의 첫 실행에서 `test_live_p590_plaza_e2e`의 빌더 기동이 30초를 넘었다. 재시험 명령 `PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_plaza_e2e.py -q -n 4`는 통과했다. 같은 첫 실행에서 실제 하네스 통합과 19단계 보호 시험은 통과했다.
- 외부 빌더 배포 주소와 실제 AI 공급자를 사용한 검증은 수행 범위에 포함하지 않았다. 로컬 빌더와 단독 서버의 재현 경로에서 화면과 판정을 검증했다.

## 변경 커밋

| 내용 | SHA |
| --- | --- |
| 시작 기준과 감사 범위 | `d16525ccfea096f3d76cb4ace75e670475a33ec1` |
| 문서 대조표 | `fa7157610aae715d575da82dc14f02daba158772` |
| 두 문서 갱신 | `65c19b50668f8b9f43277dafcba47cfc39bfe193` |
| LIVE-P654와 시험 | `ab485f3dd621f10da9faeafec7870a2220de4b8f` |
| 명령 경로와 키 검사 출력 보완 | `764d3b4381fec1d15ce8e2285a795857632b9978` |
| 광장 연출과 감사 필터 | `3024e258b6a3e2cdd336dad3b9bbdea880158609` |
| 실제 명령 검증 기록 | `40ef5f3091a402cbdd5858e8e574b4445757d16c` |

## 최종 시험 결과

- `python -m pytest gateway/tests/test_operator_guide_steps.py -q`에서 3건이 통과했다. 지정된 가상 환경의 `-n 4` 실행에서도 새 시험, 기존 안내서 명령 검사, 두 속성 참조 검사가 모두 통과했다.
- `GATE_VENV=/home/box/gate-venv-t bash scripts/ci_gate.sh --only pytest`에서 1790건 통과, 1건 건너뜀, 기존 xfail 34건을 확인했다. 로그는 `/tmp/q807-gate.pbFnvI/pytest.log`에 있다.
- 기준 커밋과 최종 변경을 대조해 M1 18단계 핀, q94의 S1~S3 핀, 기존 시험의 기대값이 유지됨을 확인했다. 변경은 q807 브랜치에 커밋했다.
