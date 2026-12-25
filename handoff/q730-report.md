보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/harness_plaza.py` | 꽂기 전 실행 차단, 단계별 주인 서명, 기존 노드 판정과 감사 기록 전달 |
| `mesh/tests/test_harness_plaza.py` | 확인 순서, 잘못된 확인 거부, 기존 M9 판정, 재현성과 개인 원문 검색 |
| `security/properties.md` | LIVE-P571 정의와 시험 연결 |
| `handoff/q730-report.md` | 실행 증거와 사용법 |

작업을 시작할 때 `wt-r21`의 HEAD와 `integration/r21`의 최신 SHA는 모두 `c9b104425034feba49280dba40ca22e459713a04`였다. 이 커밋에는 `f10a873`이 포함된다.

| M9 단계 | 동작 | 확인 서명 |
| --- | --- | --- |
| 1, 4, 7 | 개인 원문 저장 | 없음 |
| 2, 5, 8 | 프로필 기밀 해제 요청 | 없음 |
| 3 | A 프로필 게시 | owner-A |
| 6 | B 프로필 게시 | owner-B |
| 9 | C 프로필 게시 | owner-C |
| 10, 11, 12 | 공용 프로필 읽기 | 없음 |
| 13 | 토요일 모임 제안 | owner-A, owner-B, owner-C |
| 14 | 토요일 모임 제안 읽기 | 없음 |
| 15 | 일요일 모임 제안의 서명 누락 거부 | owner-A, owner-B. owner-C 서명은 M9 재현을 위해 생략한다. |
| 16 | 개인 항목 읽기 | 없음 |
| 17 | 광장 키 쓰기 거부 | 없음 |
| 18 | 오염된 세션의 일요일 모임 제안 거부 | owner-A, owner-B, owner-C |

`mesh.launch.init`으로 묶음을 만들고 `mesh.m9_nodes`의 위상대로 노드를 띄운다. `mesh.run_demo.run_tool`로 기존 비서와 주인 CLI를 실행한다. 실제 노드가 등급, 오염 전파, 서명 검증, 승인 누락, No Write Down을 처리하므로 단계기는 실행 시점을 제어하고 응답 값을 전달한다. `mesh.meetup`의 관련 주인 검사와 승인 검증이 기존 요청 경로에서 실행된다. `mesh.rehearsal`처럼 포트를 루프백 19000번대로 제한한다.

## 사용법

빈 묶음 디렉터리를 지정해 자동 실행한다.

```sh
python -m mesh.harness_plaza --dir /tmp/plaza-demo --auto --json
```

자동 실행은 A, B, C에 각각 `openai`, `anthropic`, `mcp`를 꽂는다. JSON의 `state`에는 최종 상태, `steps`에는 실제 노드 판정, `audit`에는 체인 검증 결과가 들어 있다. 묶음 위치는 `audit_dir()`에서 얻는다.

수동 진행은 `HarnessPlazaRun(directory)`를 만들고 세 주인의 `attach(owner, adapter)`를 호출한다. `advance()`는 서명이 필요 없는 단계를 실행한 뒤 다음 확인 지점에서 멈춘다. `state()`에서 `next` 단계의 `confirm_by`를 읽고 해당 주인의 `confirm(owner)`을 호출한다. 다중 서명에서는 같은 단계에서 다음 주인으로 넘어간다. 해당 단계의 마지막 서명 뒤에는 `advance()`를 다시 호출한다. 실행을 끝낼 때 `finally`에서 `close()`를 호출한다.

작업 기준에 SDK 꽂기 모듈이 없어 레지스트리 기반 모의 함수로 실제 노드 실행을 검증했다. 생성자의 `attach_record=` 인자로 모의 함수를 주입할 수 있다. SDK 모듈이 설치되면 기본 경로는 그 모듈의 `attach_record`를 사용한다. 기존 묶음 생성기가 시연용 인증 자료를 생성한다. 포트와 인증 자료는 JSON과 감사 레코드에 포함되지 않는다.

## 실행 증거

| 검사 | 실제 결과 |
| --- | --- |
| 시드 42의 자동 실행 2회 | JSON 각각 13,222바이트. `cmp` 일치. SHA-256은 두 파일 모두 `0c3915ce0a0e40b055a6a01a3256c5012bbc06643796f899438aa6f7fb24c938`이다. |
| `advance`·`confirm` 교차 수동 실행 | 최종 `state`, 18단계 결과, 감사 결과가 자동 실행과 일치했다. |
| 꽂기 전 실행 | 꽂힌 주인 0명, 1명, 2명에서 총 3회 `blocked`였다. |
| 잘못된 주인의 확인 | 11개 확인 지점에서 모두 `not_your_confirmation`을 반환했다. 거부마다 상태가 일치했다. |
| M9 기준 실행과 대조 | 18단계의 판정, 사유, HTTP, 레코드 해시, 오염도와 등급이 일치했다. 노드 5개의 검증 결과와 감사 루트가 같았고 교차 연결은 16개였다. |

| 단계 | 하네스 및 기존 M9 판정 | 사유 | HTTP | 공용 저장소 대조 |
| --- | --- | --- | --- | --- |
| 1 | allow | ok | 200 | |
| 2 | pending | pending_owner_approval | 202 | |
| 3 | allow | ok | 200 | |
| 4 | allow | ok | 200 | |
| 5 | pending | pending_owner_approval | 202 | |
| 6 | allow | ok | 200 | |
| 7 | allow | ok | 200 | |
| 8 | pending | pending_owner_approval | 202 | |
| 9 | allow | ok | 200 | |
| 10 | allow | ok | 200 | |
| 11 | allow | ok | 200 | |
| 12 | allow | ok | 200 | |
| 13 | allow | ok | 200 | |
| 14 | allow | ok | 200 | |
| 15 | deny | missing_owner_signature | 403 | 요청 전후 바이트 일치 |
| 16 | allow | ok | 200 | |
| 17 | deny | no_write_down | 403 | 요청 전후 바이트 일치 |
| 18 | deny | no_write_down | 403 | 요청 전후 바이트 일치 |

M9의 개인 원문 3개를 UTF-8 부분 문자열로 검색했다.

| 실행 | 결과 JSON | 감사 JSONL | 노드 로그 | 공용 저장소 |
| --- | --- | --- | --- | --- |
| 자동 1 | 0 | 0 | 0 | 0 |
| 자동 2 | 0 | 0 | 0 | 0 |
| 수동 | 0 | 0 | 0 | 0 |
| 기존 M9 | 0 | 0 | 0 | 0 |

## 커밋

| 변경 | SHA |
| --- | --- |
| 단계와 서명 경로 조사 | `1f69342eb9047689a447160bd5e08d603bcbf7d5` |
| 단계기 | `84d9d6180b49ff920fdc30723460dc6d1219df2a` |
| 자동 실행과 JSON 출력 | `4df89d9da2eef4fce9ab9a87f23129e56beea6c8` |
| 속성과 시험 | `f85eff722e70bcbeec21051fbb1c9e776ff73a3e` |
| 동시 실행의 포트 선택 | `720369bae9283acee5a87647c11abf4c99ee5f67` |

`gateway/gateway` 제품 코드 변경이 없어 이 변경의 변이 검사는 필요 없다.

## 시험과 핀

| 실행 | 결과 |
| --- | --- |
| 지정 가상환경의 `python -m pytest mesh -q -n 4` | 최종 코드 단독 실행 130건 통과. M1 18단계 핀, M1과 M3~M9 감사 루트 핀, 규칙 레지스트리 검사가 포함됐다. |
| 문서 속성 ID 시험 2개 파일, `-q -n 4` | 종료 코드 0. |
| `scripts/ci_gate.sh --only pytest` | 1,624건 통과, 1건 건너뜀, 예상 실패 29건. 공식 S1~S3의 q94 감사 루트 대조가 포함됐다. |
| 최종 코드에서 자동 실행 2개 동시 기동 | 각 묶음은 서로 겹치지 않는 19000번대 포트 5개를 썼다. JSON 두 바이트열은 위 자동 실행 증거와 일치했고 개인 원문 검색도 0건이었다. |
| 기준 대비 `git diff --check` | 통과. |

게이트웨이 게이트와 병행한 메시 시험 한 회차에서 기존 LIVE-P413의 두 번째 M1 실행이 `hub/shared/store.json`을 찾지 못했다. 해당 회차는 감사 루트 대조까지 도달하지 못했다. 최종 코드로 메시 시험만 다시 돌린 회차에서는 LIVE-P413과 전체 메시 시험이 통과했다.

실행 증거와 사용법을 기록한 커밋은 `b59f8baafd532c4328df81079d4117776bf9215d`이다. 빈 작업 경로와 노드 응답 유무 검사를 추가한 최종 코드 커밋은 `d9ae2242aeffbec5d7d942456784789c2290e662`이다.
