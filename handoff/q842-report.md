보안 감사 대상

| 파일 | 감사 확인 지점 |
| --- | --- |
| `handoff/q842-report.md` | 기준 커밋, 실측 결과와 결함 재현 |
| `handoff/judging-demo-runbook.md` | 시연 순서, 기존 판정, 감사 루트, 프로세스 정리 |
| `scripts/runbook_check.py` | 명령 추출, 파일과 도움말 검증, 종료 코드 |
| `gateway/tests/test_runbook_check.py` | 정상, 없는 스크립트, 없는 옵션과 재현성 |
| `security/properties.md` | LIVE-P688 정의와 시험 노드 |

## 목표와 확인 계획

심사 자리에서 빌더의 하네스 광장 19단계와 감사 기록을 재현한다. 저장소 명령과 옵션을 검증하고 시드 42의 감사 루트를 두 번 비교한다. M1과 S1~S3 핀을 확인한다. 동결일은 2026-12-09다.

- 작업 시작 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다.
- 작업 시작 `wt-r21` HEAD는 `ef76afb6e66c21796e48bca3e1fac29c809c9905`다.

## 시연 실측

빌더 `/plaza/`를 Chromium에서 열고 화면의 연결, 실행, 확인, 초기화 버튼을 조작했다. 빌더의 `handle`과 `RunStore`, SDK 어댑터, M9 노드와 감사 검증을 사용했다.

| 항목 | 실측 결과 |
| --- | --- |
| 준비와 상태 고정 | `rerecord_state.py --list-steps`는 0부터 19까지 출력했다. `--check --step 3`은 확인 대기, 감사 4행, 루트 `916972288`을 출력했다. |
| 시작과 연결 | 빌더가 루프백 주소를 출력했다. `deploy.endpoint_check`의 18개 행이 통과했다. 첫 화면의 연결과 감사 행은 0이었다. A openai, B anthropic, C mcp를 꽂은 뒤 연결이 3이었다. |
| 단계 3 확인 거절 | 다른 주인의 확인을 눌렀을 때 화면에 차례 안내가 떴다. API 상태가 그대로였고 공용 항목은 0건, 감사 기록은 4행이었다. |
| 단계 3·6·9 | 해당 주인이 확인할 때 공용 항목은 1 → 2 → 3건, 감사는 10 → 20 → 30행이 됐다. |
| 단계 13 | 세 주인이 확인한 뒤 공용 항목은 4건, 감사는 40행이었다. |
| 단계 15·17·18 | 감사 표에 `missing_owner_signature`, `no_write_down`이 표시됐다. 단계 15 직후 44행, 단계 18 직후 53행이었다. |
| 단계 19 | 완료 상태와 `not_owner`를 확인했다. 공용 항목은 4건이었다. |
| 감사 | 55행, 교차 연결 17개, 검증 성공이다. 화면과 CLI의 루트 표시는 gateway `f96a81c38`, shared `a7541534e`, private-A `59f50bcb1`, private-B `dff166413`, private-C `f33bd93fc`다. |
| 재현과 핀 | `harness-plaza repro OK`, `M9 감사 루트 일치`를 확인했다. M1 18단계 전체 루트는 샘플 핀과 일치했다. `python scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`를 출력했다. |
| 녹화와 정리 | `plaza_record.py`가 약 11초에 `재현`, `프레임 19`를 출력했다. `처음부터` 뒤 연결 0/3, 첫 단계 막힘, 감사 0행을 확인했다. 시연용 프로세스 그룹과 임시 폴더를 정리했다. |

## 기준 사본의 도구와 검증 범위

- `ht-demo-video-kit.md`는 `wt-r21`에서 읽었다. 시나리오 핀 점검은 기준 사본에 있는 `python scripts/ci_scenario_roots.py M9`로 실행했다.
- `mesh.verify_audit` CLI의 계약은 M1의 네 노드다. 차이를 재현하려면 절차서의 `mesh.harness_plaza` 명령 실행 직후 `python -m mesh.verify_audit "$q842_dir/audit"`를 실행한다. 이 경우 네 노드와 15개 교차 연결만 처리하며 `gateway#12: peer_record_hash does not resolve`와 종료 코드 1을 반환한다. 세 주인 절차는 private-C를 포함하는 `mesh.harness_plaza`와 `mesh.harness_audit`의 기존 판정을 사용한다. M1의 지원 경로는 핀과 일치했다. 계약 범위에서 확인한 실패가 없어 xfail을 추가할 시험은 없었다.
- 변경 범위는 보고서 첫 표의 다섯 경로다. 전체 게이트와 변이 검사는 실행 대상에서 제외했다. 제품 코드 변경이 없어 변이 검사 필요 여부는 해당 없음이다.

## 시험과 커밋

`python scripts/runbook_check.py handoff/judging-demo-runbook.md`는 8행 통과, 종료 코드 0이었다. 대상 pytest는 `-n 2`로 실행해 124개가 통과했다.

- `gateway/tests/test_runbook_check.py`
- `gateway/tests/test_docs_property_ids_defined.py`
- `gateway/tests/test_design_docs_property_refs.py`
- `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`

브랜치는 `q842-judging-demo-runbook`이다. 이 보고서를 정리하기 전에 남긴 커밋은 아래와 같다.

- `26fd33294fe83dd69ff18f862e9741abadc019f9` q842 감사 보고서 초안을 남긴다
- `34bbe887bd93f596ebe9b7e726f1c4425fbecca1` q842 절차서 명령의 도움말을 검증한다
- `924c5b69908efcd7a22b968dc1674787533db1ca` q842 LIVE-P688 명령 검증과 감사 루트 재현을 시험한다
- `bfc8ea574a01b894786f4dd30879bf7b95dfbd0c` q842 심사 시연 재현 절차를 기록한다
- `1f775c3426c1b1e169192cdc7d1a3700ca9f61c4` q842 광장 다섯 노드의 검증 결과를 사용한다
- `2ae20c26af76e01da8dd50f77cf7d801851cc341` q842 도움말을 출력하는 모듈로 정상 경로를 확인한다
- `260551475e939199e5a33405f75b4c85a8fc29d7` q842 심사 명령 검증 속성의 절을 추가한다
