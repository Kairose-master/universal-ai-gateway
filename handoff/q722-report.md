보안 감사 대상

- `scripts/x402_mock_feed.py`의 고정 시드, 프로필 구성과 정수 금액을 검토한다.
- `gateway/tests/test_x402_mock_feed.py`의 재현성과 렌더 입력 검증을 확인한다.
- `security/properties.md`의 속성 정의와 시험 연결을 확인한다.
- `handoff/x402-mock-feed.md`의 실행 예제를 확인한다.
- `handoff/q722-report.md`에 실행 결과와 커밋을 기록한다.

작업 시작 시 `integration/r21` 및 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`다. 기준에 `f10a873`이 포함된다.

## 렌더 입력 계약

`web/x402view/server.py`의 `render`는 UTF-8 JSON을 읽어 `render_page`에 넘긴다. `web/x402view/README.md`, `tests/test_view.py`의 요약 카드 샘플, `tests/test_receipt_timeline.py`의 영수증 샘플을 대조했다. `handoff/x402-variants-run.md`에는 표준 B3 x402 실행의 감사 12단계와 요약 카드의 결제 단계가 기록되어 있다.

- 화면의 B3 요약은 `scenario`, `pass`, `plan`, `payment_amount`, `steps`, `x402`를 읽는다. `plan.total`과 `payment_amount`는 같은 KRW 정수이며 수취인은 `mock-merchant-01`이다. `steps`의 레인 A·B·C 승인과 `b3.payment` 위치를 카드에 표시한다. `x402`에는 요구·헤더 생성·검증·정산 횟수, 응답 상태·여부와 네트워크를 둔다. 헤더와 키 요약은 선택 항목이다.
- `x402.transactions`는 표시 순서대로 배열을 받는다. 각 항목은 `id`, 음이 아닌 정수 `amount`, `unit`, `stages`를 가진다. 빈 배열은 거래가 없다는 안내를 표시한다.
- 거래 단계는 `request`(GET), `challenge`(402), `proof`(PAYMENT-SIGNATURE), `retry`(HTTP 상태) 순서다. 단계 객체의 `code`를 표시하고 `amount`가 있으면 음이 아닌 정수로 표시한다. 키가 빠진 단계에는 단계 누락을 표시한다. 재요청 코드가 정수 2xx이면 거래 금액을 영수증 합계로 표시하고 그 외에는 0을 표시한다.

## 생성과 렌더 실측

각 프로필을 별도 임시 파일로 두 번 생성하고 바이트를 대조했다. `render(path)`와 `render_page(result, recording=True)`를 직접 호출해 두 HTML의 거래 항목 수를 확인했다. 두 호출 모두 서버 소켓을 열지 않는다.

| 프로필 | 거래 수 | 바이트 일치 | 기본 렌더 바이트 | 녹화 렌더 바이트 | 재요청 누락 | 성공 건수 | 성공 금액 합계(KRW) |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| empty | 0 | 일치 | 7840 | 8279 | 0 | 0 | 0 |
| heavy | 100 | 일치 | 115548 | 115987 | 0 | 80 | 490232 |
| missing | 8 | 일치 | 16522 | 16961 | 4 | 3 | 21891 |
| normal | 10 | 일치 | 18610 | 19049 | 0 | 8 | 50848 |

시드 722에서 정수 곱셈·덧셈·나머지로 금액을 만든다. B3 카드 금액은 성공 거래를 정수 덧셈으로 합산하고 원자 단위 표시는 정수 1000을 곱한다. 영수증은 해당 거래 금액 또는 정수 0을 사용한다. 시험은 거래·단계·합계의 정수 타입과 각 영수증의 표시값을 확인한다. B3 요약의 상태와 감사 단계 표시는 화면용 모의 메타데이터다.

시나리오 검증 범위는 (속성 ID 없음)으로 기록한다. 기존 B3 시나리오 재현성 시험 한 노드에서 고정 시드 두 실행의 감사 루트 일치를 확인했다. 새 생성기에는 `LIVE-P563`을 부여했다. M1 감사 루트, 공식 S1~S3 핀과 기존 시험 기대값의 파일 차이는 없다. 제품 코드 `gateway/gateway` 변경이 없어 변이 검사는 필요 없다.

## 구현 커밋

- `0d19bee` 보고서 초안
- `fba1553d995f7d21bed9762fb486975d4fe3b39d` 렌더 입력 계약
- `501211aaf12c7c1464a7dee9257ea65549bd7016` 거래 생성기
- `aced5e3a2d6224f0e0e16ab82850535dd9ef149b` 시험과 속성 정의
- `7e66243717f510ed470414a7bddf1d704fde79a6` 사용법
- `6943f65e8493af3d91bea511691e155058250c17` 알 수 없는 프로필의 오류 문구와 목록 확인
- `6b0b88a87b6a044a2e2e4e55aeacd216828aa8` 프로필 실측

## 시험 실행

- `gateway`에서 `python -m pytest tests/test_x402_mock_feed.py tests/test_scripts_help.py -q`를 실행해 6건이 통과했다. `python`은 지정 가상환경의 실행 파일을 사용했다.
- 위 두 시험 파일과 `tests/test_docs_property_ids_defined.py`, `tests/test_design_docs_property_refs.py`를 `-q -n 4 -o addopts=`로 실행해 123건이 통과했다.
- 저장소 루트에서 `web/x402view/tests/test_view.py::test_live_p362_recording_audit_root`를 `-q -n 4`로 실행해 1건이 통과했다. 게이트웨이와 웹 시험을 같은 호출에 넣으면 `tests` 패키지 이름이 겹쳐 수집 오류가 발생해 별도 호출로 확인했다.
- 최초 전체 게이트는 수정 전 CLI 시험의 이름 인용부호 가정과, 실행 중 새 시험 파일을 수정해 생긴 오프라인 녹화 시험의 파일 스냅샷 차이로 실패했다. 오류 문구와 목록 확인을 수정한 커밋에서 전체 게이트를 다시 실행했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 scripts/ci_gate.sh --only pytest` 재실행의 종료 코드는 0이다. 게이트 집계는 1616건 통과, 1건 건너뜀, 실패와 오류 0건이다. 자세한 로그는 `/tmp/q722-gate.VJRUFo/pytest.log`에 있다.
- `41916c9dd08cacf88f247bc4729f32367b221936`까지의 커밋에 구현과 앞선 시험 결과가 들어 있다.
