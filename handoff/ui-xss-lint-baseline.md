# 화면 XSS 정적 점검 기준

기준은 `integration/r21` 작업 시작 커밋 `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`다. 채팅·하네스·메시의 정적 디렉터리와 x402·상태 화면의 JS·HTML 24개를 확인했다.

`python3 scripts/ui_xss_lint.py`의 종료 코드는 1이고 FAIL 1건, ALLOW 7건, WARN 0건이다. 아래 표는 명령의 출력이다.

| 판정 | 파일 | 줄 | 패턴 | 사유 |
| --- | --- | --- | --- | --- |
| FAIL | web/chat/static/app.js | 819 | innerHTML | 허용 목록에 없는 구문 |
| ALLOW | web/chat/static/app.js | 1066 | href | 같은 출처의 고정 메시 경로를 사용한다. |
| ALLOW | web/chat/static/conversation_list.js | 40 | href | 스타일 링크에 같은 출처의 고정 CSS 경로를 사용한다. |
| ALLOW | web/chat/static/conversation_list.js | 45 | src | 스크립트에 같은 출처의 고정 JS 경로를 사용한다. |
| ALLOW | web/harness/static/audit_view.js | 301 | innerHTML | 감사 행의 문자열은 esc로 이스케이프한다. 순번과 건수는 정수이고 선택과 판정에 따른 마크업은 고정 분기에서 만든다. |
| ALLOW | web/harness/static/guide.js | 155 | innerHTML | 안내 단계와 문구는 esc로 이스케이프한다. 버튼 문구와 안내 상태는 고정값에서 선택한다. |
| ALLOW | web/harness/static/harness.js | 442 | innerHTML | 응답 문자열은 esc 또는 plain으로 이스케이프하거나 제한된 식별자·해시 형식으로 검사한다. 숫자와 고정 열거값을 사용한다. |
| ALLOW | web/mesh/static/memory_map.js | 252 | setAttribute(동적 이름) | SVG 호출부는 속성 키를 리터럴로 지정한다. 사용자 표시 문구는 textContent로 넣고 마커는 내부 조각을 참조한다. |

## FAIL 검토

| 위치 | 위험도와 자료 출처 | 권장 수정 |
| --- | --- | --- |
| `web/chat/static/app.js:819` | 중간. 하네스 패널 모듈을 쓸 수 없을 때 서버 응답의 `cursor.memory.html`을 HTML로 파싱하고 붙인다. 현재 서버의 `web/chat/memory_panel.py`는 키와 상태를 `html.escape`로 처리한다. 서버 렌더러의 이스케이프에 의존하는 경계다. | 응답의 `memory.entries`를 순회해 `createElement`와 `textContent`로 메모리 목록을 구성한다. |

## 검출 범위

- `--json`은 판정과 파일·줄·구문·사유를 출력한다. `--list`는 검출 패턴을 출력하고 `--list --json`은 패턴 배열을 출력한다.
- 허용 항목은 파일·패턴·구문으로 식별한다. 줄이 이동해도 같은 구문을 대조하고, 같은 구문이 추가되면 등록된 횟수를 넘는 사용은 FAIL이다. 구문이 사라지면 WARN이다.
- HTML에서는 인라인 스크립트, 이벤트 속성, 템플릿과 실행형 URL 속성을 점검한다. JS에서는 직접 구문을 점검한다. 텍스트 표시용 `textContent`와 텍스트 노드, 고정 HTML 링크, 함수 콜백 타이머는 결과 표에서 제외한다.
- 토큰 기반 점검의 범위는 직접 사용이다. 별칭·계산된 속성명·변수에 담긴 타이머 문자열·템플릿 리터럴 보간 내부의 호출과 서버 HTML 템플릿의 데이터 흐름은 수동 검토가 필요하다. 허용된 렌더러나 SVG 호출부를 수정할 때는 허용 사유를 다시 확인한다.
