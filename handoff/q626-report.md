보안 감사 대상

# q626 보고서: 러너 exit=143·137 되돌림 개선안

## 변경 파일

- handoff/queue-runner-143-proposal.md (신규): runner5.sh 개선 diff, 설계, 모의 실행 출력
- handoff/q626-report.md (신규): 이 보고서

실제 `/workspace/kakao-gateway/handoff/queue/runner5.sh`, stager.sh, refill.sh는 고치지 않았다(작업 뒤 `cmp`로 모의 사본 원본과 같음을 확인). 제품 코드, 시험, `security/properties.md`는 바꾸지 않았다.

## 감사자가 볼 지점

1. 되돌림 조건 `killed_clean`(개선안 2절): 마지막 exit 줄이 143·137, handoff 보고서 없음, `wt-<qid>`·`wt-<qid>-*` 사본마다 사본 안 보고서 없음, 브랜치 reflog에 `commit` 항목 없음, `git status --porcelain` 빈 출력. 과제 조건에 미커밋 변경 없음을 더했다. 12-04의 q596처럼 미커밋 변경만 있는 작업을 되돌리면 재실행이 그 변경을 덮을 수 있어서다.
2. 커밋 판정을 기준 브랜치 비교 대신 브랜치 reflog로 한다. reflog가 만료되거나 사본 밖에서 브랜치를 다시 만든 경우는 판정이 틀릴 수 있다. 밤샘 대기열의 수명(며칠)은 reflog 기본 만료(90일)보다 짧다.
3. 횟수 상한: `running/$b.retry` 값이 2 미만일 때만 되돌린다. 세 번째 외부 종료는 done이고 retry 파일도 done/으로 옮긴다. `.retry`는 `*.pid` 패턴에 걸리지 않아 runner5.sh·stager.sh 슬롯 계산에 영향이 없다.
4. 남는 문제(개선안 4절): 되돌린 브리프의 `git worktree add -b`가 남은 사본·브랜치 때문에 실패한다. diff는 사본·브랜치를 지우지 않는다. 브리프 서식에 '사본이 있고 커밋이 없으면 이어 쓴다'를 넣는 일은 범위 밖이다.
5. 적용은 러너를 멈춘 뒤에 해야 한다. 실행 중인 bash에 적용하면 읽는 위치가 어긋난다.

## 기준

`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` = a446cfd06874b270bad229b4073913faa5695639 (integration/r21, 작업 시작 때). 작업 사본 /workspace/kakao-gateway/wt-q626, 브랜치 q626-runner-143-proposal. push하지 않았다.

## 확인

- diff 적용본 `bash -n` 통과. 문서에서 diff를 뽑아 원본 사본에 `patch`하면 적용본과 같다(`cmp`).
- 모의 실행 13개 시나리오를 원본·적용본에 같게 돌렸다(/tmp/q626-sim, 결과 전문은 개선안 5.3절). 143·137이고 보고서·커밋·미커밋 변경이 없으면 pending으로 가고 retry가 1, 2로 오르며, retry=2에서는 done이다. 커밋·미커밋 변경·보고서가 있는 143은 원본과 같은 done이다. exit=0(한도 문구 포함)과 한도(exit=1 + 한도 문구)는 원본과 상태·로그가 같다. 모의 실행에서 CLI는 띄우지 않았다(`start` 호출을 로그 한 줄로 바꾸고 BIN을 빈 디렉터리로 둠).
- 시험은 추가하지 않았다. 바뀐 것이 저장소 밖 스크립트에 대한 문서뿐이라 묶을 속성 ID가 없다((속성 ID 없음)). 같은 이유로 `security/properties.md`에 정의를 더하지 않았고 시나리오 시험도 두지 않았다.
- 문서 시험: `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_audit_request_pins.py`, `test_pins_inventory.py` 통과(`-n 4`, rc=0).
- 전체 pytest 게이트: `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` PASS(1509 passed, 0 failed, 1 skipped). 처음에 GATE_VENV 없이 돌렸을 때는 시스템 python3에 pytest가 없어 FAIL이었고, 변경과는 관계없다.
- 변이 검사: 필요 없다. gateway/gateway 제품 코드를 바꾸지 않았다. mutlock2.sh는 돌리지 않았다.
- M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

## 커밋

- 5f265ac 보고서 초안
- b3017ce 개선안과 모의 실행 결과
- 이 보고서 커밋 SHA는 아래 줄에 적는다.
- ce6e84c 보고서 본문(게이트 결과 포함)
