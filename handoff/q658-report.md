보안 감사 대상

- `handoff/walkthrough-triage-recheck-1204.md`에서 현황표 13행(R1, B1~B12)의 확인 명령, 실제 결과, 판정을 본다. 문서의 상태는 모두 `처리`이고 판정은 모두 `유지`다. R1의 `rg` 줄 번호는 55에서 62로 옮겨 있다.
- `handoff/walkthrough-triage-status.md`는 상태 값이 바뀐 행이 없어 이 브랜치에서 고치지 않았다.
- `handoff/q658-report.md`에서 기준 커밋, 실행 결과, 커밋 SHA를 본다.

제품 코드, 시험, `security/properties.md`, M1 18단계 감사 루트, 공식 S1~S3 핀은 바꾸지 않았다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `1f60570a0a66358574c676266141682126a4c776`이다. 작업 사본의 시작 커밋은 `integration/r21`의 `999457278dabb89db96491c7f86f48b0e8b5410d`이다. 브랜치는 `q658-walkthrough-triage-recheck`이다. `f10a87364a1d8675483d64fc48c9004e0a211f36`과 현황표 기준 `a446cfd06874b270bad229b4073913faa5695639`는 이 사본의 조상이다. 동결일은 2026-12-09다. push하지 않았다.

## 재확인

13행을 현황표의 확인 명령, `git log -S`, 파일 내용으로 다시 실행했다. 시험 이름이 있는 B1·B2는 `gateway/tests/test_builder_docs_ports.py::test_live_p498_builder_docs_ports`를 실행했다. 실행 확인에 적힌 R1 시나리오, B10 오류 JSON 두 건, B11 `deploy.sh`도 실행했다.

R1 완료 문장과 시드 42 저장 JSON의 `pass`, `verify`, `settle`, `headers_built`, `plan.payee`는 현황표와 같다. 줄 번호만 `bc27678`의 7행 삽입으로 62행이 되었다. 상태 열은 `처리`이므로 원 문서 행은 그대로 두었다.

B2 66행에는 `9b483e3`이 TIME-WAIT 문장을 덧붙였다. HEALTHCHECK 8765 고정 문장과 `deploy/Dockerfile` 33–34행은 그대로다. B12 46행의 다음 예 문장은 `3b849b9`가 바꿨고, `allowed_hosts` 거부 문장은 그대로다.

동결 전 닫을 항목 표는 비어 있다. B5 175행의 예정 문장은 출처 분류에서 선택이고, 현황표가 별도 브리프로 남겨 둔 문장이다.

## 실행

| 검증 | 결과 |
| --- | --- |
| `test_live_p498_builder_docs_ports` | 종료 코드 0 |
| 시드 42 B3 x402 v1 | 종료 코드 0. `pass` true, `verify`·`settle`·`headers_built` 각 1, `plan.payee`는 현황표의 주소 |
| `endpoint_check.py --surface other` | 표준 출력 `{"ok": false, "error": "invalid_arguments"}`, 종료 코드 1 |
| `endpoint_check.py --base http://127.0.0.1:8772/extra --surface demo` | 표준 출력 `{"ok": false, "error": "invalid_base"}`, 종료 코드 1 |
| `./deploy/deploy.sh registry.example.com/team` | 종료 코드 0, `DRY RUN:` 세 줄 |
| `scripts/ci_gate.sh --only pytest` | `GATE_VENV=/home/box/gate-venv-t`, `GATE_JOBS=4`. PASS. 1597 passed, 0 failed, 1 skipped, 0 errors. pytest 마지막 줄은 `1597 passed, 1 skipped, 29 xfailed in 123.90s` |

로그는 `/tmp/q658-verify/gate/pytest.log`에 있다.

## 시험과 변이 검사

새 시험은 두지 않았다. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 바꾸지 않았다. 제품 코드 `gateway/gateway`를 바꾸지 않았으므로 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없다.

## 커밋

- `735aa1a13802095924217d395eeb7d65c4604079` 보고서 초안
- `59aba4f2ec7eb29553ff2914d47ebd73568be177` 재확인 표
- `71e06726dec58ac3037e7d893bd7c7937aa9f9b3` 재확인 결과 보고서
