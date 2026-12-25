# 채팅 대화 내보내기

시연 화면의 스레드 막대에 `내보내기`가 있다. 이 링크는 `GET /transcript.md`를 연다. 응답 형식은 `text/markdown; charset=utf-8`이다.

## 현재 대화

서버는 프로세스 메모리에 현재 메시지 목록을 둔다. `GET /api/sessions/S1`처럼 공식 시나리오나 재생 화면을 열면 그 화면의 `messages`가 현재 대화가 된다. `POST /api/conversations`로 새 예시 대화를 만들면 목록은 비운다. `POST /api/messages`가 성공하면 응답의 `user`와 `assistant`를 현재 목록 뒤에 붙인다.

공식 화면 메시지의 키는 `cards`, `cursor`, `example`, `id`, `role`, `text`이다. 역할은 `user`와 `assistant`이다. 시연 입력은 여기에 `agent`, `tool`, `tool_calls`, `error`를 더할 수 있다. `tool_calls` 항목은 `name` 또는 `tool`, `arguments` 또는 `args`를 쓴다. LLM 요청용 `history`는 `role`과 `content`이고, 본문 필드 `text`가 없으면 `content`를 본문으로 쓴다.

## Markdown

문서 제목은 `# 대화 기록`이다. 메시지가 없으면 본문은 `대화가 없습니다.`이다.

각 메시지는 `## 사용자`, `## 에이전트`, `## 도구` 중 하나의 제목으로 시작한다. `user`는 사용자, `assistant`와 `agent`는 에이전트, `tool`은 도구다. 그 밖 역할도 에이전트다.

시각은 메시지에 `timestamp`, `time`, `created_at`, `at` 순으로 처음 만나는 비어 있지 않은 문자열만 `시각: 값`으로 적는다. 공식 화면 메시지에는 이 필드가 없다. 서버 시계로 시각을 만들지 않는다.

도구 호출은 `details`로 감싸고 `open`을 붙이지 않는다. 요약은 `도구 호출 · 이름`이고, 인자는 키 이름을 정렬한 JSON 코드 블록이다.

## 마스킹

토큰과 키로 보는 필드 이름은 `token`, `api_key`, `apikey`, `secret`, `key`, `authorization`, `password`, `access_token`, `bearer`, `private_key`이다. 그 필드의 값은 `***`로 바꾼다. 그 필드에 들어 있는 8자 이상 문자열은 본문과 다른 인자 값에서도 `***`로 바꾼다.

## 메서드

`GET /transcript.md`만 Markdown을 반환한다. `POST /transcript.md`는 404 `{"error":"not found"}`이다. HEAD, PUT, DELETE, OPTIONS, PATCH는 표준 라이브러리의 501 HTML이다. 지도 경로의 405 규칙은 이 경로에 쓰지 않는다.

## 단축키

`?`는 입력란, 입력 칸, 선택 목록 밖에서는 단축키 도움말을 열고, 열린 상태에서는 닫는다. Esc는 도움말을 닫는다. 도움말이 닫혀 있을 때 Esc는 좁은 화면의 열린 대화 목록이나 세션 패널을 닫는다. 메시지 입력란의 Enter는 메시지를 보내고 Shift+Enter는 줄을 바꾼다. 도구 호출 요약의 Enter와 Space는 접힌 블록을 펼치고 접는다. 도움말에는 이 키만 적는다.

`--check`는 `/`와 `/api/health`만 확인한다. 단계 막대, 중계 배너, 복구 줄, 말풍선 HTML의 기존 계약은 유지한다.
