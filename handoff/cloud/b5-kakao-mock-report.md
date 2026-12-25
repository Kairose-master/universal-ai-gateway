# B5 로컬 카카오 채널 모의

- 브랜치: `cloud/b5-kakao-mock`
- 기준: `integration/r21` `804fc8ca732444b1404a6e72231e7cdb78de2187`
- 구현 SHA: `a76eed077847889fa36898c41262cabfbe6e70b8`
- 마지막 SHA: `30a0cfceeb8e3a9c5f47ed2de65e23353ed06401`

구현 SHA에 서버, 시험, 속성 표가 있다. 마지막 SHA에 그 내용과 보고서가 있다. 브랜치 팁은 이 SHA 줄을 그 값으로 적은 커밋이다. 이 체크아웃의 `integration/r21`은 `804fc8c`였다.

## 추가·수정한 파일

- 추가: `gateway/gateway/kakao_mock/__init__.py`
- 추가: `gateway/gateway/kakao_mock/server.py`
- 추가: `gateway/gateway/kakao_mock/README.md`
- 추가: `gateway/tests/kakao_mock/__init__.py`
- 추가: `gateway/tests/kakao_mock/test_km_properties.py`
- 수정: `security/properties.md` (12절 KM-P1, KM-P2, KM-P3, KM-P4, KM-P5)
- 추가: `handoff/cloud/b5-kakao-mock-report.md`

구현 SHA가 추가한 `gateway/` 경로는 `gateway/kakao_mock`과 `tests/kakao_mock`이다. 그 커밋의 `gateway/` 트리 ID는 `46237364f7c37290469b53ba127a4da84a27fbed`다.

## 시험

저장소 루트에서 실행했다.

```
python -m pytest gateway/tests/kakao_mock gateway/tests/test_docs_property_ids_defined.py -q
```

결과: `96 passed in 0.32s`. KM-P1부터 KM-P5가 5건이고, `test_docs_property_ids_defined.py`가 91건이다. 의존성은 기존 `gateway/pyproject.toml`의 fastapi, uvicorn, httpx, pydantic, cryptography, jsonschema, cedarpy, mcp와 pytest다. pyproject에 새 의존성은 넣지 않았다.

## 남은 한계

- `gw.message.send`와 이 모의의 연결은 별도 작업이다.
- 빈 문자열, 줄바꿈, 200자 상한은 서버가 거부한다. 이 규칙의 속성 ID는 없어 그 규칙만 보는 시험은 없다.
- KM-P4의 소스 검사는 `gateway/gateway/kakao_mock` 아래 `*.py` 리터럴이다. 같은 디렉터리의 README도 `kakao.com`, `kakaoapi`, `https://` 리터럴이 없다.
- 확인한 비즈메시지 발송 예는 본문 문자열 `code`를 보여 주고, 그 값이 HTTP 상태와 같은지는 예제만으로 확인하지 못했다. 성공 본문은 그 예제의 `code`, `uid`, `cid`, `result.detail_code`, `result.detail_message`를 따른다. 오류는 카카오디벨로퍼스 공통 에러 표의 HTTP 상태와 정수 `code`, `msg`를 따른다.
- 같은 `request_id`는 인증을 통과한 첫 응답(200, 400, 403)을 다시 돌려준다. 401은 기억하지 않는다.
- `clock`의 반환값은 int다. 생략하면 서버마다 1부터 증가하는 정수다.
- `send`는 루프백 호스트의 http와 https를 받는다. 모의 서버의 수신은 HTTP다.
- `.github/workflows/live-p23.yml`의 기대 트리 `70126b135003f10af2b6d60e7a72672638cb120f`는 수정하지 않았다. 이 브랜치의 `gateway/` 트리는 `46237364f7c37290469b53ba127a4da84a27fbed`라 그 워크플로의 트리 비교는 어긋난다.
- 실채널 연결, 실제 키, 카카오 도메인 호출은 이 패키지에 없다. 실채널 연결은 사용자 확인 전까지 하지 않는다.
