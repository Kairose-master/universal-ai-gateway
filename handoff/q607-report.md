보안 감사 대상

# q607 보고서: proposal/00_toc.md·03_scenario_matrix.md 근거 표시 정리

## 변경 파일

- `proposal/00_toc.md` (커밋 `1f36f51`)
- `proposal/03_scenario_matrix.md` (커밋 `1f36f51`)
- `handoff/q607-report.md` (초안 `869acc7`, 이 보고서 커밋)

## 감사자가 볼 지점

- `proposal/00_toc.md` 121행에서 `(기록 시점 값, 2026-12-01)`을 지웠다. 그 자리에 `gateway/docs/evidence/docker-check.log`의 첫 줄 기록 시각 `2026-12-01T11:07:23Z`와 커밋 `bb5a42f`를 적었다. 날짜 정보는 로그 기록 시각으로 남는다.
- 나머지 표시 12개는 지우지 않았다. 문장에 확인 명령과 근거 경로만 더했다. 표시가 가리키는 내용(빌더 환경, 비공개 저장소, 제출 범위 확정)은 이 저장소의 파일로 확인할 수 없다.
- 제품 코드, 시험, `security/properties.md`는 바꾸지 않았다. 속성 ID를 새로 쓰지 않았다. 감사 루트, S1~S3 핀, 기존 시험 기대값은 그대로다.
- `proposal/01_problem.md`, `proposal/02_impl_status.md`는 건드리지 않았다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = `18bf70bc26e07624a5915b2942e4fc91f40e3593`. 작업 시작 때 `integration/r21`도 같은 SHA였고 `18bf70b`는 `feat/r21-multihost` 기준과 같다.
- 근거 표 `handoff/proposal-marks-priority.md`는 `integration/r21`에 없다. `q600-proposal-marks-report` 브랜치 커밋 `6b62689`의 파일을 `wt-q600`에서 읽었다. 이 브랜치에는 그 파일을 가져오지 않았다.
- 표에 적힌 위치의 행 번호(00_toc 51·73·121·133, 03 76)는 기준 트리에서도 같았다.

## 행별 처리 결과

| 순서 | 위치 | 표시 | 근거 확인 | 처리 |
| ---: | --- | --- | --- | --- |
| 1 | 03_scenario_matrix.md:76 | [근거 필요] | `test_live_review.py::test_live_p30_propose_installs_no_machine` 통과. 시험 본문이 propose 뒤 미설치, 미서명 load의 `reason_code != "ok"`와 미설치를 검사한다. 앞 문장은 맞다. | 앞 문장 끝에 확인 명령 이름을 적었다. `[근거 필요]`는 뒤 문장 "최종 제출본의 범용 흐름은 빌더 환경에서 연결 범위를 확인해야 한다"에 붙어 있다. 빌더 환경 기록이 저장소에 없어 표시를 남겼다. |
| 6 | 00_toc.md:51 | [근거 필요], (운영 환경에서 확인) | `gateway/adapters/mcp_tools.py` 있음. `test_live_owner_flow.py::test_live_p02_owner_views_follow_flow` 통과. 범용 흐름 문장은 맞다. | 첫 문장에 확인 명령 이름을 적었다. 두 표시는 빌더 가이드의 모델·클라이언트·엔드포인트·DB·컨테이너 조건을 가리킨다. q600 표의 외부 근거 절도 이 줄을 빌더 가이드가 필요한 줄로 분류한다. 표시를 남겼다. |
| 7 | 00_toc.md:133 | (운영 환경에서 확인) | 두 경로 `test -f` 통과. Kairose-LIVE가 비공개 저장소라는 기재는 `docs/README.md` 174행에 있다. 저장소가 비공개라 내용과 운영 범위는 확인하지 못했다. `docs/proposal-evidence-gaps.md` 88행도 이 문장을 외부 운영으로 분류한다. | 첫 문장에 `docs/README.md` 174행을, 둘째 문장에 확인 명령을 적었다. 표시를 남겼다. |
| 8 | 00_toc.md:73 | (운영 환경에서 확인), [근거 필요] | `plan.md` 18절("배포 전제는 인스턴스 1개와 SQLite 파일 1개다")과 `gateway/docs/deployment.md` 1.5절(프로세스 하나, SQLite 파일 하나, `GATEWAY_SQLITE_PATH`)이 문장과 같다. `docker-check.log`가 있고 S1·S2·S3 seed 42 `pass=True`가 있다. | 배포 전제 문장과 로컬 컨테이너 문장에 근거 경로와 확인 명령을 적었다. `(운영 환경에서 확인)`은 빌더 배포 인스턴스 설정 예정 문장에, `[근거 필요]`는 기준 커밋 최종 고정 문장에 붙어 있다. 둘 다 저장소 밖 기록이 필요해 남겼다. |
| 22 | 00_toc.md:121 | (기록 시점 값, 2026-12-01) | `docker-check.log` 있음. 첫 줄 `== docker_local_check 2026-12-01T11:07:23Z`, 둘째 줄 커밋 `bb5a42f16a734ec1c9b1605c0458058000d8513d`. 54~56행에 S1·S2·S3 `pass=True`와 `audit_root`가 있고 값은 03 표의 v3 루트와 같다. | 표시를 지우고 기록 시각, 커밋, 확인 명령을 적었다. 같은 줄의 `(기록 시점 값, 2026-12-04)`(Docker 데몬 재기동 안 함)는 이 표의 대상이 아니라 두었다. |

## 집계 전후

`python3 scripts/proposal_marks.py --json` 결과다.

| 파일 | 표시 | 전 | 후 |
| --- | --- | ---: | ---: |
| proposal/00_toc.md | (제출 시 외부 근거 필요) | 34 | 34 |
| proposal/00_toc.md | (운영 환경에서 확인) | 14 | 14 |
| proposal/00_toc.md | (기록 시점 값, 날짜) | 3 | 2 |
| proposal/00_toc.md | [근거 필요] | 13 | 13 |
| proposal/03_scenario_matrix.md | 네 종류 | 0/0/0/1 | 0/0/0/1 |

01_problem.md, 02_impl_status.md, README.md 값은 바뀌지 않았다.

## 시험

- `DEMO_MODE=1 /home/box/gate-venv-t/bin/python -m pytest gateway/tests/live/test_live_review.py::test_live_p30_propose_installs_no_machine gateway/tests/live/test_live_owner_flow.py::test_live_p02_owner_views_follow_flow -q -n 4`: 2 passed.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_design_docs_property_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_proposal_toc_links.py -n 4`: 123 passed. `test_proposal_toc_links.py`는 00_toc를 읽는 시험이라 함께 돌렸다.
- 새 시험은 두지 않았다. 문서만 바꿨고 속성 ID와 재현성에 묶인 동작 변경이 없다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드를 바꾸지 않았다.
- `scripts/ci_gate.sh --only pytest` 전체 확인은 돌리지 않았다. 변경이 문서 두 파일이고 그 파일을 읽는 시험은 위에서 모두 돌렸다.

## 커밋

- `869acc7` 보고서 초안
- `1f36f51` 00_toc·03 근거 표시 정리
- 보고서 최종 커밋 SHA는 커밋 뒤 이 줄 아래에 적는다.
- 보고서 커밋: `507f2f8`
