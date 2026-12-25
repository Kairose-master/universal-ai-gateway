# SDK 재시도와 시간 제한

OpenAI, Anthropic, Gemini 어댑터를 만들 때 `timeout`과 `retries`를 키워드 인자로 전달한다. 기존 세션과 모델 전송 객체를 그대로 주입한다.

```python
from assistant_adapters import OpenAIAdapter, RetryExhaustedError

adapter = OpenAIAdapter(session, transport, timeout=2.0, retries=2)

try:
    messages = adapter.run(request)
except RetryExhaustedError as error:
    print(str(error))
    print(error.attempts, error.status_code)
```

| 인자 | 기본값 | 동작 |
| --- | --- | --- |
| `timeout` | `None` | 양의 유한한 초 단위 값이다. 명시할 때마다 `transport.exchange(request, timeout=timeout)`을 호출한다. 전송 구현은 이 값을 네트워크 호출에 적용한다. |
| `retries` | `0` | 최초 시도 이후의 추가 시도 한도다. `2`를 지정하면 최대 3회 전송한다. |
| `sleep` | `time.sleep` | 다음 시도 전 대기 시간을 초 단위로 받는다. 대기 간격은 0.25초부터 두 배씩 늘어나며 최대 4초다. 시험에서는 `sleep=waits.append`로 실제 대기 없이 인자를 기록할 수 있다. |

`timeout`을 생략하면 기존 `exchange(request)` 호출과 전송 자체의 시간 제한이 적용된다. 명시한 값은 전송에 적용되는 시도별 제한이다. 전체 실행에는 각 시도의 소요 시간과 시도 사이 대기가 합산된다. 예를 들어 `urllib` 전송은 `exchange`에서 받은 `timeout`을 `opener.open(request, timeout=timeout)`에 전달한다.

전송에서 발생한 연결 오류와 HTTP 500–599 응답을 재시도한다. 전송 구현은 HTTP 오류를 `urllib.error.HTTPError`로 전달하고, 연결 오류는 `ConnectionError` 계열 또는 문서화된 소켓 오류로 전달한다. `URLError`에 싸인 연결 오류도 처리한다. HTTP 4xx, 응답 시간 초과, 응답 파싱 오류는 즉시 기존 오류 처리로 넘긴다. 재시도하는 작업은 같은 요청을 다시 전송하므로, 요청에 부작용이 있을 때는 서버의 멱등성 보장이 있는 경우에 사용한다. 모델 응답을 받은 뒤 실행하는 도구 호출은 SDK의 재시도 범위 밖에 있다.

재시도가 소진되면 `RuntimeError`의 하위 클래스인 `RetryExhaustedError`를 던진다. `attempts`는 최초 시도를 포함한 총 횟수다. `status_code`는 마지막 HTTP 5xx 코드이며 연결 실패에서는 `None`이다. 오류 문구에는 마지막 원인 한 문장과 조치 한 문장이 들어간다. 요청, 키 값과 원본 예외는 오류에 첨부하지 않는다.
