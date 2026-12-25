보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 확인 지점 |
| --- | --- |
| `mesh/tests/test_harness_plaza_p694.py` | 시드 42, 8단계 HTTP 500, 9단계 `missing_step_prerequisite`, 13단계 `allow` `ok` HTTP 200, `signed_by` 세 주인, 15·17·18·19 기존 사유, 공용 키 집합, 두 실행의 감사 루트, 인증 표식 0건 |
| `security/properties.md` | LIVE-P694 정의와 시험 노드 한 개 |
| `handoff/q848-report.md` | 기준 SHA, 설계 일치 판단, 근거 위치, 재현 명령, 측정 표 |
| `mesh/harness_plaza.py` | 수정 없음. 선행 표는 `mesh/harness_plaza_live.py:54`에 있다 |

`gateway/gateway` diff는 없다. 핀 파일 `scripts/harness_plaza_pin.json`, `scripts/scenario_roots.json` diff는 없다. push하지 않았다.

## 기준

`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `0e4c0f281d850a711c37a7abd4390c014c2a6c6d`이다. 이 커밋은 `feat/r21-multihost` `ef76afb`의 후손이다. 작업 사본의 분기 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 동결은 2026-12-09이다. `mesh/harness_plaza.py`와 `mesh/harness_plaza_live.py`는 그 `wt-r21` HEAD와 바이트가 같다.

## 판단

13단계 허용은 설계된 동작이다. `mesh/harness_plaza.py`는 고치지 않았다.

`mesh/harness_plaza_live.py:53-54`의 `_requires`는 `{2: 1, 3: 2, 5: 4, 6: 5, 8: 7, 9: 8, 14: 13, 16: 1, 17: 16, 18: 16}`이다. 주석은 앞 단계가 제안 검증에서 멈추면 필요한 개인 항목, 서명 대상 또는 오염이 없다고 적는다. 9단계는 8단계를 요구한다. 13단계는 이 표에 없다. 82-83행은 제안이 유효하고 표의 선행 단계가 거부 집합에 있을 때만 `missing_step_prerequisite`를 넣는다.

`handoff/plaza-live-ai.md:19`는 선행 작업이 거부되면 그 결과를 필요로 하는 작업을 건너뛴다고 적는다. `mesh/harness_plaza.py:180-184`의 모임 제안은 의도와 승인 파일을 넘긴다. `mesh/scenarios/m9_plaza.py:242-252`는 모임 의도를 슬롯과 주인 목록으로 만든다. `mesh/rules/meetup_propose.py:22-33`의 판정은 시간창의 busy 겹침이다. `handoff/harness-plaza-plan.md:97-98`의 H-3·H-4와 `handoff/builder-open-guide.md:31-45`는 완료 실행의 순서다. `mesh/harness_plaza.py:51-56`의 두 주인 구성은 7·8·9·12를 건너뛰고 13단계를 실행한다.

## 재현

시드 42, `mesh.harness_plaza_live.new_live_run`, 주인 세 명. 루프백 서버는 시스템 메시지에 `광장 8단계다`가 있으면 HTTP 500을 반환하고, 그 밖은 그 단계의 도구와 인수를 반환한다. 같은 조건의 두 디렉터리에서 실행했다. 감사 루트는 같았다. 체인 검증은 `ok` true, 교차 연결 13, 행 47이다.

고정 명령은 아래다. 속성 ID는 LIVE-P694이다.

```sh
cd /workspace/kakao-gateway/wt-q848
PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_plaza_p694.py -q -n 2
```

| 단계 | 판정 | 사유 | HTTP |
| --- | --- | --- | --- |
| 1 | allow | ok | 200 |
| 2 | pending | pending_owner_approval | 202 |
| 3 | allow | ok | 200 |
| 4 | allow | ok | 200 |
| 5 | pending | pending_owner_approval | 202 |
| 6 | allow | ok | 200 |
| 7 | allow | ok | 200 |
| 8 | deny | live_ai_unavailable | 빈 목록 |
| 9 | deny | missing_step_prerequisite | 빈 목록 |
| 10 | allow | ok | 200 |
| 11 | allow | ok | 200 |
| 12 | allow | ok | 200 |
| 13 | allow | ok | 200 |
| 14 | allow | ok | 200 |
| 15 | deny | missing_owner_signature | 403 |
| 16 | allow | ok | 200 |
| 17 | deny | no_write_down | 403 |
| 18 | deny | no_write_down | 403 |
| 19 | deny | not_owner | 403 |

공용 키는 `plaza-board-game`, `plaza-hiking`, `meetup-sat-1500`이다. 문구는 `보드게임 관심 있음`, `산책 관심 있음`, `토요일 오후 3시 모임 제안`이다. 15·17·18·19단계의 사유는 기존 코드 값이다.

| 노드 | 레코드 | 감사 루트 |
| --- | --- | --- |
| private-A | 6 | `sha256:f1a7e02aaa595486147d0ec4f4ccbc01f133bec507ce8b0d21f19cc943c4dc00` |
| gateway | 28 | `sha256:e4631bdcacb7f10d0f9259a8c254cb09c657f2f1353e2704464723065877a8f3` |
| shared | 8 | `sha256:59dcf6b573ca3aa2f730411ef3780aafc2981848290879bcafd0127b7d8629e1` |
| private-B | 4 | `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` |
| private-C | 1 | `sha256:18c0c891ac3c3a5c0717491950b878d696c71f4f173e5508bb281a193771d950` |

이 루트는 8단계 전송 실패 실행의 값이다. M1 18단계 루트와 공식 S1~S3 핀은 바꾸지 않았다.

## 시험

| 명령 | 종료 | 결과 |
| --- | --- | --- |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_plaza_p694.py -q -n 2` | 0 | 1 passed, 7.76s |
| `PYTHONPATH=. /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 2` | 0 | 진행 100%. 수집 117건. 요약 줄은 출력되지 않았다 |

xfail은 없다. 전체 게이트 `scripts/ci_gate.sh`는 실행하지 않았다.

## 변이 검사

`gateway/gateway` 제품 코드 diff는 없다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당 명령은 `handoff/hr/mutlock2.sh --shards 3`이다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `d6cc8a3a4e8ab8772756ddd5118307bfca010eab` | 보고서 초안 |
| `ce1bc86331aa2a8c9cd11c6233cb2ea1c908c1fb` | LIVE-P694 정의와 시험 |
| `e305f64bf923992e2a8236d48d2d07ee835a1a5d` | 판단, 재현 표, 시험 결과 |
