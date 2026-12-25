# x402 12/6 결정 입력 실행 대조

측정 커밋은 `integration/r21` `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 같은 SHA다. 작업 사본은 `/workspace/kakao-gateway/wt-q648`, 브랜치는 `q648-x402-decision-inputs-run`이다. 동결일은 2026-12-09이다. 실행 기록은 `/tmp/q648-run`이다. 파이썬은 `/home/box/gate-venv-t/bin/python`이다. 속성 ID는 (속성 ID 없음)이다.

줄 번호는 수정 뒤 파일 기준이다. 수정은 같은 줄 안에서 했다. 서버 명령은 19071·19072와 문서의 `--port 0`을 모두 실행했다. 두 포트 모두 바인드 전에 종료 코드 2로 끝났고, 남긴 PID는 없다.

## 대조표

| 문서 | 줄 | 주장 | 실행 명령 | 실제 출력 | 판정 |
| --- | --- | --- | --- | --- | --- |
| 상태 | 3 | 기준 커밋 `07ce750ff58a013b1134726c1ad4b3c0a2a5db3b`, 작업 시작 HEAD도 그 값, 실행 위치 `wt-q597` | `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` (작업 시작), `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` | 둘 다 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82` | 불일치. 기준과 실행 위치를 `7a08aa9`, `wt-q648`로 고쳤다. |
| 상태 | 3 | `b2f8c56`은 기준 커밋의 조상 | `git merge-base --is-ancestor b2f8c56 7a08aa94b8f88f976ec0d2ae660dfe798beabb82` | 조상이다. `07ce750`의 조상이기도 하다 | 일치 |
| 상태 | 5 | 시나리오 파일 `gateway/scripts/scenario_b3_copurchase.py`. 루트 스크립트가 그 모듈을 두 번 실행 | `test -f gateway/scripts/scenario_b3_copurchase.py`; `nl -ba scripts/ci_scenario_roots.py` 49~54행과 101~102행 | 파일 있음. 결제 런은 `scripts.scenario_b3_copurchase`, 시도는 `(1, 2)` | 일치 |
| 상태 | 7 | B3-x402 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` | `scripts/scenario_roots.json`의 `B3-x402.gateway`; `scripts/ci_scenario_roots.py B3-x402` | 핀 값 동일. 표준 출력 `B3-x402 감사 루트 일치`, 종료 0 | 일치 |
| 상태 | 7 | B3-x402-v1과 B3-x402-sepolia `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858` | 핀 JSON; `scripts/ci_scenario_roots.py B3-x402-v1 B3-x402-sepolia` | 두 키 모두 그 해시. `B3-x402-v1 감사 루트 일치`, `B3-x402-sepolia 감사 루트 일치`, 종료 0 | 일치 |
| 상태 | 13 | 헤더 상수 5개 | `nl -ba gateway/gateway/x402/codec.py` 23~27행 | `PAYMENT-REQUIRED`, `PAYMENT-SIGNATURE`, `PAYMENT-RESPONSE`, `X-PAYMENT`, `X-PAYMENT-RESPONSE` | 일치 |
| 상태 | 17 | 허용 이름은 `eip155:84532`와 `mock:test` | `nl -ba gateway/gateway/x402/networks.py` 42~60행 | `_BY_NAME` 키는 `eip155:84532`, `base-sepolia`, `mock:test` | 불일치. 허용 이름 세 개로 고쳤다. |
| 상태 | 19 | 같은 시드 두 번 비교는 `test_p904_same_seed_repeats_the_audit_root` 한 건 | `rg -n "def test_p904_same_seed_repeats_the_audit_root" gateway/tests/test_x402_binding.py` | `153:def test_p904_same_seed_repeats_the_audit_root` | 일치 |
| 상태 | 20 | 결제 분기 1254행, `PaymentDenied` 858행 | `nl -ba gateway/gateway/enforce.py` 858행과 1254~1257행 | 858행 `except x402_binding.PaymentDenied`. 1254행 `gw.payment.create`, 1256행에서 `x402_binding.effect` | 일치 |
| 상태 | 21 | 기본값은 v2와 `mock:test`. 핀 이름은 B3-x402 | `nl -ba gateway/scripts/scenario_b3_copurchase.py` 10~11행 | 10행 기본 버전 2. 11행 기본 네트워크 `mock:test` | 일치 |
| 상태 | 22 | `--x402-version 1 --x402-network mock:test`는 `check_x402_options`가 거부. v1 헤더는 `X-PAYMENT`, `X-PAYMENT-RESPONSE` | `cd gateway && python -m scripts.scenario_b3_copurchase --seed 42 --payment x402 --x402-version 1 --x402-network mock:test --json` | 종료 2. 표준 출력 0바이트. 표준 오류 마지막 줄 `scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.`. 헤더 문자열은 codec.py 26·27행 | 일치 |
| 상태 | 23 | `mock` 필드는 False. 수취인은 `0x`와 40자리 hex. 바인드는 127.0.0.1 | `networks.py` 30행 `mock=False`. 픽스처 수취인 길이. `_http.py` 38행 | `mock=False`. 수취인 문자 수 42(`0x`+40). 바인드 호스트 검사 `127.0.0.1` | 일치 |
| 상태 | 24 | `index.html` 네트워크 문구 `mock:test`. 시험 함수 5개 | `rg -n "mock:test" web/x402view/index.html`; `pytest --collect-only web/x402view/tests` | index.html 23·29행에 `mock:test`. 수집 5 | 함수 목록은 일치. 명령 3의 건수는 아래 35행 |
| 상태 | 25 | 장면 표 8행. 접두사 `ef43fa5b`, `9bafb381` | 대본의 데이터 행 개수와 `rg` | 데이터 행 8. 두 접두사 있음 | 일치. 바이트는 41행 |
| 상태 | 33 | 명령 1 종료 0, 진행 줄 `.......s........................ [100%]` | `cd gateway && python -m pytest tests/x402/test_properties.py tests/test_x402_binding.py tests/test_x402_b3_variants.py -q -n 4 --junitxml=/tmp/q648-run/status-junit.xml` | 종료 0. 진행 줄 `.....s.......................... [100%]`. junit `tests=32 failures=0 errors=0 skipped=1` | 불일치. 점의 순서는 `-n 4` 완료 순서라 재실행마다 달라진다. 출력 칸을 시험 32, 통과 31, 건너뜀 1, 실패 0, 오류 0으로 고쳤다. |
| 상태 | 34 | junit `tests=32 passed=31 skipped=1 failures=0 errors=0`. 건너뜀은 `test_properties.py:138`, `No module named 'x402'` | 같은 junit XML | `tests=32 skipped=1 failures=0 errors=0`. 건너뛴 시험 `test_x402_p1_header_names_match_the_installed_package`, 메시지 `could not import 'x402': No module named 'x402'`. `pytest.importorskip("x402")`는 138행 | 일치. junit 경로를 `/tmp/q648-run/status-junit.xml`로 고쳤다. |
| 상태 | 35 | `3 passed in 3.87s` | `PYTHONPATH=gateway:. python -m pytest web/x402view/tests -q -n 4` | 종료 0. `5 passed in 3.95s` | 불일치. `5 passed in 3.95s`로 고쳤다. |
| 상태 | 36–38 | 세 줄 `B3-x402`, `B3-x402-v1`, `B3-x402-sepolia` 감사 루트 일치. 종료 0 | `python scripts/ci_scenario_roots.py B3-x402 B3-x402-v1 B3-x402-sepolia` | 표준 출력 세 줄이 주장과 같다. 표준 오류 비어 있음. 종료 0 | 일치 |
| 상태 | 39 | `--port 0`, 네트워크 `base-mainnet`, 종료 2, 표준 오류 한 줄, 표준 출력 없음 | `--port 19071`과 `--port 0`. 기록 `/tmp/q648-run/q648-x402-mainnet.json` | 둘 다 종료 2. 표준 출력 비어 있음. 표준 오류 `실행 기록의 네트워크는 mock:test 또는 eip155:84532여야 한다.` | 일치. 기록 경로를 이번 실행 파일로 고쳤다. 19071은 바인드 전에 종료 |
| 상태 | 40 | 수취인 `0x519d…9550`, 종료 2, 표준 오류가 오류 문장 한 줄 | `--port 19072`와 `--port 0`. 기록 `/tmp/q648-run/q648-x402-sepolia-payee.json` | 둘 다 종료 2. 표준 출력 비어 있음. 표준 오류 두 줄: usage 줄, `server.py: error: 실행 기록, 포트 또는 루프백 바인딩을 확인한다.` | 불일치. 표준 오류에 usage 줄을 포함하도록 고쳤다. 19072는 바인드 전에 종료 |
| 상태 | 41 | `rows=8 ef43fa5b=True 9bafb381=True bytes=5302` | `wc -c handoff/memory-split/x402-demo-script.md`와 데이터 행·접두사 검색 | `rows=8`, 두 접두사 참, `bytes=5260` | 불일치. 바이트를 5260으로 고쳤다. |
| 상태 | 49 | 판매 서버와 퍼실리테이터는 127.0.0.1. 체인 ID 84532 | `rg -n "127.0.0.1" gateway/gateway/x402/_http.py`; `networks.py` 25행 | `_http.py` 1·38행이 127.0.0.1만 받는다. caip2 `eip155:84532` | 일치 |
| 상태 | 51 | `require_loopback_url` 호스트는 127.0.0.1, localhost, ::1 | `nl -ba gateway/gateway/x402/_http.py` 12행 | `_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})` | 일치 |
| 축소 | 5 | 기준 `integration/r21` `6282a03`, wt-r21 HEAD `78710164`, 확인 위치 `wt-q616` | 작업 시작 `rev-parse` | 현재 기준은 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`. 확인 위치는 `wt-q648` | 불일치. 기준 SHA와 확인 위치를 고쳤다. `6282a03`이 `78710164`의 조상인 사실은 남겼다. |
| 축소 | 5 | 두 커밋 사이 병합은 q605~q610. x402 차이는 시험 이름과 README 한 행 | `git log --merges --oneline 6282a03..78710164`; `git diff --stat 6282a03 78710164 -- web/x402view` | 병합은 q605, q607, q608, q609, q610이다. q606 병합 `506680e`는 `a446cfd`에 있고 `78710164`보다 뒤다. x402 차이는 `web/x402view/tests/test_view.py` 4줄, `web/x402view/README.md` 2줄 | 불일치. 병합 목록을 다섯 개로 고쳤다. 파일 차이는 일치 |
| 축소 | 9–12 | `PAYMENT_RUNS` 세 옵션 | `nl -ba scripts/ci_scenario_roots.py` 29~34행 | `B3` `--payment mock`. `B3-x402` `--payment x402`. v1은 `--x402-version 1 --x402-network eip155:84532`. sepolia는 `--x402-version 2 --x402-network eip155:84532` | 일치 |
| 축소 | 13 | B3·B3-x402 접두 `ef43fa5b`, v1·sepolia 접두 `9bafb381` | 핀 JSON | 전체 해시는 상태 7행과 같다 | 일치 |
| 축소 | 14 | `RUN_NAMES` 13개. 인자 없으면 각 런 두 번, 26회 | `python scripts/ci_scenario_roots.py --help`; 소스 101·102행 | 도움말 2행에 런 13개. 루프는 시도 2회. 13×2=26 | 일치. 전체 13런 실행은 이번 표의 명령에 없어 돌리지 않았다. |
| 축소 | 14 | 핀에만 있는 키는 `실행 목록에 없는 핀`. 실행에만 있는 런은 `감사 루트 불일치` | `nl -ba scripts/ci_scenario_roots.py` 95~118행 | 97행 `실행 목록에 없는 핀`. 115행 `감사 루트 불일치`. 핀이 없으면 `pins.get`이 None이라 불일치 분기 | 일치 |
| 축소 | 15 | `roots` 단계는 `ci_scenario_roots.py M9`만 실행 | `nl -ba scripts/ci_gate.sh` 201행 | `"$py" "$root/scripts/ci_scenario_roots.py" M9` | 일치 |
| 축소 | 15 | LIVE-P420은 `B3-x402-v1`, `B3-x402-sepolia`, `M8-kakao` (3런, 6회) | `nl -ba gateway/tests/test_scenario_roots.py` 33행. 축소 명령 1의 pytest에 이 시험이 포함 | 33행 인자가 그 세 이름. pytest 종료 0 | 일치 |
| 축소 | 16 | `expected_tree` 현재 `5caaf0fbdfdee308ad5273b15276baf4506736f6` | `git rev-parse HEAD:gateway`; `rg expected_tree .github/workflows/live-p23.yml` | 둘 다 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9` | 불일치. 해시를 `91bdd6f3…`로 고쳤다. |
| 축소 | 17 | `docs/freeze-checklist.md` 9행이 `12개 실행 항목`. 도움말 런은 13개 | `nl -ba docs/freeze-checklist.md` 9행과 22행; `python scripts/ci_scenario_roots.py --help` | 9행은 `FREEZE_LOG=$(mktemp -d)`. `12개 실행 항목`은 22행, 순서 열 값 9. 도움말 런 13개 | 불일치. 9행을 22행(순서 9)으로 고쳤다. 12와 13의 차이는 남는다. |
| 축소 | 23 | 명령 1 junit `tests=35 failures=0 errors=0 skipped=1` | `cd gateway && python -m pytest` 다섯 파일 `-q -n 4 --junitxml=/tmp/q648-run/reduction-junit.xml` | 종료 0. junit `tests=35 failures=0 errors=0 skipped=1`. 건너뜀은 상태 34행과 같은 시험 | 일치. junit 경로를 `/tmp/q648-run/reduction-junit.xml`로 고쳤다. |
| 축소 | 24 | `3 passed in 3.52s` | 상태 35행과 같은 pytest | `5 passed in 3.95s`, 종료 0 | 불일치. `5 passed in 3.95s`로 고쳤다. |
| 축소 | 25 | B3, B3-x402, B3-x402-v1, B3-x402-sepolia 모두 감사 루트 일치, 종료 0 | `python scripts/ci_scenario_roots.py B3 B3-x402 B3-x402-v1 B3-x402-sepolia` | 표준 출력 네 줄이 주장과 같다. 표준 오류 비어 있음. 종료 0 | 일치 |
| 축소 | 26 | `--help` 2행의 런 이름 13개 | `python scripts/ci_scenario_roots.py --help` | 1행 `Usage: python scripts/ci_scenario_roots.py [런 이름 ...]`. 2행이 주장의 런 목록 | 일치 |
| 축소 | 35 | 확인 명령 1·2가 38건, 건너뜀 1건 포함 | 명령 1 수집 35, 명령 2 수집 5 | 35+5=40. 건너뜀 1건은 명령 1 안에 있다 | 불일치. 40건으로 고쳤다. |
| 축소 | 36 | 전체 13런(26회), LIVE-P420 3런(6회), roots는 M9 1런 | 14·15행과 같은 소스 | 13, 26, 3, 6, M9 1런이 소스와 같다 | 일치 |
| 축소 | 37 | B3 터미널 65초, x402 화면은 그 65초에 포함, 감사 루트 35초, 편집안 본편 60초·부록 5초 | `recording-order-r22-final.md` 25·26·27·119행 | 25행 예상 초 65. 26행 `B3 행 65초에 포함`. 27행 35. 119행 본편 60, 부록 5 | 일치 |
| 축소 | 37, 47, 52 | 대본 v1 장면이 6~8행 | `nl -ba handoff/memory-split/x402-demo-script.md` 6~16행 | 6행은 빈 줄, 7행은 표 머리, 8행은 구분선. 순서 6·7·8은 파일 14~16행 | 불일치. 14~16행(순서 6~8)으로 고쳤다. |
| 축소 | 39 | 유지 시험 6건 = P906~P909 4건, LIVE-P420 1건, X402-P3 v1 1건 | `pytest --collect-only`의 함수 이름 | `test_p906`~`test_p909` 4개, `test_live_p420_scenario_variant_roots_match_twice` 1개, `test_x402_p3_v1_flow` 1개 | 일치 |
| 축소 | 47 | `README.md` 55·61·63행 | `nl -ba README.md` 55행, 61~63행, 68행, 70행 | 55행은 M7. v1 행은 62행, 감사 루트 대조 행은 68행, 기본 조합 문장은 70행 | 불일치. 62·68·70행으로 고쳤다. |
| 축소 | 47 | `mesh/README.md` 181행 | `nl -ba mesh/README.md` 181~182행 | 181행은 빈 줄. x402 세 런 문장은 182행 | 불일치. 182행으로 고쳤다. |
| 축소 | 47 | `proposal/03_scenario_matrix.md` 80행 `13개`, 95·96행 | `nl -ba proposal/03_scenario_matrix.md` 80행과 95~96행 | 80행 `확장 런 13개`. 95행 B3-x402-v1. 96행 B3-x402-sepolia와 `eip155:84532` | 일치 |
| 축소 | 47 | `docs/glossary.md` 336행 | `nl -ba docs/glossary.md` 336행 | 테스트넷 이름 `eip155:84532`, `mock:test` | 일치 |
| 축소 | 47 | 시나리오 설명 10~13행 | `nl -ba gateway/scripts/scenario_b3_copurchase.py` 10~13행 | 버전 1·2, 네트워크 두 이름, 루프백, v1은 `eip155:84532`만 | 일치 |
| 축소 | 47 | `media/explainer/script-v2.md` 51행, `subtitles-v2.srt` 47행 | 해당 줄 | 51행과 47행에 v1과 `eip155:84532`, 기본 v2·`mock:test` | 일치 |
| 축소 | 47 | `networks.py` 25·26행 `eip155:84532`, `base-sepolia` | `nl -ba gateway/gateway/x402/networks.py` 25~26행 | 25행 caip2, 26행 `base-sepolia` | 일치 |
| 축소 | 47 | `gateway/gateway/x402/README.md` 54행 | `nl -ba gateway/gateway/x402/README.md` 54행 | Base Sepolia, `eip155:84532`, `base-sepolia` | 일치 |
| 축소 | 47 | `test_scenario_roots.py` 26행 기대 집합, 33행 런 인자 | `nl -ba gateway/tests/test_scenario_roots.py` 26행과 33행 | 26행에 B3-x402-v1, B3-x402-sepolia. 33행 세 런 | 일치 |
| 축소 | 50 | `test_x402_binding.py` 175·177·180행 `eip155:84532` | `nl -ba gateway/tests/test_x402_binding.py` 175행, 177행, 180행 | 세 줄 모두 `eip155:84532` | 일치 |
| 축소 | 48–50, 73–81, 83 | 삭제 핀 2, 런 13→11, LIVE-P420 3→1, 속성 정의 5와 9, 시험 함수 6과 10, 작업 0·9·12·3 | 속성 정의 행과 시험 함수 개수, 표의 번호 목록 | P906~P909·LIVE-P420이 5행. 거기에 X402-P1·X402-P3·X402-P5·P902를 더하면 9행. 시험은 4+2=6, 추가 4개로 10. 작업 번호는 B1 9개, B2 추가 3개, C 3개, A 0개 | 일치 |
| 축소 | 51 | B2는 `/workspace/kakao-gateway/handoff/hr/mutlock2.sh`가 필요하고, 작업 사본 안에는 없다 | `test -e` 두 경로. `git ls-files handoff/hr` | 저장소 밖 파일 있음. 작업 사본 경로 없음. `git ls-files handoff/hr` 비어 있음. 스크립트 본문은 읽지 않음 | 일치 |
| 축소 | 60, 65, 66 | 녹화 25·26행 삭제, 27행에서 x402 루트 삭제. 본편 300−60=240. 부록 55−5=50. 장면 11은 03:06.58–03:24.79. 작업 3건 | `recording-order-r22-final.md` 25~27, 114~123행 | 25·26·27행이 그 장면. 123행 합 65+45+35+30+30+60+35=300, 부록 15+10+10+5+10+5=55. 27행에 장면 11 시각. 작업 (1)(2)(3) | 일치 |
| 축소 | 65 | 본편 합의 45초 | 편집안 115행 | A1 본편 45초 | 일치 |

표의 명령·건수·루트·포트 행은 56행이다. 판정 없는 행은 없다. 문서를 고친 행은 상태 3·17·29·33·34·35·39·40·41행과 축소 5·16·17·23·24·35·37·47·52행이다.

## 요구 시험

| 대상 | 명령 | 결과 |
| --- | --- | --- |
| `web/x402view/tests` | `PYTHONPATH=gateway:. python -m pytest web/x402view/tests -q -n 4` | 종료 0. `5 passed in 3.95s` |
| mesh의 x402 관련 시험 | `rg -l x402 mesh/tests` | 일치하는 파일 0. pytest 대상이 없다 |
| `gateway/tests/test_x402_sheets_refs.py` | 문서 수정 뒤 `python -m pytest gateway/tests/test_x402_sheets_refs.py -q -n 4` | 종료 0. junit `tests=2 failures=0 errors=0 skipped=0`, 1.079초 |
| `gateway/tests/test_docs_property_ids_defined.py` `gateway/tests/test_design_docs_property_refs.py` | `python -m pytest … -q -n 4` | 종료 0. 진행 점 117개 |
| `scripts/ci_gate.sh --only pytest` | `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q648-run/ci-final scripts/ci_gate.sh --only pytest` | 종료 1. `1593 passed, 1 failed, 1 skipped`, 68.80초. 실패는 `tests/test_scripts_help.py::test_live_p504_scripts_help`. `scripts/freeze_check.sh --help`가 `사용법:`을 출력하고 시험은 `\busage\b`를 찾는다. 이 실패는 측정 커밋에 있던 것이다. 시험 기대값과 스크립트는 고치지 않았다. |

제품 코드 `gateway/gateway`의 변경은 0건이다. `handoff/hr/mutlock2.sh` 변이 검사는 필요 없다. M1 18단계 감사 루트, 공식 S1~S3 핀, `scripts/scenario_roots.json`, 기존 시험 기대값은 고치지 않았다. B3 네 런의 감사 루트는 핀과 같았다.

## 두 문서에 없는 12/6 사실

- 선택지 B 뒤에 대본에 남는 장면은 순서 1~5이다. 승인 전, 402 상태 줄, 결제 요약, 감사 루트, 녹화 화면이다. 순서 6~8이 빠진다.
- 선택지 C 뒤에 5분 편집안의 본편에 남는 장면은 M1 65초, A1 45초, A2 35초, A4 30초, B4 30초, 감사 루트 대조 35초이다. 합은 240초이다. 부록에 남는 숫자 초는 M1 15, A1 10, A2 10, A4 5, B4 10이고 합은 50초이다. M9-0~M9-8은 편집 초 기록 없음으로 남는다. 빈 60초의 재배정은 순서표에 없다.
- 이번 실행의 소요이다. x402view pytest는 3.95초이다. 축소 범위 pytest 35건은 상태 pytest 종료 시각 08:20:54부터 08:21:12까지다. 루트 3런은 08:21:20, 루트 4런은 08:21:30에 출력이 닫혔다. 문서 수정 뒤 `ci_gate.sh --only pytest`는 68.80초이고 종료 코드는 1이다.
- 되돌림은 문서만인 이번 커밋이면 `git revert` 한 번이다. 선택지 B1을 적용한 뒤의 되돌림은 핀 두 키와 `PAYMENT_RUNS` 두 줄을 삭제한 커밋을 `git revert`한다. `gateway/`가 바뀌었으면 `expected_tree`를 그 커밋의 `git rev-parse HEAD:gateway`로 되돌린다. 현재 값은 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9`이다. B2는 여기에 `gateway/gateway` 되돌림과 `mutlock2.sh`가 더해진다. 선택지 C의 되돌림은 녹화 순서표 커밋의 `git revert`이다. 장면 11(03:06.58–03:24.79)을 이미 다시 찍었다면 순서표와 함께 그 녹화 파일을 이전 판정 문장으로 되돌린다.
