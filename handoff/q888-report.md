보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `handoff/memory-split/recording-order-r22-final.md` | 130행 2명 축소 절. 장면 표·노드 표의 포트, 레코드 수, 교차 연결 12건, 루트는 시드 42 실행 값이다. 3명 기준 행과 본편 300초·부록 55초는 기준 커밋과 같다. |
| `gateway/tests/test_two_owner_reduction_row.py` | LIVE-P734 시험 하나. 문서의 루트 접두·레코드 수·교차 연결 수를 시드 42 주인 2명 실행과 비교하고, 두 실행의 노드별 감사 루트가 같은지 본다. |
| `security/properties.md` | LIVE-P734 정의. 시험 경로는 위 파일의 `test_live_p734_two_owner_reduction_row`이다. |
| `handoff/freeze-status-r22.md` | 16행 남은 작업 칸. 37행의 같은 절 설명도 실행 값으로 맞췄다. |
| `handoff/q888-report.md` | 기준 커밋, 두 실행의 루트, 시험 종료 코드, 커밋 SHA. |

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `d7845102060a607eadd3eacadd65936f7f1bca46`이다. 작업 사본의 기준은 `integration/r21` `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋은 `f10a873`의 자손이다. 브랜치는 `q888-two-owner-reduction-row`이다. 동결일은 2026-12-09이다.

## 2명 축소 절의 칸

`handoff/memory-split/recording-order-r22-final.md` 128행부터 파일 끝까지 읽었다. 장면 표는 137행, 노드 표는 149행이다. 표 칸의 빈 문자열은 0개다. 들어 있는 값은 아래 실행과 같다.

| 구분 | 위치 | 값 |
| --- | --- | --- |
| 포트 | M9-0 | 게이트웨이 9100, 공용 9101, 주인 A 9111, 주인 B 9112 |
| 레코드 수 | 노드 표 | private-A 6, gateway 25, shared 6, private-B 4 |
| 행 수 | M9-3 | 공용 프로필 두 건, `profiles_seen=true` |
| 행 수 | M9-5 | 거절된 제안의 공용 게시 건수 0 |
| 교차 연결 수 | M9-7 | 12건 |
| 루트 접두 | 노드 표 앞 8자 | private-A `98a38bf4`, gateway `0461797c`, shared `a5ce3fd7`, private-B `fe13c226` |
| 기대 판정 | M9-0 | 네 노드 건강 검사 통과 |
| 기대 판정 | M9-1 | 1~3단계 주인 A 서명, 공용 `plaza-board-game`에 ‘보드게임 관심 있음’ |
| 기대 판정 | M9-2 | 4~6단계 주인 B 서명, 공용 `plaza-hiking`에 ‘산책 관심 있음’ |
| 기대 판정 | M9-4 | `signed_by` `["owner-A", "owner-B"]`, `meeting_confirmed=true` |
| 기대 판정 | M9-5 | `missing_owner=owner-B`, `approvals=["owner-A"]`, `missing_owner_signature` 403 |
| 기대 판정 | M9-6 | 16단계 200, 17~18단계 `no_write_down` 403 |
| 기대 판정 | M9-7 | `chains_ok`와 `steps_ok`는 true, 개인 원문과 시크릿 유출은 0 |
| 기대 판정 | M9-8 | `M9-2owner 감사 루트 일치`, 종료 코드 0 |

## 실행

순서표의 명령은 `mesh.scenarios.m9_plaza --dir "$RUN" --seed 42 --owners 2 --default-ports`이다. `mesh.harness_plaza`의 `--owners`는 2와 3을 받는다. 측정은 `mesh.rehearsal --owners 2`로 같은 시나리오를 루프백 19000, 19001, 19011, 19012에 바인드했다. 프로세스 379596, 프로세스 그룹 379596. 두 회차 모두 종료 코드 0이고 표준 오류는 0바이트다. 1차와 2차의 노드별 감사 루트, 레코드 수, 교차 연결 수가 같다.

| 노드 | 레코드 | 감사 루트 |
| --- | --- | --- |
| private-A | 6 | `sha256:98a38bf42da5409c12fd8f1aeb1ba7315c77df0a9648b7e07bd6b1d10cd1e1a5` |
| gateway | 25 | `sha256:0461797c5070ba33b233b2da33348397f8bc8e66c8ae83a4af69a90cc2204362` |
| shared | 6 | `sha256:a5ce3fd7d1d23c099af6ec290ec3b52f4e58a86c9454af3da191eab8212359d5` |
| private-B | 4 | `sha256:fe13c2265bc5e89499939614a6f6a7f6aa86950e063a7ccbc29904764d471b19` |

런 ID는 `m9-2owner`, 시드는 42, 주인은 owner-A와 owner-B이다. 교차 연결은 12건이다. `chains_ok`, `steps_ok`, `profiles_seen`, `meeting_confirmed`는 true이다. `secret_leaks`, `private_in_shared`, `private_in_audit`, `private_in_logs`, `private_in_run`, `rejected_text_in_shared`는 0이다. 모임 `signed_by`는 `["owner-A", "owner-B"]`이고 문구는 ‘토요일 오후 3시 모임 제안’이다. 거절의 `missing_owner`는 owner-B, `approvals`는 `["owner-A"]`, 사유는 `missing_owner_signature`이다.

단계 판정은 1 `private.write` 200, 2 `declassify.request` 202, 3 `declassify.commit` 200, 4 `private.write` 200, 5 `declassify.request` 202, 6 `declassify.commit` 200, 10 `shared.read` 200, 11 `shared.read` 200, 13 `meetup.propose` 200, 14 `shared.read` 200, 15 `meetup.propose` 403 `missing_owner_signature`, 16 `private.read` 200, 17 `memory.write` 403 `no_write_down`, 18 `meetup.propose` 403 `no_write_down`이다. 7·8·9·12단계는 출력에 없다.

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py M9-2owner`의 표준 출력은 `M9-2owner 감사 루트 일치`이고 종료 코드는 0이다.

촬영 행 M9-0의 포트는 `--default-ports`의 9100, 9101, 9111, 9112이다. 측정 바인드는 19000, 19001, 19011, 19012이고 노드별 감사 루트는 순서표와 같다.

130행에 시드 42 두 실행의 노드별 감사 루트, 레코드 수, 교차 연결 12건이 같다는 문장을 넣었다. 장면 표와 노드 표의 숫자는 위 실행 값이다. 3명 기준 행, 본편 300초, 부록 55초, `scripts/scenario_roots.json`, `mesh/fixtures/m1-state.sample.json`, `web/mesh/fixtures/m9-state.json`은 기준 커밋과 같다.

## 시험

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_two_owner_reduction_row.py -q -n 2`의 종료 코드는 0이다. 이어서 같은 `-n 2`로 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_m9_ports_consistent.py`를 하나씩 실행했고 종료 코드는 모두 0이다.

제품 코드 `gateway/gateway`는 바꾸지 않았다. 변이 검사는 필요 없다. 통합 담당의 `handoff/hr/mutlock2.sh` 대상이 아니다.

## 동결 현황

16행 상태는 진행 중이다. 남은 작업 칸은 “2026-12-07 24:00 KST 주인 2명 축소 행의 포트·건수·루트는 시드 42 두 번 실행과 같다. 3명 기준의 촬영 순서·명령·판정·본편 300초·부록 55초는 최종본에 있다”이다.

## 커밋

첫 커밋은 보고서 초안 `c8319ad3d244f7165ed6b23a2c736898833e12f7`이다. 칸 목록은 `b7188b70`이다. 순서표 문장은 `331a8b1c`이다. LIVE-P734 정의와 시험은 `1ac5ca5f`이다. 줄 시작 정규식은 `90a0f507`이다. 동결 현황은 `be09a6b0`이다. 실행 결과 보고서 커밋은 `000bc8b403ebb843a555808737062c904eebd697`이다.

측정 프로세스 그룹은 종료했다. `python -m mesh.node` 인자 중 `q888`, `q484-m9-2owner`, `pytest-4448` 경로는 없다. `/tmp/q888-runs`와 `/tmp/q888-run.py`는 지웠다.
