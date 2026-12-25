# x402 모의 거래 자료 생성

저장소 루트에서 실행한다. `--out`에 지정한 파일을 UTF-8 JSON으로 쓴다. 같은 경로에 파일이 있으면 덮어쓴다.

```bash
python scripts/x402_mock_feed.py --help
python scripts/x402_mock_feed.py --list
python scripts/x402_mock_feed.py --profile normal --out /tmp/x402-normal.json
python web/x402view/server.py --result /tmp/x402-normal.json
```

브라우저에서 `http://127.0.0.1:8768/`을 열면 거래 타임라인이 나타난다. 녹화 배치는 `/?layout=rec`에서 본다.

| 프로필 | 거래 수 | 표시 내용 |
| --- | ---: | --- |
| empty | 0 | 거래 없음 안내 |
| heavy | 100 | 성공과 HTTP 503 재요청 |
| missing | 8 | 재요청 누락, 결제 증빙과 재요청 동시 누락, 완료 및 실패 |
| normal | 10 | 성공 8건과 HTTP 503 재요청 2건 |

같은 프로필로 반복 생성하면 파일 바이트가 같다. JSON에는 생성 시각이 없다. B3 요약 카드는 모의 메타데이터를 사용하며, 카드 금액은 재요청 성공 거래의 KRW 금액 합이다. 각 영수증은 자신의 재요청 코드가 정수 2xx일 때 거래 금액을, 그 외에는 0을 표시한다. 도움말과 프로필 목록은 파일을 만들지 않는다. 알 수 없는 프로필을 지정하면 표준 오류에 알려진 이름을 표시하고 코드 2로 종료한다.
