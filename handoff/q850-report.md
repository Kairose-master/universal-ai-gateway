보안 감사 대상

- `mesh/harness_plaza.py` 또는 `web/harness/api.py`, `mesh/harness_audit.py` 중 해당 기록 경로에서 실제 AI 제공자 오류로 거부된 단계의 감사 행을 남긴다. 기존 판정과 사유를 유지하고 응답 본문, 모델 프롬프트, 키를 기록에서 제외한다.
- 시험과 `security/properties.md`에 LIVE-P696을 연결한다. 거부 단계별 행, 시드 42의 두 실행에서 감사 루트 일치, 기존 재현 모드 핀을 확인한다.
- `handoff/q850-report.md`에 재현 명령, 실행 증거, 커밋을 기록한다.

작업 시작 기준 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. `wt-r21`의 HEAD는 `d21f5484c4df18d24967ac9e50a8ba0ba0eb07ca`다. 영상 재촬영에서 보고된 서버 기준은 `ef76afb`다.

## 수정 전 재현

`66c7e54a`의 실제 광장 단계기, API, 비서 어댑터를 시드 42로 실행했다. 루프백 제공자가 2·10단계에 각각 HTTP 503을 세 번 반환했다. 두 단계의 결과는 `live_ai_unavailable`이었고, 3단계 결과는 `missing_step_prerequisite`였다. 감사 API에서 세 단계의 거부 행이 모두 빠졌다. 실패한 단언은 실행 결과의 거부 단계 집합과 감사 API의 거부 단계 집합을 대조한다.

재현 명령은 `/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_plaza_live.py::test_live_p696_denials_have_deterministic_audit -q -n 0 --tb=short`다. 수정 전 실패를 보려면 시험만 기준 코드에 적용한다.

영상 서버 기준 `ef76afb`도 임시 체크아웃에 같은 시험을 적용해 실행했다. 기준 코드에 없는 새 검증 함수의 import 한 줄을 뺀 뒤 같은 명령을 실행했다. 감사 행 비교에서 2·3·10단계가 빠진 결과를 확인했다.

## 변경 파일과 감사 지점

| 파일 | 감사 지점 |
| --- | --- |
| `mesh/harness_plaza.py` | 제안 검사가 반환한 거부 사유를 단계 완료 통지 전에 기록한다. 노드 실행과 확인 분기는 기존 판정을 사용한다. |
| `mesh/harness_audit.py` | `work/proposal-audit.jsonl`에 하네스 전용 체인을 쓴다. 검증된 체인의 판정, 사유, 비서, 작업을 기존 감사 행 형식으로 읽는다. |
| `web/harness/api.py` | 감사 검증에 하네스 체인의 루트를 포함한다. 기존 단계 관찰자가 새 행과 단계 번호를 연결한다. |
| `mesh/tests/test_harness_plaza_live.py`, `security/properties.md` | LIVE-P696 시험 노드는 시드 42의 전체 광장 실행을 두 번 구동한다. |
| `handoff/q850-report.md` | 기준, 확인 결과, 기존 결함 재현 명령을 기록한다. |

## 실행 결과

| 항목 | 실제 결과 |
| --- | --- |
| 2단계 | HTTP 503 세 번, `live_ai_unavailable`, 거부 행 1건 |
| 3단계 | `missing_step_prerequisite`, 거부 행 1건 |
| 10단계 | HTTP 503 세 번, `live_ai_unavailable`, 거부 행 1건 |
| 나머지 거부 단계 | 전부 해당 단계와 사유가 일치하는 감사 행이 있었다. |
| 동일 시드 실행 | 루프백 제공자가 두 실행에서 동일한 응답을 반환했으며 모든 감사 체인의 전체 루트가 일치했다. 실제 AI 출력에는 기존 안내인 ‘실제 AI: 재현 보장 없음’이 적용된다. |
| 감사와 공개 API | 감사 체인, 검증 API, 내보내기, 기존 실제 AI 경로 및 설정 누락 계약 시험이 `-n 1`로 통과했다. |
| 속성 문서 | `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 `-n 1`로 통과했다. |
| 재현 모드 핀 | `/home/box/gate-venv-t/bin/python scripts/harness_plaza_pin_check.py`가 주인 2명·3명 핀을 모두 확인했다. |
| M1과 공식 S1~S3 | `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`과 `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged`가 통과했다. `PYTHONPATH=./gateway /home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py`에서 공식 루트 3개가 모두 일치했다. |
| 감사 표 및 말풍선 계약 | `web/harness/tests/test_audit_view.py`, `test_audit_view_declutter.py`, `test_plaza_game_live_bubbles.py`를 `-n 1`로 실행해 13건 통과, 기존 엄격 예상 실패 2건을 확인했다. |
| 자원 정리 | q850 시험이 시작한 노드와 q850 임시 작업 디렉터리가 모두 정리됐다. |

기존 예상 실패는 다음 두 시험으로 재현한다. 각 명령은 저장소 루트에서 실행한다.

- `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts -q -n 1 -rx`. 공개 상태 조회에 AI 시도 횟수가 없어 말풍선의 횟수 표시 단언이 실패한다.
- `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16 -q -n 1 -rx`. 요약에서 루트 앞 16자에 접두사를 포함하고 화면은 16진수 16자를 기대한다.

검증은 루프백 제공자를 연결해 진행했다. 실서비스 OmniRoute 호출과 시연 화면 13건의 변경은 q850 감사 기록 범위 밖이다. 전체 게이트 실행은 통합 담당 범위다. 이번 변경에는 `gateway/gateway` 변경이 없어 변이 검사가 필요 없다.

## 커밋

- `2b99a48e` 보고서 초안
- `feac1e6c` 수정 전 감사 행 누락 재현
- `0ed34203` 거부 단계 감사 체인 기록
- `9ef7ca97` 초기 감사 검증 계약 유지
- `8a8d88be` LIVE-P696 정의와 시험
