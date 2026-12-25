# x402 모의 결제 어댑터

- 브랜치: `cloud/x402-adapter`
- 기준: `integration/r21` `70d0f1e` (작업 시작 시점의 로컬 팁은 `804fc8c`)
- 구현 커밋: `c5e7a057139f771f42cf70eed06b0bc9b1f8ebda`
- 기준 병합: `52abd1c66126c1eafa5aa4de55bc135574c373b5`
- LIVE-P23 `gateway/` 트리: `a8c5907d4f7d5a033c8a268bd76c179d5da9dff8`
- 첫 push `45689863e0ca544deb0d8119d182f4f29e482442`의 pytest·roots·gitleaks·diffcheck는 통과했다. p23은 트리 `caf08b19f124b2f8157ea1ec04b649d35e85a9b3`이 핀 `70126b13`과 달라 실패했다. 원격 기준을 머지한 뒤 핀을 위 트리로 고친 커밋이 브랜치 팁이다.

## 추가·수정한 파일

추가:

- `gateway/gateway/x402/__init__.py`
- `gateway/gateway/x402/_http.py`
- `gateway/gateway/x402/client.py`
- `gateway/gateway/x402/codec.py`
- `gateway/gateway/x402/mock_facilitator.py`
- `gateway/gateway/x402/mock_merchant.py`
- `gateway/gateway/x402/networks.py`
- `gateway/gateway/x402/types.py`
- `gateway/gateway/x402/README.md`
- `gateway/tests/x402/test_properties.py`
- `handoff/cloud/x402-adapter-report.md`

수정:

- `security/properties.md` (X402-P1~P6)
- `.github/workflows/live-p23.yml` (`expected_tree`를 머지 후 `gateway/` 트리 `a8c5907d4f7d5a033c8a268bd76c179d5da9dff8`로 고정. S1–S3 감사 루트는 그대로다.)

`gateway/gateway/enforce.py`, `orchestrator.py`, `connectors.py`를 비롯한 기존 제품 파일은 그대로 두었다.

## 시험

`gateway/`에서 실행했다. 이 환경의 가상환경에는 cedarpy가 없어 부모 `conftest.py`를 끄고 돌렸다. x402 시험은 그 픽스처를 쓰지 않는다.

```
python -m pytest tests/x402/test_properties.py tests/test_docs_property_ids_defined.py -p no:cacheprovider --noconftest --override-ini='addopts=' -q
```

결과: `112 passed, 1 skipped in 10.38s`

x402 시험만:

```
python -m pytest tests/x402/test_properties.py -p no:cacheprovider --noconftest --override-ini='addopts=' -q
```

결과: `21 passed, 1 skipped in 10.34s`

건너뛴 1건은 `test_x402_p1_header_names_match_the_installed_package`다. 공식 `x402`는 프로젝트 의존성이 아니다. 확인용으로 PyPI `x402==2.30.0`을 `--no-deps`로 임시 설치하면 그 시험은 `1 passed`였고, 설치는 다시 지웠다. 휠 `x402/http/constants.py`의 헤더 다섯 값(`PAYMENT-REQUIRED`, `PAYMENT-SIGNATURE`, `PAYMENT-RESPONSE`, `X-PAYMENT`, `X-PAYMENT-RESPONSE`)은 이 모듈과 같다. 패키지의 기본 퍼실리테이터 URL은 이 저장소 코드에 넣지 않았다.

## 남은 한계

- 결제 경로(`enforce.py`, `orchestrator.py`, `connectors.py`)와는 묶여 있지 않다.
- 서명 확인은 authorization 정규화 JSON에 대한 Ed25519다. EIP-712 복구와 온체인 확정은 없다. 성공한 `transaction`은 `mock:`와 sha256 64자리다.
- 이 모듈이 내는 `PaymentRequired`, `VerifyResponse`, `SettleResponse`에는 `mock: true`가 있다.
- 허용 네트워크는 Base Sepolia(`eip155:84532`, v1 이름 `base-sepolia`)와 `mock:test`뿐이다. `mock:test`에는 v1 이름이 없어 `version=1`이면 `ValueError`다.
- 판매 서버의 `maxTimeoutSeconds`는 60으로 고정한다.
- 새 패키지 의존성은 추가하지 않았다.
