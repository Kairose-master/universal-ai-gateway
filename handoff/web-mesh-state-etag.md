# 광장 상태 ETag와 증분 조회

메모리 지도 서버의 `GET /api/state`와 `HEAD /api/state`는 상태 파일의 JSON 객체를 정렬한 바이트로 ETag를 만든다. 화면 정적 파일 `web/mesh/static`은 이 변경에 포함되지 않는다.

## ETag

서버는 파일을 한 번 읽고 `json.loads`로 객체를 얻는다. 그 객체를 `sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`로 직렬화한 UTF-8 바이트의 SHA-256이 ETag이다. 헤더 값은 큰따옴표로 감싼 16진수이다. 해시 입력은 그 바이트뿐이다.

조건부 헤더가 없는 요청의 본문은 상태 파일 바이트이다. `since`가 없는 다른 질의도 그 본문이다. `If-None-Match`를 쉼표로 나눈 항목 중 하나가 현재 ETag와 같으면 304를 낸다. 304의 본문은 비어 있고 `Content-Length`는 0이며 ETag는 유지된다. 값이 다르면 200과 파일 본문, 새 ETag를 낸다.

JSON 객체가 아니면 ETag를 붙이지 않고 파일 바이트를 200으로 낸다. `--check`의 스키마 실패는 기존과 같이 400과 `{"error":"invalid_state"}`이다.

## since

`since`는 이벤트 번호이다. 이벤트는 `steps` 항목 가운데 `step`이 0 이상의 정수인 것이다. 허용 값은 `0`과 선행 0이 없는 10진 정수이고, 마지막 이벤트 번호 이하이다. 그 값보다 큰 `step`만 `{"steps":[...]}`로 정렬해 200을 낸다. 마지막 번호와 같으면 `steps`는 빈 배열이다. 이 본문 바이트가 곧 ETag의 입력이다.

값이 비어 있거나 음수, 소수, 선행 0, 중복이면 400과 `{"error":"since는 0 이상의 정수여야 한다."}`이다. 마지막 번호보다 크면 400과 `{"error":"since가 이벤트 범위를 벗어났다."}`이다. 상태 파일이 JSON 객체가 아니면 400과 `{"error":"상태 JSON을 읽을 수 없다."}`이다.

## 폴러

`web/mesh/live.py`의 `LivePoller._http`는 노드의 200 응답에 `ETag`가 있으면 노드, 메서드, 경로별로 태그와 JSON을 저장한다. 다음 요청에 `If-None-Match`로 그 태그를 보낸다. 304이면 저장한 JSON을 200으로 넘겨 이전 상태를 유지한다. 실패 횟수와 `stale_nodes`는 기존 `_gather` 분기를 탄다. 200이 아니거나 저장이 없는 304는 `OSError("node read failed")`이다. ETag가 없는 200은 태그를 저장하지 않으며 다음 요청에 `If-None-Match`를 넣지 않는다.

채팅 중계의 노드 요청은 `web/chat/live.py`의 `RelayPoller._call_node`가 담당한다.

## 유지한 응답

없는 경로는 404, `POST`를 비롯한 미구현 메서드는 501이다. 둘 다 표준 라이브러리 HTML이다. 허용 Host와 `{"error":"invalid_host"}`는 기존과 같다. `GET /api/live-state`의 404와 503은 이 경로의 ETag 규칙을 쓰지 않는다.

속성 정의는 LIVE-P565이다. 시험은 `web/mesh/tests/test_state_etag.py`이다.
