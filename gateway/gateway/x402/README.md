# x402 모의 결제 어댑터

게이트웨이 결제 경로에 붙이기 전의 x402 HTTP 모듈이다. 기본은 스펙 v2이고, v1 헤더는 `version=1`에서만 쓴다. 이 디렉터리의 서버는 `127.0.0.1`에만 바인드한다.

## 헤더

| 버전 | 방향 | 이름 | 값 |
| --- | --- | --- | --- |
| v2 | 서버 → 클라이언트 | `PAYMENT-REQUIRED` | base64 JSON `PaymentRequired` |
| v2 | 클라이언트 → 서버 | `PAYMENT-SIGNATURE` | base64 JSON `PaymentPayload` |
| v2 | 서버 → 클라이언트 | `PAYMENT-RESPONSE` | base64 JSON `SettleResponse` |
| v1 | 서버 → 클라이언트 | 본문 | JSON `PaymentRequired`, 상태 402 |
| v1 | 클라이언트 → 서버 | `X-PAYMENT` | base64 JSON `PaymentPayload` |
| v1 | 서버 → 클라이언트 | `X-PAYMENT-RESPONSE` | base64 JSON `SettleResponse` |

인코드는 키를 정렬하고 공백을 뺀 JSON을 표준 base64로 만든다. 디코드 상한은 16KiB다. 깨진 base64·JSON·스키마·버전은 `ValueError`다. 금액은 원자 단위 십진 문자열만 받는다.

상태 매핑은 결제 필요 402, 잘못된 결제 400, 결제 실패 402, 서버 오류 500, 성공 200이다.

## 흐름

```
클라이언트              모의 판매 서버              모의 퍼실리테이터
    | GET /premium-data        |                          |
    |------------------------->|                          |
    | 402 PAYMENT-REQUIRED     |                          |
    |<-------------------------|                          |
    | GET + PAYMENT-SIGNATURE  |                          |
    |------------------------->| POST /verify             |
    |                          |------------------------->|
    |                          | isValid                  |
    |                          |<-------------------------|
    |                          | 고정 JSON 준비           |
    |                          | POST /settle             |
    |                          |------------------------->|
    |                          | SettleResponse           |
    |                          |<-------------------------|
    | 200 PAYMENT-RESPONSE     |                          |
    |<-------------------------|                          |
```

`fetch_requirements(url)`는 루프백 GET으로 402만 읽는다. `build_payment_header(...)`는 헤더 문자열만 만들고 소켓을 열지 않는다. 게이트웨이는 승인 확인 뒤에 헤더 생성 함수를 호출하면 된다.

판매 서버 카운터는 `payment_required`(402 응답 수), `verify`(verify 호출 수), `settle`(성공한 settle 수)이다. `GET /counters`로도 본다.

## 모의와 실제

이 모듈의 확정은 프로세스 안의 nonce 집합이다. 서명 입력은 authorization을 정규화한 JSON이고, 알고리즘은 호출자가 넘긴 Ed25519 키다. 체인에 거래를 보내지 않고, EIP-712 서명을 복구하지 않는다. 성공한 `transaction`은 `mock:`와 64자리 다이제스트다. 퍼실리테이터 JSON, 402·200 본문, 이 문서에 `mock`을 둔다. 시계는 생성 인자로 주입한다.

## 허용 네트워크

| 이름 | CAIP-2 | v1 이름 | 자산 |
| --- | --- | --- | --- |
| Base Sepolia | `eip155:84532` | `base-sepolia` | `0x036CbD53842c5426634e7929541eC2318f3dCF7e` (USDC) |
| 모의 | `mock:test` | 없음 | `mock:usdc` |

표에 없는 이름은 `ValueError`다. 환경 변수나 파일로 항목을 더하지 않는다. 가격, 수취인, 네트워크는 `MockMerchant` 생성 인자다. 제한 시간은 60초로 고정한다.

## 다음 작업

`gateway/gateway/enforce.py`, `orchestrator.py`, `connectors.py`와의 결속은 별도 작업이다. 이 모듈은 그 파일을 수정하지 않는다.
