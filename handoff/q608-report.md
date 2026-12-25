보안 감사 대상

- `web/x402view/README.md`의 Host 응답 행에서 LIVE-P450과 LIVE-P451을 함께 참조한다.
- `web/x402view/tests/test_view.py`의 시험 이름과 독스트링에서 같은 두 속성을 참조한다. 감사자는 이름과 독스트링에만 변경이 있는지 확인한다.

## 작업 기준

- 작업 시작 시 `wt-r21` HEAD 및 `integration/r21`은 모두 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이었다.
- 동결일은 2026-12-09다. q600 우선순위 표와 q597 상태표는 각각의 작업 사본에서 확인했다.
- 시작 시 지정된 `rg` 검색은 README와 시험 독스트링의 기존 세 ID, 속성 표의 LIVE-P450~LIVE-P452 정의, Host·네트워크 전용 시험의 세 ID 참조를 찾았다.

## ID 대응

| 기존 ID | 대응 및 근거 |
| --- | --- |
| LIVE-P360 | LIVE-P450과 LIVE-P451. 기존 행은 허용 Host와 목록 밖 Host 응답을 함께 설명한다. 녹화 화면 시험은 `localhost`에서 HTTP 200과 모의 결제 문구를, `outside.example`에서 HTTP 400과 오류 본문을 확인한다. 세 루프백 Host와 잘못된 포트 형식까지 포함하는 검사는 `test_host_network.py`에 있다. |
| LIVE-P361 | 유지. 화면의 표시 순서와 헤더·키의 길이 및 해시 요약에 대응하는 주장이 LIVE-P450~LIVE-P452에 없다. |
| LIVE-P362 | 유지. 같은 시드로 실행한 감사 루트의 일치에 대응하는 주장이 LIVE-P450~LIVE-P452에 없다. LIVE-P452는 지원 범위 밖 네트워크의 기동 거부와 네트워크 필드가 없는 기록의 기본값을 정의한다. |

## 검증

- `PYTHONPATH=gateway:. python -m pytest web/x402view/tests -q`는 3건 통과했다. 지정된 가상 환경의 Python을 사용했다.
- 같은 Python과 PYTHONPATH로 `web/x402view/tests`, `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4`로 함께 실행해 120건이 통과했다.
- `rg -n 'LIVE-P36[012]' web/x402view`에는 유지 사유를 기록한 LIVE-P361과 LIVE-P362만 남았다.
- 제품 코드 변경이 없어 변이 검사는 필요 없다.

## 변경 커밋

두 파일의 속성 참조 정정과 보고서 초안은 `817a545f81ceb2e7190fbb215db038fbb00ae373`에 담았다. 검증 결과와 변경 SHA는 보고서 후속 커밋에 기록했다.
