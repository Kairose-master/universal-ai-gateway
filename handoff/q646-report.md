보안 감사 대상

## 변경 파일

- `handoff/q646-report.md`
- `handoff/rehearsal-rerun-1204.md`
- `handoff/memory-split/rehearsal-m3-m8.md`
- `handoff/memory-split/rehearsal-recording-day.md`
- `handoff/memory-split/rehearsal-freeze-dryrun.md`

`handoff/memory-split/rehearsal-s1-s3.md`, `rehearsal-m9-x402.md`, `rehearsal-builder-endpoints.md`는 이번 출력과 문서의 기대가 같아 줄을 고치지 않았다. 제품 코드, `security/properties.md`, 시험 기대값, `.github/workflows/live-p23.yml`은 이 커밋에 없다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `7a08aa94b8f88f976ec0d2ae660dfe798beabb82`이다. 이 커밋은 그때의 `integration/r21` HEAD이고 `feat/r21-multihost`와 같다. `72748be`의 후손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q646`, 브랜치는 `q646-rehearsal-docs-rerun`이다. 보고서 작성 시점의 같은 명령은 `1f60570a0a66358574c676266141682126a4c776`이다. 그 커밋은 시작 SHA의 후손이고, 이 작업 사본은 시작 SHA에 남아 있다. push하지 않았다. 동결일은 2026-12-09이다.

감사자가 볼 지점은 다음이다.

- 재실행 표 `handoff/rehearsal-rerun-1204.md`는 106행이다. 앞 100행은 여섯 문서의 명령 표이고 뒤 6행은 동결 문서의 `git`/`ls` 확인이다. 판정은 일치 77, 포트 치환 후 일치 18, 수정 10, 실행 불가 1이다.
- 공식 S1~S3 q94 핀은 세 번과 `scripts/ci_audit_roots.py`에서 그대로다. S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` auto 7 held 1, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` auto 2 held 0, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` auto 1 held 2. `ci_gate.sh --only roots`는 `3/3 match`이다.
- M1 18단계 루트는 private-A `084e23a8`, gateway `38b467e1`, shared `b9f0cec9`, private-B `2e6bdeba`이다. 같은 시드 42의 `cmp` 두 번은 stdout `same`이다. 이 핀과 기존 시험 기대값은 이 커밋에서 바꾸지 않았다.
- P23 워크플로 핀은 고치지 않았다. `git rev-parse HEAD:gateway`와 `.github/workflows/live-p23.yml`의 `expected_tree`는 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9`이고 `ci_gate.sh --only p23`는 PASS이다. 동결 문서의 이전 해시 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`는 이번 트리와 다르다. 점검표의 이력 해시 `7c3166131f6b5b6043075a6f5cf0b16b59702662`와 final4 이전 기록의 `7a42755f` 줄은 그대로 두었다.
- `scripts/ci_gate.sh --only pytest`는 종료 코드 1이다. 요약은 `1593 passed, 1 failed, 1 skipped, 0 errors`, OVERALL FAIL, 로그 `/tmp/tmp.6Ak9DL9SqO`이다. pytest 로그는 `1 failed, 1593 passed, 1 skipped, 29 xfailed in 78.83s`이다. 실패는 `tests/test_scripts_help.py::test_live_p504_scripts_help`이다. `scripts/freeze_check.sh --help`의 한국어 `사용법`이 그 시험의 `\busage\b`와 맞지 않는다. 시험과 스크립트는 고치지 않았다.
- `cd gateway`가 있는 명령은 상대 `PYTHONPATH=gateway:.`에서 `gateway/gateway/types.py`가 표준 라이브러리 `types`를 가려 site 초기화가 실패했다. 그 1차 종료 코드는 1이다. 표의 종료 코드와 루트는 절대 `PYTHONPATH=/workspace/kakao-gateway/wt-q646/gateway:/workspace/kakao-gateway/wt-q646` 재실행 값이다.
- 서버는 19066, 19067, 19068, 19065, 19071에 붙였고 띄운 PID만 SIGTERM으로 끝냈다. 문서의 8765, 8766, 8767, 8768, 8771은 그대로 두었다. 판정은 포트 치환 후 일치이다.
- `scripts/final4.sh`는 timeout 120으로 종료 코드 124이다. stdout은 `2026-12-04 08:34:49 start HEAD=534554d tree=91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9 R=/tmp/q646-final4b`이다. 이전 기록 `DONE OVERALL=PASS` 블록은 남기고 이전 기록이라고 적었다.
- `FREEZE_BASE` `a7c24fa4e024c438f91a59334acb2e8505cf83e5`와 HEAD 사이의 `gateway/gateway` 경로는 `gateway/gateway/demo.py`이다. 이 브랜치 커밋의 그 경로 차이는 비어 있다. `ls handoff/hr/mutlock2.sh` 종료 코드는 2이다. `git ls-files handoff/hr`는 비어 있다. 변이 검사는 실행하지 않았다. 제품 코드 `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh`가 필요하지 않다.
- 속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`에 정의 행을 추가하지 않았다. 시나리오 확인은 시드 42를 두 번 돌려 같은 감사 루트가 나오는 기존 `cmp`이다.
- `/workspace/kakao-gateway-secrets`는 읽지 않았다. Docker가 필요한 명령은 여섯 문서에 없다.

## 고친 줄

`rehearsal-m3-m8.md` 37, 38, 39, 42, 43행. `ci_scenario_roots.py` stdout에 M9, M8-kakao, M9-2owner, B3-x402-v1, B3-x402-sepolia를 더했다. 13줄이 모두 `감사 루트 일치`이다.

`rehearsal-recording-day.md` 43행. B3 402 로그의 임시 포트를 38091에서 37907로 바꿨다.

`rehearsal-freeze-dryrun.md` 18, 22, 28, 29, 32, 43, 47, 50, 51, 71, 82, 99, 100, 103, 105, 136, 138, 142, 146, 148, 152, 156, 160행.

- 18행은 속성 ID 건너뜀 구간이다. LIVE-P 29개, P 5개, 합 34개이다.
- 22행은 제품 경로 `gateway/gateway/demo.py`이다.
- 28행은 pytest 종료 코드 1, 경과 78.830, 로그 `/tmp/tmp.6Ak9DL9SqO`이다.
- 29행은 final4 종료 코드 124이다.
- 32, 105, 148, 156행은 11행 종료 1과 12행 종료 124를 적는다.
- 43, 50, 51, 142행은 P23 해시 `91bdd6f3d59305c2e528836b1d45ffd9ae47f8d9`이다. 47행 로그 경로는 `/tmp/tmp.qaeOvhaVGx/p23.log`이다.
- 71, 82행은 시나리오 루트 13줄과 `M9-2owner`이다.
- 99, 100, 103, 146행은 pytest `1593 passed, 1 failed`와 실패 시험 이름이다.
- 136, 138행은 건너뜀 구간 서술이다.
- 152행은 `demo.py` 출력과 변이 검사 생략이다.
- 160행은 `git rev-list --count HEAD` 673이다.

6행·8행·10행 표의 `Logs:` 한 줄과 4행 `4 passed in 1.06s`, 7행 `2 passed in 4.45s`는 임시 경로와 경과만 달라 그대로 두었다. 이번 경과는 4행 `4 passed in 1.05s`, 7행 `2 passed in 4.55s`이고 건수는 같다. 8행 이번 로그는 `/tmp/tmp.XYyn9kPaFw`, 10행 이번 로그는 `/tmp/tmp.iackmcRiLi`이다.

## 시험

`PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_doc_commands_dryrun.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`의 종료 코드는 0이다.

`scripts/ci_gate.sh --only pytest`의 종료 코드는 1이다. 내용은 위 감사 지점과 같다.

## 커밋

보고서 초안은 `534554d54c101a10c4e0ec52dd8410a6a1e13903`이다. 재실행 표와 리허설 수정은 `ef722f965ebe7461cf62b657e1365014ee53ccdf`이다. 그 SHA를 보고서에 적은 커밋은 `e08ff3fec6b5c61596c8728056ab5ab41f3fb41b`이다.
