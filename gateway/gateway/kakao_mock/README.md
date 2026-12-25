# 로컬 카카오 채널 모의

B5 한 줄 공지의 수신 쪽을 이 프로세스 안에서 흉내 낸다. 바인드 주소는 `127.0.0.1`이다. 다른 주소로 `serve`를 호출하면 `ValueError`다. 토큰은 `KakaoChannelMock` 생성 인자다. 서버는 `Authorization` 값을 응답 본문, 저장 목록, 로그에 복사하지 않는다. 이 패키지의 파이썬 코드는 카카오 호스트로 요청을 보내지 않는다. `gw.message.send` 연결은 이 패키지 밖에 있다.

실채널 연결은 사용자 확인 전까지 하지 않는다.

실행 예:

```python
import os
from gateway.kakao_mock import KakaoChannelMock, send

server = KakaoChannelMock(
    token=os.environ["KAKAO_MOCK_TOKEN"],
    allowed_rooms={"team"},
)
server.serve("127.0.0.1", 8091)
send(
    "http://127.0.0.1:8091/v1/channel/messages",
    os.environ["KAKAO_MOCK_TOKEN"],
    "team",
    "오늘 배포 완료",
    "req-1",
)
```

## 엔드포인트

| 메서드 | 경로 | 인증 | 역할 |
| --- | --- | --- | --- |
| POST | `/v1/channel/messages` | Bearer | 본문 `room`, `text`, `request_id`를 받아 허용된 방에 한 줄을 저장한다 |
| GET | `/v1/channel/messages` | Bearer | 저장된 메시지 목록. 시험과 화면이 읽는다 |
| GET | `/healthz` | 없음 | `{"status": "ok"}`. 메시지와 토큰은 없다 |

POST 헤더는 `Authorization: Bearer <token>`, `Content-Type: application/json`이다.

성공 본문:

```json
{"code":"200","uid":"1","cid":"<request_id>","result":{"detail_code":"NRM0000","detail_message":"성공"}}
```

오류 본문은 `code`(정수)와 `msg`(문자열)다.

| 조건 | HTTP | code | msg |
| --- | --- | --- | --- |
| 토큰 없음, 불일치, Bearer 아님 | 401 | -401 | `invalid_token` |
| Content-Type이 application/json이 아님 | 400 | -8 | `invalid_content_type` |
| JSON이 깨짐 | 400 | -2 | `invalid_json` |
| JSON 값이 객체가 아님 | 400 | -2 | `invalid_body` |
| `request_id`가 비어 있지 않은 문자열이 아님 | 400 | -2 | `invalid_request_id` |
| `room`이 문자열이 아님 | 400 | -2 | `invalid_room` |
| `room`이 `allowed_rooms`에 없음 | 403 | -5 | `room_not_allowed` |
| `text` 형식, 빈 문자열, 줄바꿈, 길이 초과 | 400 | -2 | `invalid_text`, `text_empty`, `text_not_single_line`, `text_too_long` |

거절된 요청은 메시지 목록에 들어가지 않는다. `request_id`가 비어 있지 않은 문자열이면 그 응답을 기억한다. 같은 `request_id`의 다음 요청은 첫 응답을 그대로 돌려주고 목록을 늘리지 않는다. 401은 기억하지 않는다. 본문의 `room`, `text`, `request_id` 외 필드는 저장하지 않는다.

저장 항목 필드는 `uid`, `cid`, `request_id`, `room`, `text`, `received_at`다. `uid`는 저장 순서의 십진 문자열이다. `cid`와 `request_id`는 같은 값이다. `received_at`는 생성 인자 `clock`의 반환값이다. `clock`을 생략하면 서버마다 1부터 증가하는 정수다. 벽시계는 호출하지 않는다.

`text`의 상한은 파이썬 문자열 길이 200자다. 빈 문자열은 거부한다. 줄바꿈 문자(`\n`, `\r`, `\v`, `\f`, U+0085, U+2028, U+2029)가 있으면 거부한다. 공백만 있는 문자열은 한 줄로 저장한다.

`send(url, token, room, text, request_id)`는 스킴이 http 또는 https이고 호스트가 루프백(`127.0.0.0/8`, `::1`, `localhost`)인 URL만 연다. 사용자 정보가 있는 URL은 거부한다. 리다이렉트를 따라가지 않고 환경 변수의 프록시를 쓰지 않는다. 바인드는 `127.0.0.1`만 허용한다. `send`가 허용하는 `localhost`와 `::1`도 바인드 주소로는 `ValueError`다.

## 공개 문서와 맞춘 부분

2026-12-03에 확인한 문서다.

- 카카오 i 커넥트 메시지, 비즈메시지 알림톡 발송. 요청 헤더 `Authorization: Bearer {oauthToken}`, `Content-Type: application/json`. 성공 본문 필드는 문자열 `code` `"200"`, `uid`, `cid`, `result.detail_code` `NRM0000`, `result.detail_message` `성공`이다. 같은 문서가 본문 `code`로 적는 다른 값은 `100`(처리 중), `400`(권한 오류), `410`(입력값 오류), `420`(파일 오류), `500`(내부 오류), `510`(발송 실패), `520`(재발송 가능)이다. 발송 경로 예는 `POST /v2/send/kakao`이고, 문서의 운영 호스트 예는 `bizmsg-web.kakaoenterprise.com`이다. `cid`는 고객사 정의 Key ID다.
- 카카오디벨로퍼스 REST API 공통 에러 코드. 오류 본문은 정수 `code`와 `msg`이고 HTTP 상태가 표와 같이 온다. `-401`은 401(유효하지 않은 토큰), `-2`는 400(인자 누락·형식·범위), `-5`는 403(요청 권한 없음), `-8`은 400(헤더 오류)이다.
- 카카오톡 채널 API 에러 코드 표는 채널 존재, 제재, 고객파일에 대한 값이다. 방 이름 허용 목록 항목은 그 표에 없다. 디벨로퍼스 안내에서 채널에 붙은 친구에게 보내는 발송은 비즈메시지 쪽이다.

## 이 모의에서 정한 부분

- 경로 `/v1/channel/messages`와 `/healthz`.
- 요청 필드 이름 `room`, `text`, `request_id`. 공개 알림톡 요청 필드는 `message`, `phone_number`, `cid`, `sender_key`, `template_code`, `message_type` 등이다. 이 모의는 `request_id`를 응답 `cid`에 넣는다.
- 성공 본문은 비즈메시지 예제의 문자열 `code`와 `uid`, `cid`, `result`를 따른다. 오류 본문은 디벨로퍼스 공통 에러의 HTTP 상태, 정수 `code`, `msg` 키를 따른다. 확인한 비즈메시지 응답 예는 본문 `code`를 보여주고, 그 값이 HTTP 상태와 같은지는 예제만으로 확인하지 못했다.
- `msg` 문자열은 이 모의의 고정 값이다. 공개 에러 표는 원인 설명이지 `room_not_allowed` 같은 고정 `msg`가 아니다. 허용 목록 거부는 HTTP 403, 정수 코드 `-5`에 실었다.
- 텍스트 상한 200자, 한 줄, 빈 문자열 거부. 알림톡 `message` 길이는 문서에 text(1000)으로 적혀 있다.
- 같은 `request_id`가 첫 응답을 다시 돌려주는 동작. 확인한 발송 문서에서 `cid`는 고객사 정의 Key ID이고, 재전송이 첫 응답을 재사용한다는 문장은 없다.
- `GET /v1/channel/messages`와 `GET /healthz`.
- 수신자 모델은 생성 인자 `allowed_rooms`의 방 이름이다. 공개 발송 API의 수신자는 전화번호, 친구 uuid, 고객파일이다.
- 바인드 주소 `127.0.0.1`과 `send`의 루프백 제한.

## 속성

KM-P1, KM-P2, KM-P3, KM-P4, KM-P5는 `security/properties.md` 12절과 `gateway/tests/kakao_mock/test_km_properties.py`에 있다.
