보안 감사 대상

- `web/x402view/index.html`의 거래 필터와 정렬, DOM 변경 범위, CSV 링크를 확인한다.
- `web/x402view/server.py`의 Host 검사 순서, CSV 메서드와 인용, 화면 스크립트의 CSP 범위를 확인한다.
- `web/x402view/tests/test_filter_export.py`와 `security/properties.md`의 LIVE-P561 정의 및 시험 노드를 확인한다.
- `handoff/x402view-filter-export.md`와 이 보고서의 사용법 및 검증 기록을 확인한다.

## 기준과 기존 동작

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`이다. `f10a873`은 이 커밋의 조상이다. 동결일은 2026-12-09다.

- 루프백 전용 서버는 시작 시 기록을 읽고 일반 화면과 녹화 화면을 렌더링한다. GET과 HEAD는 `/`, `/index.html` 및 두 경로의 정확한 `?layout=rec`에 응답한다. 다른 경로는 404, 미구현 메서드는 501이다. `--check`는 임시 루프백 포트에서 GET / 상태와 본문 길이를 출력한다.
- `X402VIEW_ALLOWED_HOSTS`의 쉼표 구분 목록이 기본 `localhost,127.0.0.1`을 대체한다. 요청에는 정확히 하나의 Host가 필요하다. 유효한 포트 표기를 분리하고 호스트 이름을 대소문자 구분 없이 정확히 비교한다. 누락·중복·형식 오류·목록 밖 값은 경로 처리 전에 400 JSON으로 거부한다. 잘못된 허용 목록은 시작을 중단한다.
- 기록은 완료된 B3 모의 결제이며 `scenario`, `pass`, `plan`, `payment_amount`, `steps`, `x402`를 사용한다. `plan`에는 KRW, 모의 수취인과 정수 합계가 필요하다. `x402`에는 402 요구, 헤더 구성, 200 응답과 결제 응답 결과, 검증·정산 값이 들어간다. 네트워크는 `mock:test` 또는 `eip155:84532`이며 생략 시 모의를 기본으로 쓴다. 헤더와 키는 길이와 해시 앞 8자리만 표시한다.
- 선택적 `x402.transactions`가 없거나 null이면 기존 결제 한 건을 구성한다. 배열의 거래에는 `id`, 음이 아닌 정수 `amount`, `unit`, `stages`가 들어간다. 화면은 배열 순서로 네 단계의 코드와 금액 및 누락을 표시한다. 첫 거래가 선택되고 인쇄에는 선택한 영수증이 나온다. 영수증 합계에는 정수 2xx 재요청의 금액을 한 번 반영한다. 상단 카드는 B3 실행 기록의 단계별 요약이다.
- 기존 시험은 Host와 네트워크 제한, 헤더·키 요약, 같은 시드의 감사 루트, 카드와 녹화 레이아웃 결정성, `--check` 출력, 타임라인·영수증과 빈 목록을 확인한다.

## 변경과 시험 결과

거래 타임라인에 결과 필터, 거래 번호·금액 정렬, 전체 거래 요약과 CSV 링크를 추가했다. 스크립트는 화면에 렌더링된 거래를 재배치하고 금액을 BigInt로 비교한다. HTML 응답의 CSP는 템플릿 스크립트의 SHA-256 해시만 실행 대상으로 허용한다. Chromium에서 일반·녹화 배치의 필터 네 종류와 정렬 네 종류, 거래 선택과 인쇄 상세를 확인했다. 필터와 정렬 중 추가 HTTP 요청은 배치별 0건이었다.

CSV는 같은 JSON을 읽어 서버를 두 번 기동하고 각 서버에서 GET으로 한 번씩 받았다. 두 본문의 바이트를 직접 비교했다. 화면 전체 거래 요약과 CSV 파싱 결과를 단위별로 비교했다. 금액은 큰 정수의 정밀도도 확인하도록 2⁵³보다 큰 값으로 구성했다.

| 입력 거래 | CSV 데이터 행 / 화면 거래 수 | CSV 합계 = 화면 요약 | 본문 바이트 / 두 본문 일치 | SHA-256 |
| --- | --- | --- | --- | --- |
| 0건 | 0 / 0 | 0, 기록 단위 없음 | 47 / 일치 | `6241513c8ed7a80d294999bc6dcd91c40063b213402eef6e11d528823b10cb54` |
| 1건 | 1 / 1 | KRW 9,007,199,254,740,993 | 88 / 일치 | `e03a103581973ca2afae7552835464241220394e8682bf931f4a7797754de152` |
| 5건, 결제 요구만과 누락 포함 | 5 / 5 | KRW 36,028,797,018,963,980 및 `K,"RW"` 9,007,199,254,740,995 | 270 / 일치 | `f65451a98020e90719eff79a10acbeee16ef12c934b4a1ade109317f835c9b79` |
| 20건 | 20 / 20 | KRW 180,143,985,094,820,050 | 878 / 일치 | `3e78788a15565ffebeff7530f67b449264a09dbac2916f51331343dcf2942c0d` |

5건 입력의 거래 번호 `mock,"3"`과 단위 `K,"RW"`는 각각 `"mock,""3"""`과 `"K,""RW"""`로 인용됐다. CSV 파서는 쉼표와 따옴표를 포함한 원래 필드 값을 복원했다. 헤더 다섯 열, 거래 번호순, 정수 금액, 허용 Host의 GET 200 및 POST·HEAD 501, 목록 밖 Host의 400 JSON도 확인했다.

| 명령 | 결과 |
| --- | --- |
| `python -m pytest web/x402view/tests/test_filter_export.py -q -n 4 -rP` | 4건 통과 |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 종료 코드 0 |
| `python -m pytest web -q -n 4` | 작업 브랜치에서 161건 통과, 1건 실패, 수집 오류 1건. 기준 커밋의 별도 사본에서 157건 통과, 동일 실패와 수집 오류 재현 |
| 채팅 시험 경로를 PYTHONPATH에 추가한 뒤 `python -m pytest web -q -n 4 --import-mode=importlib --deselect web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract` | 162건 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | PASS, 1,611건 통과, 1건 건너뜀, 29건 예상 실패 |

표의 Python은 `/home/box/gate-venv-t/bin/python`이다. 기본 수집 방식에서 `web/chat/tests/test_check_flag.py`와 `web/mesh/tests/test_mesh_check_flag.py`가 같은 모듈 이름으로 충돌한다. LIVE-P492는 빌더의 `uvicorn.run`을 대체하지만 기준 빌더는 `server.run()`으로 실제 리스너를 열며, 시험 실행 시 다른 작업 사본의 프로세스가 8765 포트를 사용 중이었다. 웹 전체 시험의 기존 오류를 수정하려면 이 브리프 범위 밖의 파일 변경이 필요하다. LIVE-P550, 기존 시험 기대값, M1 감사 루트와 S1~S3 핀은 작업 범위에서 보존했다.

변이 검사 필요 여부는 해당 없음이다. 제품 코드 `gateway/gateway`의 변경이 없고 변이 검사는 실행하지 않았다.

## 커밋

- `5f9ea5c6c625a5e007a395903b8c1752d3fd0dbd` 기준 동작과 감사 범위
- `61e7e9905a207f4781a2f11d20bd48067fc9ec0c` 화면 필터·정렬·요약
- `b6e47d9f617d4c766e2b86bac3a5eb72e7276c6d` CSV 경로와 링크
- `445ded9c33106bd56d4ed868265869afdbaac282` LIVE-P561 정의 및 연결 시험
- `fcafd3c8561029d33d868c6dbe5b87c1307339e9` 사용법

검증 결과를 담은 보고서 커밋은 `332041a82a261a95c6fd53af5041345b6c6fb610`이다.
