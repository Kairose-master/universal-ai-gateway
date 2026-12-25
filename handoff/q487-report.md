보안 감사 대상

# q487 지도 서버 Host 검사

기준은 `integration/r21`의 `769dc9ec2f915c384abb31f0e40a9ee624052cab`(r22 묶음 1 병합 뒤)이다. 작업 브랜치는 `q487-web-mesh-host-check`다. push하지 않았다. `main`과 `integration/r21`은 그대로다.

## 고친 구멍

채팅 서버(`web/chat/server.py`)는 `Host`를 허용 목록과 대조한다. 지도 서버(`web/mesh/server.py`)는 `Host: evil.example`에도 `/api/live-state`와 `/api/state`에 200을 주었다. 루프백에만 바인드해도 이름 재바인딩으로 브라우저가 이 JSON을 읽을 수 있다.

## 변경

`web/mesh/server.py`는 `gateway.host_check`의 `allowed_hosts`와 `host_allowed`를 쓴다. 환경 변수는 `MESH_MAP_ALLOWED_HOSTS`다. 기본값은 `localhost,127.0.0.1`이다. 값을 주면 그 목록을 쓴다. 이름 대조는 `host_check`와 같이 포트는 빼고 대소문자를 무시하며 정확히 맞춘다. 와일드카드는 없다. 형식이 틀린 목록은 기동을 멈춘다.

검사는 채팅 서버와 같이 `parse_request`에서 라우팅 전에 한다. 목록에 있는 Host는 기존 응답을 받는다. 없거나, 반복되거나, 형식이 틀리거나, 목록 밖인 Host는 `400 {"error":"invalid host"}`를 받는다.

`web/mesh/README.md`에 다음 한 줄을 적었다.

`MESH_MAP_ALLOWED_HOSTS`는 쉼표로 구분한 허용 Host 이름이며 기본값은 `localhost,127.0.0.1`이고 값을 주면 그 목록을 쓴다.

## 시험

추가한 시험은 `web/mesh/tests/test_host_check.py`의 `test_listed_host_returns_200_and_unlisted_host_returns_400` 하나다.

- 변수를 비우면 `127.0.0.1`과 `localhost`의 `GET /api/state`는 200이고 본문은 `fixtures/m2-state.json`과 같다. `Host: evil.example`의 `GET /api/state`와 `GET /api/live-state`는 400 `{"error":"invalid host"}`다.
- `MESH_MAP_ALLOWED_HOSTS=map.example`이면 `map.example`의 `GET /api/state`는 200이다. `evil.example`의 `GET /api/live-state`와 `127.0.0.1`의 `GET /api/state`는 400 `{"error":"invalid host"}`다.

`PYTHONPATH=gateway:.`로 `web/mesh/tests` 11건과 `web/chat/tests` 100건, 합계 111건이 통과했다. 커밋 `cb171e1488913554314e46eaac2f40bb92cddff6` 트리에서 다시 돌렸다. `PYTHONPATH` 없이 새 시험 1건도 통과했다. 서버가 게이트웨이 패키지 경로를 스스로 넣는다. `MESH_MAP_ALLOWED_HOSTS=*`로 기동하면 종료 코드 1과 `MESH_MAP_ALLOWED_HOSTS must be a comma-separated list of exact host names`를 내고 포트를 열지 않는다.

## 커밋

구현 커밋: `cb171e1488913554314e46eaac2f40bb92cddff6`
