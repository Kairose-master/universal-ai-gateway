보안 감사 대상

## 변경 파일

| 파일 | 감사 지점 |
| --- | --- |
| `scripts/report_lint.py` | 필수 절과 SHA 문맥, Git 커밋 객체 확인, 저장소 경로 경계, JSON과 종료 코드 |
| `handoff/report-lint-allow.txt` | 기준 보고서의 예외가 보고서명·유형·값 단위로 적용되는지 확인 |
| `handoff/r22-batch10-report.md` | q805~q839의 병합 SHA, 도달 범위, 브리프 시험 결과와 CI 수정 이력 대조 |
| `gateway/tests/test_report_lint.py` | 임시 저장소의 정상·누락·가짜 SHA와 예외 범위 검사 |
| `security/properties.md` | LIVE-P687과 시험 노드 연결 |
| `handoff/q840-report.md` | 실행 결과와 기준 및 작업 커밋 |

## 목표

작업 보고서의 형식과 참조를 확인하고 batch10 병합 기록을 마무리한다. 하네스 광장 계약은 병합된 SDK, 코어, 감사, API, 정적 화면과 빌더 연결로 확인한다. 동결일은 2026-12-09다.

## 결과

q700~q839 범위에 있는 보고서 124개를 읽었다. 자주 쓰인 표제는 커밋, 시험, 기준, 검증, 실행 결과다. 변경 파일은 머리 표에도 적는다. 커밋은 백틱을 씌운 전체 40자리와 축약 7자리 이상을 사용하고, 본문에는 감사 루트와 트리 해시도 섞여 있다.

검사기는 필수 절 네 개와 기존 표제 변형을 인식한다. 본문의 전체 SHA와 커밋 문맥의 축약 SHA에 `git cat-file -e`를 적용한다. 로컬 Markdown 링크와 인라인 코드의 저장소 상대 경로를 확인한다. 인라인 경로는 저장소의 기존 최상위 디렉터리 또는 변경 파일 목록을 기준으로 식별한다. 기존 보고서에는 예외 1,062건을 명시했고 q840의 예외는 0건이다.

| 확인 | 실행과 결과 |
| --- | --- |
| 보고서 표와 JSON | 가상환경의 `python scripts/report_lint.py`와 `python scripts/report_lint.py --json`이 각각 종료 코드 0이다. 보고서 340개를 검사했고 JSON 두 회의 바이트가 일치했다. |
| 대상 pytest | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest`에 아래 대상 파일을 지정하고 `-o addopts= -q -n 2 --dist loadfile`을 적용했다. 133건 통과했다. |
| SDK·코어·감사·API | `mesh/tests/test_harness_integration.py::test_live_p590_harness_integration`에서 실제 `RunStore`와 `handle`로 시드 42 실행을 두 번 완료했다. 세 어댑터의 연결, 확인 순서, 잘못된 주인 확인의 상태 보존, 단계 판정, 전체 응답과 노드별 감사 루트 일치가 통과했다. |
| 실제 빌더와 화면 | `gateway/tests/test_plaza_ui_e2e.py::test_live_p669_replay`를 직렬 실행해 1건 통과했다. Chromium과 자동 실행의 노드별 감사 루트가 일치했고 감사 55행과 교차 연결 17개를 확인했다. |
| 빌더 데모·MCP 경계 | `deploy/tests/test_plaza_e2e.py::test_live_p590_plaza_e2e`를 직렬 실행해 1건 통과했다. 데모 표면의 정적 바이트와 API 흐름, MCP 표면의 404를 확인했다. |
| 모바일 | `gateway/tests/test_mobile_390_layout.py::test_live_p675_mobile_390_layout`을 직렬 실행해 1건 통과했다. |
| q831 | 병합 커밋에서 대상 시험, 두 스크립트와 의존 SDK·메시를 임시 디렉터리에 추출해 `python -m pytest gateway/tests/test_llm_endpoint_probe.py -q -n 2`로 11건 통과했다. 첫 추출은 SDK 의존 파일이 빠져 모듈 가져오기 오류가 났다. |
| 배치 기록 | 로컬 병합 이력에서 q805~q830은 시작 통합 기준, q831~q837은 시작 wt-r21 기준에 포함됨을 확인했다. q838과 q839의 병합 SHA는 로컬 이력에서 확인되지 않았다. |
| 정리 | `git diff --check`를 통과했다. q840이 띄운 메시 노드와 q840 임시 디렉터리가 남지 않았다. |

병렬 대상은 `gateway/tests/test_report_lint.py`, `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `gateway/tests/test_report_headers.py`, `gateway/tests/test_properties_nodes_exist.py`, `mesh/tests/test_rules_registry.py`, 위 하네스 통합 노드, `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin`, `gateway/tests/live/test_official_roots.py`다. M1 18단계와 공식 S1~S3 q94 핀을 확인했다. 하네스 재현 시험은 기존 노드를 사용했다(속성 ID 없음).

대상 실행에서 통합 계약의 새 결함은 발견되지 않았다. 새 xfail은 없다. 보안 판정과 제품 코드는 기준 상태다. 변이 검사는 필요 없다. 자원 규칙에 따라 전체 게이트와 변이 검사를 실행하지 않았다.

LIVE-P23 워크플로는 `gateway` 디렉터리 전체의 Git 트리 값을 비교한다. 이번 시험 파일 추가로 `git rev-parse HEAD:gateway`는 앞 여섯 자리 `126406`을 반환하고 워크플로 핀의 앞 여섯 자리는 `aa4789`다. 워크플로 핀 파일은 이 브리프의 수정 범위 밖이므로 통합 시 갱신이 필요하다.

## 커밋 SHA

| 커밋 | 내용 |
| --- | --- |
| `66c7e54a4c80e57707c178f7e061e537c75725c4` | 시작 시 integration/r21 |
| `b0a93fd7cf59d744f796c5a062532598af0bf486` | 작업 시작 시 wt-r21 HEAD |
| `eda6c27` | 첫 커밋, q840 보고서 초안 |
| `3db7cc1` | 보고서 검사 도구 |
| `4ae4218` | LIVE-P687과 시험 |
| `f463661` | 기준 보고서의 예외 목록 |
| `6ced3cd` | batch10 병합 및 CI 이력 |
| `69c7fe9` | 변경 파일 목록의 새 디렉터리 경로 검사 |
| `205e5a8` | batch10 모바일과 엔드포인트 시험 결과 |
| `25769f2` | q840 검증 결과 보고 |

작업 커밋은 q840-report-lint 브랜치에 기록했다. push는 하지 않았다.
