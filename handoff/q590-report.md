보안 감사 대상

- `docs/freeze-checklist.md`의 11번 행에 `scripts/ci_gate.sh --list`의 출력이 기준이라고 적었다. 행 아래 코드 블록이 실제 출력 7줄과 순서까지 일치함을 확인했다.
- `handoff/q590-report.md`에 hotfix 절차서 대조 결과와 시험 결과를 기록했다.

동결일은 2026-12-09다. 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `1e67bd7db3794504cf06eecfe44a679af85a11b8`이다. 이 값은 당시 `integration/r21`과 `feat/r21-multihost`의 팁과 같다.

## hotfix 절차서 대조

`handoff/freeze-hotfix-procedure.md`의 변경 종류별 표에서 `--only` 인자, `--skip-mutants`가 가리키는 단계, mesh 행의 pytest 설명을 대조했다. 문서, gateway/tests, gateway/gateway, mesh, web, deploy, 워크플로 행에서 참조한 `pytest`, `mutants`, `gitleaks`, `p23`, `diffcheck`가 모두 `--list`에 있다. 수정할 단계 이름은 0건이다. sdk는 web 행의 명령을 따른다.

## 검증

- 지정된 방식으로 `test_freeze_checklist_steps.py`, `test_ci_gate_list.py`, `test_doc_commands_dryrun.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 실행해 통과했다.
- 변경은 문서에 한정된다. M1 18단계 감사 루트, 공식 S1~S3 q94 핀, 등록 시나리오 핀과 기존 시험 기대값 관련 파일의 diff는 비어 있다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않았다. 속성 ID는 (속성 ID 없음)이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1,506건 통과, 1건 건너뜀으로 종료했다.

점검표 변경 커밋은 `fad5ae5f5e8f76c835ae1e980885a53a25244c74`이다.
