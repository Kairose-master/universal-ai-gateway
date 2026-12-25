보안 감사 대상

- `web/chat/live.py`, `web/chat/server.py`, `web/chat/static/app.js`에서 노드별 실패 및 복구 전환과 배너 갱신을 확인한다.
- `web/chat/tests/test_relay_errors.py`, `security/properties.md`에서 LIVE-P533의 응답 재현성을 확인한다.
- `web/chat/README.md`에서 배너 동작 설명을 확인한다.

작업 시작 시 `wt-r21` HEAD는 `368ea2e2e16758c0e2a66762a0d75551454ba1f4`다.
작업 기준 `integration/r21`은 `8eff37242152a8c18ff04a24dedb82d073753cd0`이다.
기준 커밋에 `f10a873`이 포함된다.

## 변경 커밋

- `184d87ccbd31285aec045ddb3f841bb335a34c3c`에 중계 복구 표시를 구현했다.
- `36e3c9ed3844f21279c970440d2a1846d4ecad9b`에 LIVE-P533 정의와 시험을 추가했다.

## 서버 재현

시드 42로 임시 로컬 묶음을 생성하고 게이트웨이 19684, 공용 노드 19685, 채팅 19687을 띄웠다. 공용 노드를 종료하고 같은 포트와 묶음으로 재시작했다. HTTP 상태는 `/api/live-state`에서 수집했다. 각 행에서 `/api/bootstrap`의 두 목록이 같은지, 서버 HTML 배너가 표의 표시와 일치하는지 확인했다.

| 폴링 단계 | HTTP | `relay_errors` | `recovered` | 서버 HTML 배너 |
| --- | ---: | --- | --- | --- |
| 정상 | 200 | `[]` | `[]` | 숨김 |
| 공용 노드 종료 | 503 | `[{"action": "노드를 시작한 뒤 다시 확인한다.", "kind": "connection-refused", "label": "연결 거부", "node": "shared"}]` | `[]` | shared · 연결 거부 · 노드를 시작한 뒤 다시 확인한다. |
| 종료 상태의 다음 폴링 | 503 | `[{"action": "노드를 시작한 뒤 다시 확인한다.", "kind": "connection-refused", "label": "연결 거부", "node": "shared"}]` | `[]` | shared · 연결 거부 · 노드를 시작한 뒤 다시 확인한다. |
| 공용 노드 재시작 | 200 | `[]` | `["shared"]` | 중계 복구 · shared |
| 복구 다음 폴링 | 200 | `[]` | `[]` | 숨김 |

공용 노드 PID 3437653을 종료한 뒤 PID 3438770으로 재기동했다. 재현을 마치고 PID 3438770, 채팅 PID 3437654, 게이트웨이 PID 3437650을 종료했다. 네 PID가 모두 사라진 것을 확인했다.

채팅 화면은 500ms 간격으로 상태를 조회하고 서버는 기본 1초 주기로 노드를 폴링한다. 브라우저의 조회가 지연되어 복구 응답이 게시된 구간을 지나면 복구 줄을 건너뛸 수 있다. Node로 화면의 실패 줄, 복구 줄, 숨김 전환을 확인했다.

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4`는 141개 통과했다. LIVE-P529와 기존 채팅 시험이 포함된다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest`는 1,609개 통과, 1개 건너뜀으로 종료했다.
- 기존 시험 기대값, M1 감사 루트, 공식 S1~S3 핀은 변경하지 않았다.
- 변이 검사 대상인 `gateway/gateway` 제품 코드에 변경이 없어 변이 검사는 불필요하다.
