보안 감사 대상

- `scripts/ui_a11y_check.py`에서 정적 판정 기준과 Chromium의 실제 Tab 입력을 본다.
- `gateway/tests/test_ui_a11y_check.py`, `security/properties.md`에서 LIVE-P655의 검출 및 출력 재현성을 본다.
- `handoff/ui-a11y-report.md`와 이 보고서에서 재현 명령과 변경 이력을 본다.

작업 시작 당시 integration/r21 및 wt-r21 HEAD는 `711246797726f0bf910ad8354354ee2b4148900d`이다.

## 실행 결과

| 실행 | 결과 |
| --- | --- |
| `python -m pytest gateway/tests/test_ui_a11y_check.py -q` | 8건 통과 |
| `python -m pytest gateway/tests/test_ui_a11y_check.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 125건 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` | 1795건 통과, 1건 건너뜀, 34건 기존 xfail, 종료 0 |
| `DEMO_MODE=1 python -m pytest gateway/tests/test_demo_bundle.py::test_m1_recording_roots_repeat gateway/tests/live/test_official_roots.py -q -n 4` | M1 루트 재현 및 공식 S1~S3 핀 시험 4건 통과 |
| `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` | 시드 42 실제 모듈 두 실행의 JSON 일치 |
| `python scripts/harness_browser_smoke.py` | 감사 55행, 교차 연결 17, 체인 `ok` |
| `python scripts/harness_browser_smoke.py --keyboard` | 기존 스모크의 ‘실행’ 버튼 Tab 탐색 실패. 시작 기준과 비교해 해당 스모크와 제품 소스의 차이가 없다. |
| `python scripts/ui_a11y_check.py` 및 `--browser` | 채팅 제목 순서 위반 1건으로 각각 종료 1. 390·768·1440px와 두 테마를 조합한 18개 실행에서 문서 가로 이동 0px. |
| `git diff --check 7112467` | 통과 |

시험 명령의 `python`은 `/home/box/gate-venv-t/bin/python`을 사용했다. 상세 요소, 재현, 수정 제안과 OMP·ChatGPT 레퍼런스 비교는 [세 화면 점검 보고서](ui-a11y-report.md)에 있다. 정적 시험은 위반 검출과 출력 재현성을 검증한다. 하네스 스모크 실패를 재현하는 새 시험과 xfail 표시는 추가하지 않았다.

제품 코드 변경이 없어 변이 검사 필요 없음으로 판단했다. `ci_gate.sh`는 pytest 단계만 실행했다. 기존 LIVE 속성 기대값, 핀, 서버 응답과 보안 판정에 해당하는 변경은 없다.

## 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `005beffb2c1449b7146e0c5ecebe056681c21560` |
| 정적 검사 | `7e445769135421088e3169a9c786957fd81b1bee` |
| Chromium 선택 모드 | `0e8bfa2df69bb53f1b95d5ddb7ad84275594b98e` |
| LIVE-P655와 시험 | `88d22ed13d37c728ff4527e5473e5014cd3b0aef` |
| 측정용 새 탭과 초기 포커스 | `492c36fe060366c7f05549097b4c608275b72f62` |
| 문서 루트 클래스 대비 | `26442d0dbd0d740170f8a69fd41e610240547b8f` |
| 테마 선택자 수정 | `2d0c33ed30022c8e1aeb36d8552de2e1845854b3` |
| 점검 결과 및 레퍼런스 대조 | `a3a531e6e6b81bc3ae1a1719ed0796301ca36b56` |
