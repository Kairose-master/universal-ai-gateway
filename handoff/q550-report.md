보안 감사 대상

- `gateway/tests/test_doc_commands_dryrun.py`에서 네 문서의 빠른 명령 12개를 고정 목록으로 관리한다. 문서에 해당 명령이 있는지 대조하고, 각 명령의 제한 시간 5초, 종료 코드 0, 공백 이외의 출력 여부를 확인한다. 임시 입력, 실행 경로, 환경 변수와 파일 안의 제외 목록을 감사한다.
- `security/properties.md`에 LIVE-P471 정의와 시험 경로를 추가했다.
- `handoff/q550-report.md`에 작업 기준, 검증 결과와 변경 커밋을 기록한다.

## 작업 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`다. `feat/r21-multihost`도 같은 커밋이었으며 `c5b385a`를 포함한다. 작업 브랜치는 `q550-verify-doc-commands-run`이다. 동결일은 2026-12-09다.

## 감사 메모

문서 명령은 pytest의 Python으로 실행한다. 묶음, 감사 체인과 제안 파일은 시험 중 생성한다. 경로 인자는 pytest 임시 디렉터리로 치환하고, 중첩 pytest는 명령의 `-n 4`를 유지하며 xdist를 명시적으로 로드한다. 시험 대상 문서 명령에서 수정할 오류를 찾지 못했다.

서버 기동·접속, 시나리오 본 실행, M1 결과 수집과 성공 시 출력이 없는 명령을 제외했다. RULES 등록 시험에는 공용 노드 리스너를 여는 케이스가 있다. `gitleaks`는 별도 실행에서 6.235초가 걸렸고 이력·작업 트리 모두 탐지 0건이었다. P23은 동결 후보의 커밋된 gateway 트리를 고정값과 대조한다. 시험 파일 추가로 gateway 트리 해시가 달라지므로 이 브랜치의 P23 점검에는 통합 시점의 트리 핀이 필요하다.

변이 검사는 제품 코드 `gateway/gateway`의 변경이 없어 생략했다. M1 18단계와 공식 S1~S3 감사 루트의 핀, 기존 시험 기대값은 기준 커밋과 동일하다.

## 검증 결과

- 지정된 Python과 `-q -n 4`로 새 문서 명령 시험과 두 문서 속성 참조 시험을 실행했다. 129건이 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`에서 1,499건이 통과했고 1건을 건너뛰었다.
- `git diff --check`를 통과했다.

## 커밋

시험과 속성 정의는 `1505ba004a9c57d5341d656fd67e4562f6e174fc`에 있다. 해당 커밋의 gateway 트리는 `2bb09b205adef782432e9c88ad39e864df2ebe61`이고, 기준의 P23 핀은 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`이다.
