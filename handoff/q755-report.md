보안 감사 대상

- `scripts/harness_plaza_rehearsal.py`는 빌더 데모 표면의 실제 HTTP 응답을 확인하고 고정된 열만 출력한다.
- `gateway/tests/test_harness_plaza_rehearsal.py`는 CLI 계약과 응답 재현성, 출력 범위를 확인한다.
- `security/properties.md`는 LIVE-P603과 시험 노드를 연결한다.
- `handoff/harness-plaza-rehearsal.md`는 실행 방법과 판정 기준을 설명한다.

기준은 재배정 시 확인한 `integration/r21` 8dd0d3390c64545b80f149837003278c94bf0f83이다. 기존 작업 사본은 깨끗했고 c3ca771에서 기준까지 빨리 감았다. `wt-r21`의 HEAD는 32f2e5394171363611e4b89356d4b598bc509375이다.

설계 메모 §6은 접속 점검, 어댑터 장착, 실행과 확인 대기, 주인 확인, 모임 허용, 서명 누락 거부, No Write Down 거부, 감사, 재현 순서다. 화면은 `GET /plaza/`와 `GET /plaza/static/<파일>`로 제공한다. API는 `GET /plaza/api/state`, `POST /plaza/api/attach`, `POST /plaza/api/advance`, `POST /plaza/api/confirm`, `GET /plaza/api/audit`, `GET /plaza/api/export`, `POST /plaza/api/reset`이다. 데모 표면의 빌더가 요청을 실제 `handle`과 `RunStore`에 전달한다. 빌더는 `DEMO_MODE=1`, `BUILDER_SURFACE=demo`로 `python -m deploy.builder_app`을 기동한다.

`deploy.endpoint_check`는 `ok`, `surface`, `checks`를 JSON 한 줄로 출력한다. 기본 행은 메서드, 경로, 기대 상태 코드, 실제 상태 코드, 본문 길이, 통과 여부를 담는다. `--json`은 길이 대신 항목 이름을 담고 통과·실패 집계를 더한다. 리허설 출력은 경로와 원문을 제외한 고정 필드만 사용한다.

제품 코드 변경이 없으므로 변이 검사는 필요하지 않다.

## 실측

저장소 루트에서 `/home/box/gate-venv-t/bin/python scripts/harness_plaza_rehearsal.py --runs 3`을 세 번 실행했다. 각 명령의 벽시계 경과 시간은 Bash의 `time`으로 쟀다.

| 명령 실행 | 내부 실행 | 경과 초 | 종료 코드 | 마지막 줄 |
| --- | --- | --- | --- | --- |
| 1 | 3 | 9.107 | 0 | 재현: 일치 |
| 2 | 3 | 8.965 | 0 | 재현: 일치 |
| 3 | 3 | 9.721 | 0 | 재현: 일치 |

세 출력 파일을 `cmp`로 대조했다. 모두 바이트가 같았고 각 출력 안의 세 표도 동일했다. 다음은 각 실행에서 출력된 표다.

| 단계 | HTTP | 노드 HTTP | 단계 상태 | 판정 | 사유 코드 | 교차 연결 |
| --- | --- | --- | --- | --- | --- | --- |
| H-0 | 200,404,400,405 | - | blocked | 통과 | ok | - |
| H-1 | 200 | - | ready | 통과 | ok | - |
| H-2 | 200 | 202 | waiting_confirm | 통과 | pending_owner_approval | - |
| H-3 | 200 | 200 | done | 통과 | not_your_confirmation | - |
| H-4 | 200 | 200 | done | 통과 | ok | - |
| H-5 | 200 | 403 | done | 통과 | missing_owner_signature | - |
| H-6 | 200 | 403,403 | done | 통과 | no_write_down | - |
| H-7 | 200 | - | done | 통과 | ok | 16 |
| H-8 | - | - | done | 통과 | ok | - |

H-2의 완료 표시는 M9 1~2단계의 개인 저장과 프로필 해제 요청에 적용된다. 공용 게시를 맡는 M9 3단계는 A의 확인을 기다린다. H-3에서 잘못된 주인의 확인을 거부한 뒤 상태와 공개 감사가 유지되는 것을 확인했다. H-5 및 H-6의 403은 각 M9 노드가 반환한 값이다. H-7은 API가 공개하는 노드별 감사 루트 접두사를 포함한 응답을 검증한다. H-8은 원본 HTTP 응답 본문을 메모리에서 대조한다. 기본 실행 횟수에서도 비교가 가능하도록 내부에 비교용 실행 한 번을 추가한다.

신규 시험과 기존 도움말·속성 정의·설계 문서 참조 시험을 `-q -n 4`로 실행해 통과했다. M1 두 번 실행과 핀 검사, 공식 S1~S3 감사 루트 확인을 포함한 시험 5건도 통과했다. 리허설에서 재현된 계약 모듈 결함은 0건이다.

## 작업 커밋

- `d3cd60e` 보안 감사 보고서 초안
- `f2a2b5e` 리허설 명령
- `5e2dce1` LIVE-P603과 시험
- `402b0f6` 사용법
- `68760eb` 세 차례 리허설 실측 보고

## 최종 검증

- 수용 명령 `cd gateway && python -m pytest tests/test_harness_plaza_rehearsal.py tests/test_scripts_help.py -q`를 지정된 가상환경으로 실행해 7건 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 90초에 통과했다. 게이트 집계는 통과 1648건, 실패 0건, 건너뜀 1건, 오류 0건이다.
- 기준 커밋과의 `git diff --check`는 통과했다.
