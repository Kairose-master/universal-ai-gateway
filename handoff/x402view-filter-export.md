# x402 거래 필터·정렬·CSV 내보내기

저장소 루트에서 B3 모의 결제 기록을 만들고 화면을 띄운다.

```bash
PY=/home/box/gate-venv-t/bin/python
"$PY" gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --json > /tmp/b3-x402.json
"$PY" web/x402view/server.py --result /tmp/b3-x402.json
```

브라우저에서 `http://127.0.0.1:8768/`을 연다. 녹화 배치는 `/?layout=rec`에서 연다. 거래 타임라인의 결과 메뉴와 정렬 메뉴는 열린 페이지에서 거래 목록을 갱신한다.

| 결과 | 판정 |
| --- | --- |
| 전체 | 모든 거래를 표시한다. |
| 성공 | 네 단계가 있고 재요청 코드가 정수 2xx이다. |
| 결제 요구만 | 요청과 결제 요구 단계만 있고 결제 요구 코드는 402이다. |
| 누락 | 성공 또는 결제 요구만 조건을 충족하지 않은 거래이다. |

기본 정렬은 기록 순서다. 거래 번호는 문자열 순으로 정렬한다. 금액은 정수로 비교하고 같은 금액이면 거래 번호순으로 정렬한다. 선택한 거래가 필터에서 숨겨지면 첫 번째 표시 거래의 영수증이 열린다. 전체 거래 요약은 기록 금액을 단위별로 합산하고, 각 영수증 합계는 재요청 코드가 정수 2xx일 때 거래 금액을 반영한다.

**CSV 내보내기**를 누르거나 `curl -o export.csv http://127.0.0.1:8768/export.csv`를 실행한다. CSV는 화면에서 고른 조건과 관계없이 전체 거래를 거래 번호순으로 내보낸다. 헤더는 `transaction_id,stage_count,amount,unit,result`이다. 단계 수는 기록된 표준 단계의 수이고, 금액은 구분 기호 없는 정수이다. 결과는 `success`, `challenge-only`, `missing`으로 표시한다. 빈 거래 목록은 헤더만 내려받는다.

`/export.csv`는 GET을 받는다. 허용 Host에서 다른 메서드를 쓰면 501이다. Host 검사에는 기존 `X402VIEW_ALLOWED_HOSTS` 설정이 적용되며 기본 허용 목록은 `localhost,127.0.0.1`이다.

LIVE-P561 시험은 `/home/box/gate-venv-t/bin/python -m pytest web/x402view/tests/test_filter_export.py -q -n 4`로 실행한다.
