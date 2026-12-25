# A3 메모리 지도 실시간 갱신

- 브랜치: `cloud/a3-live-map`
- 기준: `integration/r21` `804fc8ca732444b1404a6e72231e7cdb78de2187`
- 코드 커밋: `596d70343a605c052d38cf3acb80717357f0a953`
- 보고서 커밋: `e9ebc18e1cce304a9610078bbba7db239c1cb765`
- 마지막 SHA: 보고서 커밋 위에 이 해시 두 줄을 적은 커밋

## 추가·수정한 파일

- 추가: `web/mesh/live.py`
- 추가: `web/mesh/tests/test_live_map.py`
- 추가: `handoff/cloud/a3-live-map-report.md`
- 수정: `web/mesh/server.py`
- 수정: `web/mesh/static/memory_map.js`
- 수정: `web/mesh/static/memory_map.css`
- 수정: `web/mesh/README.md`
- 수정: `web/chat/server.py` (`/mesh/` 중계와 `/api/live-state`만)

`mesh/*.py`, `gateway/`는 그대로다.

## 동작

`MESH_BUNDLE`에서 뷰어 토큰과 노드 주소를 읽는다. 1초마다 게이트웨이 `GET /v1/state`와 공용 `POST /v1/shared/read`를 호출하고, 감사 요약에 새로 나타난 기록을 순서대로 `steps`에 붙인다. 감사 파일이 묶음 안에 있으면 파일을 읽고, 없으면 게이트웨이와 공용에 `GET /v1/audit`를 호출한다. 개인 노드 감사 파일이 있으면 같은 순서로 넣는다.

`GET /api/live-state`가 그 JSON을 준다. `MESH_BUNDLE`이 없으면 404다. `GET /api/state`와 정적 파일은 기록 파일 모드 그대로다. 서버는 127.0.0.1에만 연다.

`?live=1`은 1초마다 `/api/live-state`를 받아 같은 렌더로 다시 그린다. 단계가 늘고 화면이 최신 단계를 따라가면 화살표 애니메이션을 한 번 재생한다. 연결이 끊기면 `연결 끊김`을 보이고 마지막 화면을 유지한다. 채팅 서버의 `/mesh/?live=1`과 `/api/live-state`도 같은 방식이다.

응답은 허용한 필드만 담는다. 뷰어 토큰은 서버 프로세스 안에만 둔다. 공용 항목의 `author`, `version`, `prev_hash`는 있으면 그리고 없으면 항목 본문만 그린다.

## 시험

저장소 루트에서 실행했다.

```sh
PYTHONPATH=gateway:. python3 -m pytest web/mesh/tests web/chat/tests/test_mesh_entry.py -q
```

결과: 20 passed.

```sh
PYTHONPATH=gateway:. python3 -m pytest web/chat/tests -q
```

결과: 100 passed.

속성:

- A3-P1: 노드 픽스처에 넣은 토큰·키·개인 본문 문자열이 `/api/live-state`에 0건. 채팅 `/api/live-state`의 단계 목록도 같다. 개인 저장소에 넣은 본문은 `GET /v1/state`와 `POST /v1/shared/read` 응답에 0건.
- A3-P2: `MESH_BUNDLE`이 없으면 `/api/live-state`는 404. `GET /api/state`, `memory_map.js`, `?live=1`의 HTML은 기록 파일과 같다. 채팅 `/mesh/?live=1`도 같은 HTML이다.
- A3-P3: 같은 노드 기록을 시계만 바꿔 두 번 접으면 상태 JSON이 같다. 대기 간격은 1초다. 개인 감사 파일을 더해도 결과가 같다.
- A3-P4: `drawItems`가 상태 JSON에서 노드·화살표·공용 항목 캡션을 만든다. `author`, `version`, `prev_hash`가 있으면 캡션에 있고 없으면 깨지지 않는다.

브라우저 시험은 만들지 않았다.

## 남은 한계

- 개인 노드 `GET /v1/audit`는 뷰어 토큰에 403을 돌려 호출하지 않는다. 개인 단계는 `machine-A/private-A/audit.jsonl`, `machine-B/private-B/audit.jsonl`이 이 서버의 묶음 옆에 있을 때만 들어간다. 다른 컴퓨터의 개인 노드는 `감사 확인 불가`로 남는다.
- `GET /v1/state`와 공용 읽기는 게이트웨이·공용 감사에 `state.read`, `shared.read`(actor `viewer`)를 추가한다. 로컬 감사 파일이 없어 `GET /v1/audit`를 쓰면 `audit.read`도 추가된다. 화면의 단계와 감사 건수는 이 기록을 빼고 세고, 보이는 루트는 그 기록을 뺀 마지막 기록의 해시다.
- 한 번에 보인 기록의 순서는 노드 순서 `private-A`, `gateway`, `shared`, `private-B`와 각 체인의 `seq`다. 감사 기록에는 벽시계가 없다.
- 같은 폴링에서 새로 붙은 단계의 `taint_after`는 그 시점의 게이트웨이 taint와 같다.
- 공용 항목 순서는 감사에 남은 커밋 키를 앞에 두고, 나머지는 공용 읽기 응답 순서를 따른다.
- 이 기준 브랜치의 공용 노드는 `author`, `version`, `prev_hash`를 아직 주지 않는다. 화면은 그 필드가 나중에 붙어도 그대로 그린다.
