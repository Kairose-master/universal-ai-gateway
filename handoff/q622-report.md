보안 감사 대상

# q622 보고서: 빌더 엔드포인트 최종 점검 기록

## 변경 파일

- `handoff/builder-endpoint-final-0912.md` (신규, 수용 기준 파일)
- `handoff/q622-report.md` (신규, 이 보고서)

제품 코드, 시험, 문서(`docs/`, `deploy/`), `security/properties.md`는 바꾸지 않았다.

## 감사자가 봐야 할 지점

- 점검 기록 3절 6행: `deploy/startup_check.py`가 리스너가 없어도 `TIME-WAIT` 소켓이 남은 포트에서 `FAIL port`와 종료 코드 `1`을 낸다. `docs/builder.md`는 이 경우를 적지 않았다. 배포 당일 같은 포트로 재기동 직후 점검하면 거짓 실패가 나올 수 있다. 고치지 않았다.
- 점검 기록 3절 1·3·5·9행: 문서 예시의 `python`이 이 환경 `PATH`에 없다. `env -i`는 `PATH`를 비우므로 가상환경을 활성화해도 원문 명령은 실패한다. 실행 파일을 바꾸면 기대값과 일치한다.
- 컨테이너 명령 5건(33–37행)은 `docker`가 없어 실행하지 않았고 'CI Builder container smoke 확인 대상'으로 표시했다.
- 로컬 점검의 토큰 표는 `run_local.sh`·`smoke_local.py`가 임시로 만든 합성 표다. 시크릿 파일은 읽지 않았다. 인증 설정은 바꾸지 않았다. Bearer 없는 `/mcp`는 401로 거절됐다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `787101640f838e22980512fb78e5495552ef1650`
- 작업 시작 때 integration/r21 최신과 같고, feat/r21-multihost `7871016`과 같은 커밋이다(`7871016` 이상 조건 충족).
- 작업 사본: `/workspace/kakao-gateway/wt-q622`, 브랜치 `q622-builder-endpoint-final`. push하지 않았다.

## 결과 요약

| 단계 | 결과 |
| --- | --- |
| 1. `deploy/smoke_local.py` | MCP·데모 모두 PASS, 종료 코드 `0`. S1·S2·S3 감사 루트가 `EXPECTED_V3`와 같다. |
| 2. `run_local.sh` 18765(mcp)·18766(demo) + `endpoint_check.py` | 두 표면 모두 `ok: true` 11/11, 종료 코드 `0`. 직접 띄운 PID 2057625, 2057626만 `kill -TERM`으로 종료. |
| 3. 세 문서의 명령 대조 | 37행. 일치 27행(정적 확인 2행 포함), 환경 4행, 어긋남 1행(6행, 재실행한 7행은 일치), CI Builder container smoke 확인 대상 5행. 문서 8765·8766 명령용으로 띄운 PID 2061554, 2061555도 직접 종료했다. |
| 4. 어긋난 곳 | 기록 4절 표에만 적었다. |

## 시험과 게이트

- 새 시험은 두지 않았다. 이 작업은 기록 문서만 만들며, 속성 ID나 재현성에 묶을 새 동작이 없다. 따라서 `security/properties.md` 정의 추가도 필요 없다. 기록 문서 머리에 `(속성 ID 없음)`을 적었다. `handoff/`는 `test_docs_property_ids_defined.py`(`gateway/docs`, `docs`)와 `test_design_docs_property_refs.py`(`docs/design`)의 검사 대상 밖이다.
- `deploy/tests/test_builder_app.py`의 재현성 시험 3건: `3 passed`.
- `deploy/tests` 전체: `53 passed`.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: `pytest PASS 1508 passed, 0 failed, 1 skipped, 0 errors`, `OVERALL: PASS`.
- 변이 검사: 필요 없다. `gateway/gateway` 제품 코드를 바꾸지 않았다. `handoff/hr/mutlock2.sh`는 돌리지 않았다.
- M1 18단계 감사 루트, S1~S3 핀(q94 루트), 기존 시험 기대값, `mesh/` 규칙은 바꾸지 않았다.

## 커밋

- `354f1c1` 보고서 초안
- `ca952dd` 점검 기록
- `a657406` 점검 기록의 Dockerfile COPY 대상 경로 보강
- 이 보고서 커밋: 아래 커밋 뒤 `git log -1`로 확인한 SHA를 다음 줄에 적는다.
- 보고서 본문 커밋: `b14970064c580f8ed03bf74b30bba10c5196d9de`
