보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `handoff/freeze-status-r22.md` | 네 항목의 상태와 남은 작업. `파일 N행` 인용 56개는 백틱 경로, 줄 번호, 그 줄의 백틱 문자열이다. |
| `gateway/tests/test_freeze_status_line_refs.py` | LIVE-P748. 문서를 두 번 읽어 인용 집합이 같은지 보고, 각 인용의 파일 길이와 문자열을 확인한다. 제품 코드를 가져오지 않는다. |
| `security/properties.md` | 파일 끝의 LIVE-P748 행. 열은 세 개다. 기존 행은 그대로다. |
| `handoff/q903-report.md` | 이 보고서. 줄 인용 대조와 재실행 종료 코드가 있다. |

감사자가 볼 곳:

- `handoff/freeze-status-r22.md`의 끝남과 남음. q888, q889, q897, q898, q900이 끝낸 줄은 끝남이고, 남은 작업은 아직 파일에 있는 문장만 가리킨다.
- 같은 문서의 줄 인용. 시험 `test_live_p748_freeze_status_line_refs`가 그 줄의 백틱 문자열을 읽는다.
- `security/properties.md`의 LIVE-P748. 시험 경로가 백틱으로 감싸져 있다.
- 제품 코드 `gateway/gateway`는 이 브랜치에서 바뀌지 않았다.

## 목표

`handoff/freeze-status-r22.md`를 2026-12-09 동결 전에 남은 일이 보이게 다시 썼다. q888의 주인 2명 축소 행, q889의 README, q897의 시나리오 표, q898의 mesh README, q900의 브라우저 행은 끝남이다. 남은 항목은 현재 파일에 있는 구체 작업만 남겼다. 줄 인용은 현재 줄로 맞췄다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `665508b2d5e9bafeb0aeaa074afe49edab8ed025`이다. 브랜치는 `feat/r21-multihost`이고 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다.
- 같은 시각 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 이 커밋의 동결 현황과 기획서에는 q888, q889, q897, q898, q900 결과가 없고, `proposal/02_impl_status.md` 149행·273행이 당시 주장과 같다. 줄이 밀린 파일은 `feat/r21-multihost` 팁에 있다. 작업 사본 `/workspace/kakao-gateway/wt-q903`의 브랜치 `q903-freeze-status-refresh`는 `665508b2d5e9bafeb0aeaa074afe49edab8ed025`에서 시작한다. push하지 않는다.
- 동결일은 2026-12-09이다.
- 속성 ID는 LIVE-P748이다. 시험 모듈 머리의 추가 속성 ID는 (속성 ID 없음)이다.
- 이 작업은 새 시나리오 런을 추가하지 않는다. 같은 시드 감사 루트 시험은 추가하지 않았다. q888의 LIVE-P734가 시드 42 두 실행의 노드 루트를 이미 비교한다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드를 고치지 않았다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`, `handoff/hr/mutlock2.sh`는 실행하지 않았다. 전체 게이트 `scripts/ci_gate.sh`와 `scripts/final4.sh`도 실행하지 않았다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 줄 인용 대조

기준 문서는 갱신 전 `665508b2`의 `handoff/freeze-status-r22.md`다. 현재 줄은 그 커밋의 파일을 읽어 확인했다. 건수는 `docs/proposal-evidence-gaps.md`의 `| 번호 · 경로:줄 |` 행을 파일·부류별로 세었다.

| 옛 인용 | 옛 주장 | 현재 그 줄 | 판정 | 반영 |
| --- | --- | --- | --- | --- |
| `README.md` 3행 | 공모전 출품 서술 | 3행이 공모전 출품 문장 | 일치 | 남음. `README.md` 3행 `공모전` |
| `README.md` 7행 | `DEMO_MODE`와 토큰 | 7행이 `DEMO_MODE=1`과 토큰 문장 | 일치 | 끝남. q889, LIVE-P735 |
| `mesh/README.md` 46행 | 규칙 수 | 46행이 `RULE_ID` 9개 | 일치 | 끝남. q889 |
| `mesh/README.md` 4행 | 표준 라이브러리·`cryptography`·`gateway.labels` | 4행에 두 문자열이 있다 | 일치 | 끝남. q898 |
| 분류표 652행 | README 7행 근거 | `docs/proposal-evidence-gaps.md`는 420줄이다 | 불일치 | 번호 652는 398행 `README.md:7` |
| 분류표 676~682행 | mesh README 근거 없음 7건 | 676행은 파일 길이를 넘는다 | 불일치 | 번호는 14~20행. 현재 본문은 4, 16, 19, 109, 210, 211행 |
| `proposal/01_problem.md` 45행 | `transition_not_in_plan` | 45행에 그 문자열이 있다 | 일치 | 유지 |
| `proposal/02_impl_status.md` 149행 | 브라우저 기동 기록이 더 필요 | 149행은 오케스트레이터 | 불일치 | Chromium 행은 147행. q900 근거가 있다 |
| `proposal/02_impl_status.md` 273행 | 키 분실 복구 | 273행은 실비서 응답 | 불일치 | 키 분실은 271행 |
| `proposal/02_impl_status.md` 310행 | 로그인 공지, 빌더 모델, 승인 피로, 기존/개선 | 파일은 308줄 | 불일치 | 302, 157, 255, 308행 |
| `proposal/02_impl_status.md` 1018행 | 제출 범위 | 파일은 308줄 | 불일치 | 키 분실 271행. 현행 `handoff/proposal-run-check.md` 1018행은 BlockFlow 참고 문장 |
| 점검표 1018행 | 키 분실과 같은 항목 | 현행 점검표 1018행은 BlockFlow 참고 문장 | 불일치 | 분류 번호 1018은 `docs/proposal-evidence-gaps.md` 356행 `키 분실 복구` |
| `proposal/03_scenario_matrix.md` 73행 | 같은 시드 격리 시험 | 73행이 `test_demo_isolation.py` | 일치 | 끝남 쪽에 유지. q897 |
| `recording-order-r22-final.md` 129행 | 2명 축소 절 | 129행은 빈 줄 | 불일치 | 제목은 128행 `주인 2명 축소` |
| 근거 없음 83행, 63행, 223행, 3행 | 파일별 남은 분류 건수 | 줄 번호가 아니다 | 건수 | 재계산은 83, 63, 223, 3. 시나리오 3건은 q897이 본문에 연결했다 |
| 1,027행, 624행, 23행, 380행, 481행, 536행, 80행, 57행, 242행, 1행 | q511·q518·q529 집계 | 줄 번호가 아니다 | 건수 | 분류표 5행에 380과 80, 57, 242, 1이 남아 있다. 481·536은 이 갱신에서 다시 세지 않아 현황 문서에서 뺐다 |

mesh README의 옛 위치와 현재 위치는 아래다. q898 보고서의 159·160행은 그 뒤 수정으로 더 밀렸다.

| 분류 번호 | q898이 적은 위치 | 현재 줄 | 현재 줄의 문자열 |
| --- | --- | --- | --- |
| 676 | 4행 | 4행 | `cryptography` |
| 677 | 4행 | 4행 | `gateway.labels` |
| 678 | 16행 | 16행 | `PY=python` |
| 679 | 19행 | 19행 | `-n 2 mesh/tests` |
| 680 | 108행 | 109행 | `content_hash` |
| 681 | 159행 | 210행 | `not_viewer` |
| 682 | 160행 | 211행 | `not_reader` |

## 재실행

인터프리터는 `/home/box/gate-venv-t/bin/python`이다. pytest 병렬은 `-n 2`다. 작업 디렉터리는 `/workspace/kakao-gateway/wt-q903`이다.

| 확인 | 명령 | 종료 코드 | 관찰 |
| --- | --- | --- | --- |
| q889 `DEMO_MODE` 미설정, 빈 값, `0`, `2` | `gateway/scripts/repro_10x.sh` | 1 | stderr `repro_10x: DEMO_MODE=1 is required` |
| q889 토큰 빈 값 | `DEMO_MODE=1`과 빈 `GATEWAY_CONNECTION_TOKEN` | 1 | `GATEWAY_CONNECTION_TOKEN (token table JSON or path) is required` |
| q889 없는 절대 경로 | 토큰 경로 `/tmp/q903-no-such-token.json` | 1 | `path does not exist` |
| q889 없는 상대 경로 | 토큰 경로 `q903-no-such-relative.json` | 1 | `neither a JSON object nor an existing file` |
| q889 `{`로 시작하는 토큰 표 | 합성 JSON. `timeout 2`로 관문 통과만 봄 | 124 | `DEMO_MODE=1 is required`와 토큰 필수 문구가 없다. 복제 설치 전에는 멈췄다. 토큰 값은 적지 않는다 |
| q889 `RULE_ID` | `mesh/rules/*.py`의 대입 9개 | 0 | 아홉 이름이 `mesh/README.md`에 있다 |
| q889 LIVE-P735 | `pytest gateway/tests/test_readme_rule_count.py -q -n 2` | 0 | 2 passed |
| q888 LIVE-P734 | `pytest gateway/tests/test_two_owner_reduction_row.py -q -n 2` | 0 | 1 passed. 시드 42 두 실행의 노드 루트·건수·교차 연결이 순서표와 같다 |
| q897 공식 핀 | `python scripts/ci_audit_roots.py` | 0 | `ROOTS 3/3 match`. S1 `27183bff`, S2 `5a57d162`, S3 `3f48bae7` |
| q897 LIVE-P13 | `pytest gateway/tests/live/test_official_roots.py::test_live_p13_official_v3_roots_pinned -q -n 2` | 0 | passed |
| q897 공식 단계·격리 | `test_sec_s16_p02_official_scenarios_pass`, `test_demo_run_route_has_no_auth_and_isolates_sqlite` | 0 | passed |
| q897 범용 흐름 | `test_live_p30_propose_installs_no_machine`, `test_p39_t2_wysiwys_and_non_owner_approval` | 0 | passed |
| q897 LIVE-P742 | `pytest gateway/tests/test_scenario_matrix_refs.py -q -n 2` | 0 | 1 passed |
| q898 M1 명령 | `python -m mesh.run_demo --dir /tmp/q903-mesh-demo --json` 다음 `mesh.verify_audit` | 0, 0 | `steps_ok`, `chains_ok`, `meeting_confirmed`가 참. `secret_leaks` 0, `cross_links` 14. 레코드 private-A 9, gateway 30, shared 7, private-B 7. 접두는 `084e23a8`, `38b467e1`, `b9f0cec9`, `2e6bdeba` |
| q898 LIVE-P743 | `pytest gateway/tests/test_mesh_readme_refs.py -q -n 2` | 0 | 1 passed |
| q900 포트 선택 | `browser_port_from_env` | 0 | 미설정은 `MockBrowserPort`. `GATEWAY_BROWSER=playwright`는 `PlaywrightBrowserPort`. `open`과 다른 주소는 `ValueError`. `read_quote` `mock://merchant/quote`는 `RuntimeError` `Install Playwright and its Chromium browser to use GATEWAY_BROWSER=playwright` |
| q900 LIVE-P745 | `pytest gateway/tests/test_impl_status_browser_refs.py -q -n 2` | 0 | 1 passed. 스크린샷 세 파일은 22172, 17106, 21529바이트 |
| LIVE-P748 | `pytest gateway/tests/test_freeze_status_line_refs.py -q -n 2` | 0 | 1 passed |
| 속성 정의 | `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_report_headers.py` | 0 | passed |

q898의 루프백 19010 권한 표와 `mesh/tests` 163건, q897의 광장 `deploy/run_local.sh`는 다시 띄우지 않았다. 박스에 다른 작업의 `mesh.node`가 이미 많았고, 현재 README 210·211행과 LIVE-P743, 시나리오 표의 연결 시험으로 현황 문장의 줄을 확인했다. Chromium은 다시 띄우지 않았다. q900 스크린샷과 LIVE-P745가 147행의 경로를 확인한다. 저장소 PNG `mesh-term-1.png`와 `mesh-term-2.png`의 SHA-256 앞 16자는 둘 다 `643806f4a546f6a8`이고 바이트가 같다.

M1 18단계 감사 루트 접두와 공식 S1~S3 핀은 위 실행과 같다. 기대값은 바꾸지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `a813161bf6c40692dcfc004c0b8d7842912c4e01` | 보고서 초안. 첫 커밋 |
| `5e2a17083bc5f0268d8a7cfb2b8530bfbe12f903` | 동결 현황 문서 |
| `60bf60b5ae792f042ed5921b14a5c83ccacd50a9` | LIVE-P748 정의와 시험 |
| `ebad948ace71619d47294b9fcdb3f641e9a814da` | 줄 인용 대조와 재실행 결과 |

이 SHA를 표에 넣는 커밋이 그 다음이다.
