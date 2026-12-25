보안 감사 대상

## 변경 파일

- `proposal/00_toc.md` (커밋 `24b80bc`)
- `proposal/02_impl_status.md` (커밋 `24b80bc`)
- `handoff/proposal-marks-rest.md` (커밋 `fc30331`)
- `handoff/q639-report.md` (초안 `d7f9e39`, 이 보고서 커밋)

`proposal/01_problem.md`와 `proposal/03_scenario_matrix.md`는 전수 표의 대상이다. 두 파일의 문장은 그대로다.

## 감사자가 볼 지점

- (가)로 표시를 지운 줄은 6줄, 표시는 7개다. 문장의 주장은 그대로 두고, 지운 표시 자리에 근거 경로와 확인 명령을 붙였다.
- `proposal/00_toc.md` 122행. `(운영 환경에서 확인)` 1개를 지웠다. 근거는 `gateway/gateway/crypto.py`, `gateway/scripts/resign_fixtures.py`, `gateway/tests/test_c1_properties.py`다. 같은 줄의 `(제출 시 외부 근거 필요)`(12/4 최종 고정)는 그대로다.
- `proposal/02_impl_status.md` 157행. 배포 전제 칸의 `(운영 환경에서 확인)` 1개만 지웠다. 근거는 `plan.md`, `gateway/docs/deployment.md`다. 같은 줄의 `(운영 환경에서 확인)` 2개와 `[근거 필요]`는 그대로다.
- 같은 파일 226행. Solidity codegen·devnode·테스트넷 문장의 `(운영 환경에서 확인)`을 지웠다. 근거는 `plan.md`다. `[근거 필요]`는 그대로다.
- 같은 파일 227행. `bf-ir`와 별개라는 문장의 `(운영 환경에서 확인)`을 지웠다. 근거는 `plan.md`다. `[근거 필요]`는 그대로다.
- 같은 파일 228행. Besu/Solidity 앵커·macOS 콘솔 문장의 `(운영 환경에서 확인)`을 지웠다. 근거는 `plan.md`다. `[근거 필요]`는 그대로다.
- 같은 파일 240행. `(운영 환경에서 확인)` 2개를 지웠다. 근거는 `gateway/gateway/connectors.py`, `gateway/gateway/demo.py`, `plan.md`다. `[근거 필요]`는 그대로다.
- `handoff/proposal-marks-rest.md`는 표시가 있는 줄 170행이고, 모든 행에 판정이 있다. 순서 1–28은 `handoff/proposal-marks-priority.md`의 행이고, 줄 번호는 이 작업 사본의 현재 번호다. 문장 요약은 표시를 고치기 전의 줄이다.
- 제품 코드, 시험, `security/properties.md`는 바꾸지 않았다. 속성 ID는 (속성 ID 없음). M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 그대로다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `f10a87364a1d8675483d64fc48c9004e0a211f36`. 같은 시각의 `integration/r21`과 `feat/r21-multihost`도 이 SHA다. `72748be`는 이 SHA의 조상이다. 동결일은 2026-12-09다.
- 이 브랜치 `q639-proposal-marks-rest`의 기준 커밋은 `f10a87364a1d8675483d64fc48c9004e0a211f36`다. push하지 않았다.

## 집계 전후

`python3 scripts/proposal_marks.py --json` 결과다. 열 순서는 제출 시 외부, 운영 환경, 기록 시점, 근거 필요다.

| 파일 | 전 | 후 |
| --- | --- | --- |
| README.md | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| proposal/00_toc.md | 34 / 14 / 2 / 13 | 34 / 13 / 2 / 13 |
| proposal/01_problem.md | 34 / 1 / 0 / 33 | 34 / 1 / 0 / 33 |
| proposal/02_impl_status.md | 15 / 32 / 55 / 61 | 15 / 26 / 55 / 61 |
| proposal/03_scenario_matrix.md | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 |

표시가 있는 줄은 전후 모두 00_toc 40, 01_problem 29, 02_impl_status 100, 03_scenario_matrix 1, 합계 170이다. 줄어든 것은 `(운영 환경에서 확인)` 7개다. 00_toc 1개, 02_impl_status 6개다.

판정 줄 수는 (가) 6, (나) 41, (다) 135다. 한 줄에 판정이 둘이면 양쪽 집계에 들어간다. (나)는 날짜가 있는 `(기록 시점 값, YYYY-MM-DD)`라 그대로 두었다. (다)는 공식 양식·배점·공고, 사용자 조사, 인용 원문, 빌더 기동 값, 참고 클론, 도입 실행 기록처럼 저장소 밖 자료가 필요한 표시다. `proposal/01_problem.md` 6행과 86행의 `` `[근거 필요]` ``는 표시 방법의 이름이라 그대로 두었다.

(가) 확인 명령은 저장소 루트에서 실행했고 종료 코드는 0이다. 122행은 `test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign`도 실행했고 종료 코드는 0이다. (다) 가운데 `rg -q` 두 종류는 종료 코드 1이다. `gateway/fixtures/ir/` 세 파일에 `propose`가 없고, `gateway/tests/test_demo_run.py`에 `OAuth 만료`가 없다. 그 1은 기록이 없다는 확인이다.

## 시험

저장소 루트에서 실행했다. 종료 코드는 0이다. 125개 통과.

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_design_docs_property_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_proposal_base_commit.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_proposal_toc_links.py -q -n 4`

수집 수는 23, 1, 94, 1, 1, 5다. `test_proposal_toc_links.py`는 목차 링크 확인용으로 함께 돌렸다.

- 새 시험은 두지 않았다. 같은 시드 재현은 기존 `gateway/tests/test_demo_run.py`의 `test_ten_runs_identical`과 `gateway/tests/test_doc_roots_are_pinned.py`의 M1 재실행이다.
- 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다. `gateway/gateway` 제품 코드를 바꾸지 않았다.
- `scripts/ci_gate.sh --only pytest` 전체는 실행하지 않았다. 변경은 기획서 문장과 표시 표이고, 기획서의 해시와 속성 ID를 읽는 시험은 위에서 통과했다.

## 커밋

브랜치는 `q639-proposal-marks-rest`다. push하지 않았다.

- `d7f9e39` 보고서 초안
- `24b80bc` 기획서에서 로컬 근거가 닫는 운영 표시 7개를 지운다
- `fc30331` 기획서 남은 근거 표시 전수 표를 둔다
- 보고서 커밋: `05d0c76dc16406a7f0fafe27c4c8798044a9612c`
