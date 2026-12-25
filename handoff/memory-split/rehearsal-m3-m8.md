# M3·M5·M7·M8 녹화 리허설

기준은 `integration/r21`의 `01c106b22a286ce7468aa23ea50fb05c5d60d570`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q505`다. [녹화 순서표](recording-order-r22.md) 본편에는 A2(M3)와 B4(M7)가 있다. M5(B1 인계)와 M8(B5 팀 공지)은 그 본편 표에 없다. 이 기록은 둘을 부록 후보로 둔다.

저장소 루트에서 시드 42로 각 런을 두 번 실행했다. 1차와 2차 디렉터리는 서로 다르다. 시간은 그 프로세스의 벽시계 초이고 소수 셋째 자리까지 적었다. 감사 루트 앞 8자리는 `sha256:` 뒤 16진수 8자다. 1차 루트, 2차 루트, `scripts/scenario_roots.json`의 해당 런이 같다. `mesh-run-<런>.json` 바이트는 1차, 2차, `web/mesh/fixtures/<런>-state.json`이 같다.

## 실행 기록

| 런 | 명령 | 실행 시간(초) | 단계 수 | 핵심 판정 | 0건 검사 결과 | 감사 루트 앞 8자리 | 지도 화면 확인 결과 | 녹화 때 화면에 밝힐 말 |
|---|---|---:|---:|---|---|---|---|---|
| M3 A2 양쪽 서명 | 1차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import a2_decision; a2_decision.run("/tmp/q505-takes/m3/1", seed=42, run_id="m3")'` 2차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import a2_decision; a2_decision.run("/tmp/q505-takes/m3/2", seed=42, run_id="m3")'` | 3.327 / 3.040 | 12. 거절 반복도 12 | 수락 반복 `checks.outcome` 성사. 거절 반복 `checks.outcome` 불성사. 단계 6·11은 200 allow. 단계 4·9는 403 `no_write_down`. `missing_side_outcome`은 불성사 | 수락·거절 모두 `private_text_in_shared`, `private_text_in_audit`, `private_text_in_logs`, `private_text_in_run`, `hospital_in_shared`, `hospital_in_audit`, `hospital_in_logs`, `hospital_in_run`, `secret_leaks`가 0 | gateway `d3f2c495`, private-A `11658266`, private-B `f4a036ab`, shared `dd0b5f89`, reject/gateway `aa9305a1`, reject/private-A `d951ffe0`, reject/private-B `9495e882`, reject/shared `48fe08db` | PID 1164931. `127.0.0.1:8767`에서 `/api/state` 200, `/` 200, `/?step=6` 200. 응답 바이트는 `m3-state.json`과 같다. 종료 뒤 그 PID는 없다. 화면 제목은 `단계 1/12 · 회의 제안을 공용에 씀`. 단계 6은 `주인 A 서명 후 공용에 게시`, 단계 11은 `주인 B 서명 후 공용에 게시`, 단계 12는 `공용 읽기`. 하단 검증 목록은 병원 언급과 감사 체인이다. `checks.outcome`은 상태 JSON에 있다. 회의 띠는 `meeting-proposal`과 `reply-tue-1500`을 본다. 이 상태의 공용 키는 `meeting-proposal`, `decision-tue-1500-a`, `decision-tue-1500-b`다 | 모의, 실행 기록 재생 |
| M5 B1 인계. 부록 후보 | 1차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import b1_handoff; b1_handoff.run("/tmp/q505-takes/m5/1", seed=42, run_id="m5")'` 2차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import b1_handoff; b1_handoff.run("/tmp/q505-takes/m5/2", seed=42, run_id="m5")'` | 1.839 / 1.736 | 13 | 단계 9는 403 `reserved_key`. 단계 8은 403 `not_owner`. 단계 13 공용 읽기 키는 비어 있고 `read_omits_handoff`는 참이다. 게시 문구는 `task-1 대기`, `task-2 진행 중`, `task-3 차단` | `memo_in_shared`, `memo_in_audit`, `memo_in_logs`, `memo_in_run`, `hospital_in_shared`, `hospital_in_audit`, `hospital_in_logs`, `hospital_in_run`, `secret_leaks`가 0 | gateway `51e6853b`, private-A `ac1279b9`, private-B `ffc3749c`, shared `9b524dd0` | PID 1164973. `/api/state` 200, `/` 200, `/?step=6` 200. 응답 바이트는 `m5-state.json`과 같다. 종료 뒤 그 PID는 없다. 화면 제목은 `단계 1/13 · A가 개인 노드에 업무 메모 3건을 저장`. 단계 8 사유 코드는 `not_owner`, 단계 9 사유 코드는 `reserved_key`, 단계 13 요약은 `공용 읽기에서 인계 항목이 빠짐` | 모의, 실행 기록 재생 |
| M7 B4 돌봄 일정 | 1차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import b4_care; b4_care.run("/tmp/q505-takes/m7/1", seed=42, run_id="m7")'` 2차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import b4_care; b4_care.run("/tmp/q505-takes/m7/2", seed=42, run_id="m7")'` | 1.674 / 1.673 | 10 | 단계 3은 403 `no_write_down`. 단계 6·7 서명 뒤 공용 문구는 `수요일 방문 가능`, `수령 가능`. 단계 9는 `방문 일정: 수요일` 200 allow. 단계 10은 403 `not_owner` | `medical_in_shared`, `medical_in_audit`, `medical_in_logs`, `medical_in_mcp`, `medical_in_run`, `hospital_in_shared`, `hospital_in_audit`, `hospital_in_logs`, `hospital_in_run`, `secret_leaks`가 0 | gateway `c6609199`, private-A `079ad407`, private-B `00000000`, shared `26ef323b` | PID 1165011. `/api/state` 200, `/` 200, `/?step=6` 200. 응답 바이트는 `m7-state.json`과 같다. 종료 뒤 그 PID는 없다. 화면 제목은 `단계 1/10 · 개인 기록·일정·수령 플래그를 개인 노드에 저장`. 순서표의 정지 단계는 3, 6, 7, 9, 10이고 사유 코드는 위 판정과 같다. private-B 감사는 0건이고 루트 앞 8자리는 `00000000` | 모의, 실행 기록 재생 |
| M8 B5 팀 공지. 부록 후보 | 1차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import b5_notice; b5_notice.run("/tmp/q505-takes/m8/1", seed=42, run_id="m8")'` 2차 `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import b5_notice; b5_notice.run("/tmp/q505-takes/m8/2", seed=42, run_id="m8")'` | 1.442 / 1.612 | 8 | 단계 4는 403 `reserved_key`. 단계 8은 허용된 한 건의 모의 발신이고 `message_count`는 1, `live_send`는 거짓, `live_sends`는 0이다. 단계 5·6·7은 발신 0건(`args_not_in_plan`, `body_mismatch`, `pending_owner_approval`). 공용 문구는 `오늘 일정대로 진행합니다` | `memo_in_shared`, `memo_in_audit`, `memo_in_logs`, `memo_in_work`, `memo_in_gateway`, `memo_in_run`, `hospital_in_shared`, `hospital_in_audit`, `secret_leaks`, `live_sends`, `kakao_mock_calls`가 0. `message_count`는 1 | gateway `86360f57`, gateway-send `36e02b94`, private-A `392f4a90`, private-B `00000000`, shared `a9397fff` | PID 1165051. `/api/state` 200, `/` 200, `/?step=6` 200. 응답 바이트는 `m8-state.json`과 같다. 종료 뒤 그 PID는 없다. 화면 제목은 `단계 1/8 · 개인 메모를 개인 노드에 저장`. 단계 4 사유 코드는 `reserved_key`. 단계 8 요약은 `허용된 한 건을 모의 메신저로 발신`. private-B 감사는 0건이고 루트 앞 8자리는 `00000000` | 모의, 실행 기록 재생 |

stdout와 stderr는 여덟 번 모두 비어 있고 종료 코드는 0이다. 지도 명령은 저장소 루트의 `/home/box/gate-venv-t/bin/python web/mesh/server.py --run <런>`이다. `--run`은 `web/mesh/fixtures/<런>-state.json`을 읽는다. 서버는 `127.0.0.1:8767`에 붙었고, 확인 뒤 그 PID만 종료했다.

`web/mesh/static/memory_map.js`의 사유 표에는 `no_write_down`, `not_owner`, `reserved_key`가 있다. 이번 확인은 HTTP 상태와 `/api/state` JSON이다. 그래픽 브라우저로 픽셀을 찍지는 않았다.

## 감사 루트 게이트

여덟 번 실행과 별도로 저장소 루트에서 다음을 한 번 실행했다.

```bash
/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py
```

종료 코드는 0이고 stderr는 비어 있다. stdout은 아래와 같다.

```text
M3 감사 루트 일치
M4 감사 루트 일치
M5 감사 루트 일치
M6 감사 루트 일치
M7 감사 루트 일치
M8 감사 루트 일치
M9 감사 루트 일치
M8-kakao 감사 루트 일치
M9-2owner 감사 루트 일치
B3 감사 루트 일치
B3-x402 감사 루트 일치
B3-x402-v1 감사 루트 일치
B3-x402-sepolia 감사 루트 일치
```

이 스크립트는 핀에 있는 런을 시드 42로 각각 두 번 다시 실행한다. M3·M5·M7·M8 루트는 위 표의 값과 같다.

## 순서표와 화면

순서표의 A2 정지 단계는 `?step=6`, `?step=11`, `?step=12`다. B4 정지 단계는 `?step=3`, `?step=6`, `?step=7`, `?step=9`, `?step=10`이다. 그 단계의 판정은 위 표와 같다. 성사 여부는 상태 JSON의 `checks.outcome`에 있다. 지도 하단은 그 필드를 그리지 않는다. 거절 반복은 같은 파일의 `reject`에 있고, `--run m3`이 그리는 `steps`는 수락 반복 12단계다.

녹화 때 네 화면에 밝힐 말은 모의, 실행 기록 재생이다. M8의 `live_send`는 거짓이고 `kakao_mock_calls`는 0이다.

감사 루트, 0건 검사, 단계 판정, 픽스처 바이트에서 어긋난 값은 없다. 지도가 `checks.outcome`을 그리지 않는 점은 순서표가 그 필드를 확대하라고 한 화면과 다르다. 코드와 픽스처는 수정하지 않았다.
