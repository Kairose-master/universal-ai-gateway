# 실제 AI 모델 목록 엔드포인트 점검

저장소 루트에서 실제 AI 실행에 사용할 환경으로 아래 명령을 실행한다. `GATEWAY_LLM_BASE_URL`은 OpenAI 호환 기본 주소다. 기본 주소 끝에 `/models`를 붙여 GET을 한 번 보낸다. `--timeout`은 소수도 받는 양의 초 단위 값이며 기본값은 5초다.

```sh
python scripts/llm_endpoint_probe.py --timeout 5
```

`OMNIROUTE_API_KEY`가 설정돼 있으면 Bearer 인증 헤더에 사용한다. 키는 `~/.local/bin/omni-coder`가 제공하는 환경에서 받는다. 출력은 키의 있음·없음, HTTP 상태 코드와 경과 시간(ms)을 표시한다. 성공 응답 본문이 JSON 배열이거나 JSON 객체의 `data`가 배열이면 모델 개수를 표시한다. 응답 원문, 모델 이름, 주소, 키와 외부 예외 메시지는 출력에서 제외한다.

| 종료 코드 | 의미 |
| --- | --- |
| 0 | HTTP 200 |
| 1 | 200 이외의 HTTP 상태 |
| 2 | 잘못된 옵션 또는 시간 제한 |
| 3 | `GATEWAY_LLM_BASE_URL` 미설정 |
| 4 | 연결 실패 또는 사용할 수 없는 주소 |

이 점검의 대상은 모델 목록 경로다. 실제 AI는 재현 보장 없음. 감사 바이트 재현 점검은 별도 명령으로 실행한다.

```sh
bash scripts/harness_plaza_repro.sh
```
