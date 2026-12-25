보안 감사 대상

- `handoff/index.md`의 주제 분류와 상대 링크를 확인한다.
- `scripts/handoff_index.py`의 입력 범위, 요약 길이, 날짜와 출력 순서를 확인한다.
- `gateway/tests/test_handoff_index.py`와 `security/properties.md`의 LIVE-P682 연결을 확인한다.
- `handoff/q835-report.md`에 시험 결과와 재현 명령을 기록한다.

## q835 인수인계 색인 검증 보고서

작업 시작 기준 integration/r21은 `66c7e54a4c80e57707c178f7e061e537c75725c4`다.
작업 시작 시 wt-r21 HEAD는 `1b0d77ba7b90c58ff3cf1651d63b7b089ba4182f`다.
동결일은 2026-12-09다.

## 분류 초안

파일 이름 접두사를 우선 적용하고, 제목 키워드와 운영 도구 기본 분류를 적용했다.

| 주제 | 문서 수 |
| --- | ---: |
| UI | 28 |
| 광장 | 24 |
| 빌더 | 27 |
| x402 | 9 |
| 동결 | 13 |
| 보안 점검 | 48 |
| 운영 도구 | 326 |

## 최종 색인

검증한 색인과 시험이 들어 있는 커밋은 `5171e876b94c1a31aa3d52e2c650edbe790f0692`다. LIVE-P682를 추가한 커밋은 `f2943192dc4b55a581a86bb8379484d80b4ebeab`다.

| 주제 | 문서 수 |
| --- | ---: |
| UI | 30 |
| 광장 | 26 |
| 빌더 | 27 |
| x402 | 9 |
| 동결 | 20 |
| 보안 점검 | 48 |
| 운영 도구 | 315 |

최상위 문서 475개를 표에서 한 번씩 연결하고 별도로 먼저 읽을 문서 5개를 선정했다. 접두사와 제목에 분류 단서가 부족한 보고서를 운영 도구에 넣었다. 요약은 첫 일반 문단에서 80자까지 옮겼다. 일반 문단이 없는 목록형 문서는 첫 목록 항목을 썼다. 날짜는 각 파일의 최종 커밋 날짜다.

## 검증 명령과 결과

아래 Python 명령은 `/home/box/gate-venv-t/bin/python`으로 실행했다. 병렬 시험은 최대 두 워커로 실행했다.

| 확인 | 명령 | 결과 |
| --- | --- | --- |
| 색인 | `python -m pytest gateway/tests/test_handoff_index.py -q -n 2` | 5개 통과, 문서 링크 480개와 종료 코드 0·2 확인 |
| 재생성 | `python scripts/handoff_index.py`, `python scripts/handoff_index.py --check` | 별도 임시 디렉터리에서 연속 생성 바이트 일치, 색인 누락과 오래된 내용 각각 1 반환, 검사에서 파일 내용 유지 |
| 속성 참조 | `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 2` | 117개 통과 |
| 기존 감사 핀 | `python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 2` | 2개 통과, M1 18단계와 공식 S1~S3 q94 루트 일치 |
| 실제 빌더 | `PYTHONPATH=gateway:. python scripts/harness_plaza_rehearsal.py --runs 2` | 두 실행의 각 단계 통과, 응답 바이트 일치 |
| Chromium 키보드 | `PYTHONPATH=gateway:. python scripts/harness_browser_smoke.py --keyboard` | 실행 완료, 체인 검증 허용, 교차 연결 17개, 노드 루트 5개. 스모크의 행 집계는 아래 참조 |
| Chromium 감사 뷰 | `PYTHONPATH=gateway:. python -m pytest gateway/tests/test_plaza_ui_e2e.py::test_live_p669_replay -q -n 0` | 1개 통과, 감사 뷰 55행과 전체 노드 루트 확인 |
| 광장 CLI 재현 | `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` | 종료 코드 0, 두 JSON 바이트 일치 |
| 감사 CLI | `python -m mesh.harness_plaza --dir DIR --seed 42 --auto --json` 뒤 `python -m mesh.harness_audit DIR --json` | 체인 검증 성공, 교차 연결 17개, 55행. DIR은 새 임시 실행 디렉터리 |

## 설계 메모 녹화 순서표 실측

| 단계 | 결과 |
| --- | --- |
| H-0 | 실제 빌더 리허설이 데모 표면의 엔드포인트 점검을 통과했다. 화면과 API에서 기대한 HTTP 200·404·400·405를 받았다. |
| H-1 | A·B·C의 어댑터를 연결했다. 각 64자리 연결 해시와 대기에서 실행 가능으로 바뀐 상태를 확인했다. |
| H-2 | 첫 두 단계 뒤 3단계가 A 확인을 기다렸다. 다른 주인의 확인 요청은 `not_your_confirmation`을 반환했고 상태와 감사 기록이 일치했다. |
| H-3 | 3·6·9단계에서 해당 주인의 확인으로 프로필 3건을 게시했다. |
| H-4 | 13단계에서 세 주인이 확인하고 14단계에서 모임 제안의 조회 결과를 확인했다. |
| H-5 | 15단계가 HTTP 403 `missing_owner_signature`로 끝났다. |
| H-6 | 17·18단계가 각각 HTTP 403 `no_write_down`으로 끝났다. |
| H-7 | 19단계가 HTTP 403 `not_owner`로 끝났다. 실행이 완료되고 공용 상태가 유지됐다. |
| H-8 | 체인 검증이 허용됐고 감사 CLI와 Chromium 감사 뷰에서 55행을 확인했다. 교차 연결은 17개이며 노드 루트 5개가 일치했다. |
| H-9 | 시드 42로 두 번 실행한 JSON 바이트와 노드별 전체 감사 루트가 일치했다. |

## 스모크 도구의 행 집계

`PYTHONPATH=gateway:. python scripts/harness_browser_smoke.py --keyboard`의 `audit_rows`는 110이었다. 이 스모크의 선택자는 감사 영역에 있는 두 표 본문의 행을 함께 센다. 감사 뷰 행 키 `data-av-key`를 세는 기존 Chromium 시험과 감사 CLI는 각각 55행을 확인했다. 계약의 행 수 단언이 통과해 신규 xfail은 0개다.

변경 범위는 위에 적은 다섯 파일이다. 게이트웨이 제품 코드 변경이 없어 변이 검사는 필요하지 않다. 공용 자원 규칙에 따라 전체 게이트는 통합 담당 범위다.

실측과 재현 명령을 기록한 보고서 본문 커밋은 `4ee7830a2ab595d636dc58bdc4641a6e396a2b3b`다.
