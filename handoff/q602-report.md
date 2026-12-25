보안 감사 대상

# q602 보고서: README x402 행 기대 문장(후보 4)과 deploy 문서 링크(후보 5)

## 변경 파일

- `README.md` 55행(B3 x402 v1 행)의 기대 칸 한 곳
- `gateway/docs/deploy.md` 카카오 빌더 배포 절에 한 줄 추가
- `handoff/q602-report.md` 이 보고서

## 감사자가 볼 지점

1. 수정한 행은 55행이다. 지시서와 walkthrough-triage.md의 후보 4는 이 행을 `README.md:54`로 적었다. 현재 `07ce750`의 54행은 B3 x402 v2 행(`--x402-version 2 --x402-network mock:test`)이고, 시드 42 저장 JSON의 `plan.payee`는 `mock-merchant-01`이다. 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`은 55행 v1 명령(`--x402-version 1 --x402-network eip155:84532`)의 값이다. clean-clone-readme-run.md:45가 인용한 기대 문장 "v1 헤더와 Base Sepolia 식별자로 모의 결제를 완료한다"도 55행에 있다. 그래서 55행을 고쳤다. 54행 v2 행은 바꾸지 않았다.
2. 새 기대 문장: "저장 JSON의 `pass`가 true이고 `x402`의 `verify`·`settle`·`headers_built`가 각각 1이며 `plan.payee`가 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이면 완료다." 이전 문장의 "v1 헤더"와 "Base Sepolia 식별자"는 저장 JSON에서 확인할 수 없어 뺐다(저장 JSON에 `X-PAYMENT`, `X-PAYMENT-RESPONSE`, `eip155:84532` 문자열은 0건이다).
3. deploy.md 추가 줄: "빌더 기동, 환경변수, 상태 점검과 배포 스크립트 사용법은 [docs/builder.md](../docs/builder.md)에 적는다." 링크는 `gateway/docs/`에서 저장소 루트의 `docs/builder.md`로 간다. 파일이 있는 것을 확인했다.
4. 제품 코드, 인증, 시험 기대값은 바꾸지 않았다. M1 18단계 감사 루트와 S1~S3 핀(q94 루트)도 그대로다.

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `07ce750ff58a013b1134726c1ad4b3c0a2a5db3b`였다. 브랜치 q602-readme-x402-expect-fix는 이 커밋에서 만들었다.
- 작업이 끝날 때 다시 보니 `58ea131cbb3d9dc979042f99842c1c06ccfb85b8`로 올라가 있었다(q592~q598 병합). 그 범위는 README.md와 gateway/docs/deploy.md를 바꾸지 않는다. `git merge-tree --write-tree 58ea131 HEAD`는 충돌 없이 끝났다. `docs/builder.md`는 58ea131에도 있다. 리베이스는 하지 않았다.

## 실행 확인

명령은 README의 현재 명령을 그대로 썼고, `PYTHONPATH=gateway:.`와 `/home/box/gate-venv-t/bin/python`으로 실행했다. 시드 42로 각각 두 번 돌렸고, 두 출력 파일은 바이트 단위로 같다.

| 행 | 명령 인자 | 종료 코드 | pass | verify | settle | headers_built | status | plan.payee | audit_root |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 54 v2 | `--seed 42 --payment x402 --x402-version 2 --x402-network mock:test --json` | 0 | true | 1 | 1 | 1 | 200 | `mock-merchant-01` | `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` |
| 55 v1 | `--seed 42 --payment x402 --x402-version 1 --x402-network eip155:84532 --json` | 0 | true | 1 | 1 | 1 | 200 | `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550` | `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858` |

v1 루트는 q545 보고서와 x402-demo-script.md의 `9bafb381`과 같다.

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_readme_commands_exist.py gateway/tests/test_readme_run_list.py gateway/tests/test_doc_commands_dryrun.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_builder_preflight.py -q -n 4`: 종료 코드 0, 실패 0건.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: `OVERALL: PASS`, 1507 passed, 0 failed, 1 skipped. `GATE_PYTHON` 없이 처음 돌린 실행은 시스템 `python3`에 pytest가 없어 실패했다(`No module named pytest`). 이 실패는 환경 문제이고 이번 변경과는 관계가 없다.
- 새 시험은 더하지 않았다. 변경이 문서 두 줄이라 묶을 속성 ID나 재현성 대상이 없다. 그래서 `security/properties.md`도 바꾸지 않았다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드를 바꾸지 않았다.

## 커밋

- `5191d8d` 보고서 초안
- `6898b64` README.md 55행과 gateway/docs/deploy.md 수정
- `58efa2d` 보고서 본문. 이 줄은 뒤이은 기록 커밋에서 고쳤다. push는 하지 않았다.
