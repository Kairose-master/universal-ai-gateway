보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/memory-split/rerecord-subtitle-draft.md` | 장면 09, 장면 10, 장면 11, `mesh-compare`의 자막 문장과 근거다. private-A 감사 루트와 네 노드의 레코드 수가 q470 이전 VM 기록과 같은지, gateway·shared·private-B 감사 루트가 그 기록과 다른지 확인한다. 공식 S1~S3 핀을 M1 노드 루트로 적었는지 본다. |
| `handoff/q559-report.md` | 기준 SHA, 재현 시나리오 한 건, 시험 결과, 변이 검사를 실행하지 않은 이유다. |

기준은 작업 시작 때 `integration/r21`의 `c14071c36472516f55444cd0cb4721004f4c8114`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과도 `c14071c36472516f55444cd0cb4721004f4c8114`다. 작업 브랜치는 `q559-rerecord-subtitle-draft`다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험을 추가하지 않아 `security/properties.md`는 기준 커밋 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값도 기준 커밋 그대로다.

재현 시나리오는 하나다. 시드 42, run_id m1을 임시 디렉터리 둘에서 한 번씩 실행했다. 두 `mesh-run.json`은 서로 같고 `mesh/fixtures/m1-state.sample.json`과 바이트가 같다. `mesh.verify_audit`는 두 번 모두 오류 0건, 교차 연결 14개다.

## 자막에서 볼 값

| 노드 | 현재 감사 루트 | 레코드 | q470 이전 VM 기록 |
| --- | --- | --- | --- |
| private-A | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` | 9 | 감사 루트 같음, 레코드 같음 |
| gateway | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` | 30 | 감사 루트 다름, 레코드 같음 |
| shared | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` | 7 | 감사 루트 다름, 레코드 같음 |
| private-B | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` | 7 | 감사 루트 다름, 레코드 같음 |

VM 기록은 `runs/kmesh-vm-20261203/mesh-run.json`이다. 비교 칸 문구는 `media/explainer/scenes-v2/mesh-compare.html:16-19`와 같다. `scripts/ci_audit_roots.py`는 S1, S2, S3가 3/3 일치했다. 그 세 루트는 위 네 노드의 루트와 다른 문자열이다.

기존 `media/explainer/subtitles-v2.srt`와 `media/explainer/script-v2.md`는 고치지 않았다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 118건 통과다. 수집은 문서 핀 1건, 속성 ID 정의 94건, 설계 문서 참조 23건이다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q559-ci scripts/ci_gate.sh --only pytest`는 1487건 통과, 1건 건너뜀, 29건 기대 실패, 34.16초, OVERALL PASS다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

변경 커밋은 `2b952e97725e89ab8035e4fe0e0d6c6313a5897e`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
