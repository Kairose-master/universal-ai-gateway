보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/scenarios/m9_plaza.py` | 주인 2명에서 A·B만 초기화한다. 토요일 제안에 A·B가 서명하고 일요일 제안은 B 서명 누락으로 거절된다. |
| `scripts/ci_scenario_roots.py` | `M9-2owner`가 M9 모듈을 시드 42와 `--owners 2`로 두 번 실행한다. |
| `scripts/scenario_roots.json` | 축소 실행의 네 감사 루트를 고정한다. |
| `mesh/tests/test_scenario_m9_two_owners.py` | 축소 실행 두 번의 루트와 핀, 기본 실행의 핀과 픽스처 바이트를 한 시험에서 확인한다. |
| `security/properties.md` | LIVE-P204의 런 수를 13으로 맞추고 LIVE-P480·LIVE-P481을 정의한다. |
| `handoff/q565-report.md` | 녹화 행별 값과 검증 결과를 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`를 반환했다. `feat/r21-multihost`의 작업 시작점도 같은 SHA이며 `c14071c`를 포함한다. 작업 브랜치는 `q565-m9-two-owner-variant`다.

## 녹화 순서표 M9-0~M9-8에 넣을 값

`RUN="$(mktemp -d)"`에서 `"$PY" -m mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports`를 실행했다. 결과 파일은 `$RUN/mesh-run-m9-2owner.json`이다. 초기화 함수가 런 ID `m9`에서 C를 자동 추가하므로 주인 2명 옵션에서 해당 ID를 `m9-2owner`로 매핑한다. 기본 포트 옵션을 생략하면 빈 포트를 쓴다.

| 장면 | 축소 실행 값 |
| --- | --- |
| M9-0 | 게이트웨이 9100, 공용 9101, 주인 A 9111, 주인 B 9112. 네 노드가 건강 검사를 통과했다. |
| M9-1 | 1~3단계. A가 `plaza-board-game`에 ‘보드게임 관심 있음’을 게시한다. |
| M9-2 | 4~6단계. B가 `plaza-hiking`에 ‘산책 관심 있음’을 게시한다. |
| M9-3 | 10~11단계. A·B 비서가 각각 공용 프로필 두 건을 읽는다. `profiles_seen=true`다. C의 7~9·12단계 번호는 건너뛴다. |
| M9-4 | 13~14단계. 토요일 오후 3시 모임 제안의 `signed_by`는 `["owner-A", "owner-B"]`다. 비서 B가 제안을 읽고 `meeting_confirmed=true`다. |
| M9-5 | 15단계. `missing_owner=owner-B`, `approvals=["owner-A"]`, `missing_owner_signature` 403이다. 거절된 제안의 공용 게시 건수는 0이다. |
| M9-6 | 16단계의 개인 읽기는 200이다. 17~18단계의 공용 쓰기와 전원 서명 모임 제안은 `no_write_down` 403이다. |
| M9-7 | 교차 연결 12건. `chains_ok`와 `steps_ok`는 참이며 개인 원문과 시크릿 유출 건수는 0이다. 아래 표에 노드별 루트를 적었다. |
| M9-8 | `"$PY" scripts/ci_scenario_roots.py M9-2owner`의 대조 대상은 아래 네 루트다. 성공 문구는 `M9-2owner 감사 루트 일치`다. |

| 노드 | 고정 포트 | 감사 레코드 | 감사 루트 |
| --- | ---: | ---: | --- |
| private-A | 9111 | 6 | `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5` |
| gateway | 9100 | 25 | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |
| shared | 9101 | 6 | `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5` |
| private-B | 9112 | 4 | `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19` |
| private-C | 미기동 | 0 | 없음 |

## 검증

고정 포트 시연은 종료 코드 0을 반환했다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

- `scripts/ci_scenario_roots.py` 전체 실행에서 13개 런이 각각 두 번의 감사 루트와 핀에 일치했다.
- 새 재현성 시험, 기존 M9 시험, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지정 가상환경에서 `-q -n 4`로 실행해 통과했다. 기본 M9 픽스처 바이트와 핀, M1 18단계 감사 루트와 S1~S3 핀을 확인했다.
- `scripts/ci_gate.sh --only pytest`는 1499개 통과, 2개 실패, 1개 건너뜀을 보고했다. LIVE-P204 시험의 고정 런 집합과 LIVE-P462 시험이 검사하는 README 대조 행에 `M9-2owner`가 없다. 두 항목을 갱신하려면 요청된 파일 범위를 넓혀야 한다.

구현 커밋은 `00650971e0896393e874daa39f34365088857fd2`다.
