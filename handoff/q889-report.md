보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `README.md` | 7행. 게이트웨이 기동은 `DEMO_MODE`가 `0` 또는 `1`일 때만 이어진다. 재현 스크립트는 `DEMO_MODE=1`을 요구한다. `GATEWAY_CONNECTION_TOKEN`은 `{`로 시작하는 JSON 객체 문자열이거나 그 파일 경로이고, 없는 경로는 거부된다. 행위자는 `owner-A`, `owner-B`, `owner-C`, `orchestrator`이고 토큰은 서로 다르며 비어 있지 않다. 키와 토큰 값은 없다. |
| `mesh/README.md` | 46행. 등록 `RULE_ID`는 9개이고 이름은 아래 표와 같다. 표의 이름 집합은 `mesh/rules/*.py`의 `RULE_ID`와 같다. 46행 삽입으로 그 아래 줄 번호는 1씩 밀렸다. |
| `gateway/tests/test_readme_rule_count.py` | `LIVE-P735`. 규칙 이름 집합과 46행의 개수, README 7행의 재현 `DEMO_MODE`와 `repro_10x.sh`의 통과 값을 비교한다. |
| `security/properties.md` | `LIVE-P735` 정의. 시험 경로는 위 두 함수다. |
| `handoff/freeze-status-r22.md` | 26·27행. 7행과 46행의 설명을 실행 결과로 고쳤다. 15행의 남은 작업 칸은 이 작업의 수정 범위 밖이다. |
| `handoff/q889-report.md` | 기준 커밋, 실행 값, 시험 종료 코드, 커밋 SHA. |

q889는 `README.md` 7행과 `mesh/README.md` 46행을 재현 스크립트, 토큰 형식, 등록 `RULE_ID`와 맞추고, 그 일치를 `LIVE-P735`로 고정한다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `5e82bd78a9520584d5cf3813bc6486d4be48d21a`이다. 작업 사본의 기준은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `f10a873`의 자손이다. 브랜치는 `q889-readme-rule-count-and-env`이다. 동결일은 2026-12-09이다.

## 목표

`handoff/freeze-status-r22.md` 26·27행이 가리키는 두 README 행을 실행 근거와 같게 고친다. `gateway/scripts/repro_10x.sh`의 `DEMO_MODE` 요구, `gateway/gateway/types.py`의 토큰 형식, `mesh/rules/*.py`의 `RULE_ID` 목록을 실행으로 확인하고 이 보고서에 적는다. `security/properties.md`에 `LIVE-P735`를 정의하고, `gateway/tests/test_readme_rule_count.py`가 문서의 규칙 이름 집합과 `DEMO_MODE` 요구를 코드와 비교하게 한다. 키와 토큰 값은 문서에 쓰지 않는다.

## 실행으로 확인한 값

확인 명령은 `/home/box/gate-venv-t/bin/python`과 `bash gateway/scripts/repro_10x.sh`다. 토큰 값은 보고서에 적지 않는다.

`gateway/gateway/demo.py`의 `require_explicit_demo_mode`는 `DEMO_MODE`가 `0` 또는 `1`일 때 그 값을 돌려준다. 미설정, 빈 문자열, `2`, `true`, 앞 공백이 있는 `1`은 `DEMO_MODE must be set to '1' or '0'`로 거부한다.

`gateway/scripts/repro_10x.sh`는 `DEMO_MODE`가 `1`이 아니면 종료 코드 1과 `repro_10x: DEMO_MODE=1 is required`를 낸다. 미설정, 빈 문자열, `0`, `2`가 이 경우다. `DEMO_MODE=1`이고 토큰 변수가 비어 있으면 종료 코드 1과 `repro_10x: GATEWAY_CONNECTION_TOKEN (token table JSON or path) is required`를 낸다. `{`로 시작하는 문자열, 존재하는 절대 경로, 존재하는 상대 경로는 이 관문을 지난다. 없는 절대 경로는 `path does not exist`, 없는 상대 경로는 `neither a JSON object nor an existing file`이다.

`gateway/gateway/types.py`의 `_parse_connection_token_env`가 받는 행위자는 `owner-A`, `owner-B`, `owner-C`, `orchestrator`다. 네 행위자의 서로 다른 비어 있지 않은 토큰을 담은 JSON 객체, 앞 공백이 있는 같은 객체, 그 객체의 파일 경로는 통과한다. 행위자 누락, 빈 값, 중복 값, `CANARY_TOKEN`과 같은 값, 객체가 아닌 JSON, 파일이 아닌 일반 문자열, 공백만 있는 값은 거부한다.

`mesh/rules/*.py`의 `RULE_ID`와 `KEY_PREFIX`는 아래 9개다. 측정 당시 `mesh/README.md`의 `.v1` 이름 집합은 이 9개와 같다. 그때 46행은 빈 줄이고, 이름과 접두사는 53행부터 61행의 표에 있었다. 수정 뒤 46행은 등록 개수 9와 아래 표를 가리킨다.

| 모듈 | RULE_ID | KEY_PREFIX |
| --- | --- | --- |
| `care_status.py` | `care-status.v1` | `care-` |
| `deal_offer.py` | `deal-offer.v1` | `deal-` |
| `meeting_decision.py` | `meeting-decision.v1` | `decision-` |
| `meeting_reply.py` | `meeting-reply.v1` | `reply-` |
| `meetup_propose.py` | `meetup-propose.v1` | `meetup-` |
| `plaza_profile.py` | `plaza-profile.v1` | `plaza-` |
| `slot_availability.py` | `slot-availability.v1` | `avail-` |
| `team_status.py` | `team-status.v1` | `team-` |
| `work_handoff.py` | `work-handoff.v1` | `handoff-` |

`mesh/tests/test_rules_registry.py`의 기대 집합은 위 파일의 `RULE_ID`로 만들어진다. 규칙 파일과 그 시험은 그대로다. 제품 코드 `gateway/gateway`의 변경은 없다. 변이 검사는 필요 없다. 통합 담당의 `handoff/hr/mutlock2.sh` 대상이 아니다. M1 18단계 감사 루트와 공식 S1~S3 핀은 그대로다. 시험은 `LIVE-P735`의 문서 대조 두 함수다.

## 시험

작업 디렉터리는 `gateway/`이고, 명령은 `/home/box/gate-venv-t/bin/python -m pytest <대상> -q -n 2 -p no:cacheprovider`다. 아래는 순서대로 한 번씩 실행했고 종료 코드는 모두 0이다.

- `tests/test_readme_rule_count.py`
- `tests/test_docs_property_ids_defined.py`
- `tests/test_design_docs_property_refs.py`
- `tests/test_properties_table_format.py`
- `tests/test_properties_test_paths.py`
- `tests/test_properties_nodes_exist.py`
- `tests/test_report_headers.py`
- `tests/test_readme_run_list.py`
- `tests/test_readme_commands_exist.py`

## 커밋

첫 커밋은 보고서 초안 `b3c3b99581be164ce9446492707e14282a92ba86`이다. 실행 값은 `128c0b4e5938a671f289f370cf3130bbb3bdbf23`이다. README 두 행은 `e38f7501bfc2b92ad579cdf199d97513dd7e13d4`이다. `LIVE-P735` 정의와 시험은 `8c8e27fdc209ea72a54e6232df6bdca96be07fa3`이다. 동결 현황 26·27행은 `79bce745f4d8240a21d4587aa67e9b9f6cf5cbe5`이다. 시험 결과 보고서 커밋은 `5ff5f653771a5af7ee0d6f979811854d99b74305`이다.

이 작업에서 띄운 `mesh.node`는 없다. `/tmp`의 확인용 토큰 파일은 지웠다.
