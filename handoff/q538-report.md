보안 감사 대상

| 변경 파일 | 감사할 지점 |
| --- | --- |
| `scripts/rerecord_scan.py` | `--roots-only`는 해시와 같은 줄 또는 앞뒤 한 줄의 낱말을 확인한 뒤 기존 루트 집합과 대조한다. 출력의 줄 번호는 해시가 있는 줄을 가리킨다. |
| `gateway/tests/test_rerecord_scan.py` | 같은 줄, 이전 줄, 다음 줄의 낱말로 옛 루트를 검출하면 1로 끝난다. 레코드 해시와 서명용 다이제스트만 있으면 출력 없이 0으로 끝난다. 시험 표기는 (속성 ID 없음)이다. |
| `security/properties.md` | LIVE-P421에 옵션 설명 한 문장을 추가했다. |
| `handoff/q538-report.md` | 점검 범위, 파일별 검출 건수, 시험 결과를 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `872902b76148a7c1fc5350a2c659b76fc5389a0e`였다. `feat/r21-multihost`도 같은 커밋을 가리켰으며, 이 커밋은 `21e0aaf`를 포함한다. 작업 브랜치는 `q538-rerecord-scan-roots-only`다.

## 저장소 루트 점검

`python3 scripts/rerecord_scan.py --roots-only`는 Git 추적 텍스트 28개 파일에서 107개 표기를 출력하고 1로 끝났다. 대본·자막·장면 문서에 쓰이는 표기를 찾기 위해 기존 점검 범위에 낱말 조건을 적용했다. 문서 유형은 경로로 분류하지 않았으므로 실행 기록과 일반 문서도 목록에 들어간다. 인접 줄에 루트 낱말이 있으면 다른 해시도 검출될 수 있다.

`python3 scripts/rerecord_scan.py --roots-only --scan-dir media`는 출력 없이 0으로 끝났다. 기본 실행은 변경 전후 종료 코드가 1이었으며 출력 1,238줄은 바이트 단위로 일치했다.

| 파일 | 검출 건수 |
| --- | ---: |
| `demo/traces/s1.json` | 1 |
| `demo/traces/s2.json` | 1 |
| `demo/traces/s3.json` | 1 |
| `demo/traces/w1.json` | 1 |
| `demo/traces/w2.json` | 1 |
| `demo/traces/w3.json` | 1 |
| `demo/traces/x1.json` | 1 |
| `docs/README.md` | 3 |
| `docs/demo-api.md` | 6 |
| `docs/glossary.md` | 3 |
| `gateway/docs/contract.md` | 1 |
| `gateway/docs/live-flow.md` | 5 |
| `gateway/docs/reviews/code-review-1.md` | 1 |
| `gateway/docs/reviews/code-review-2.md` | 3 |
| `gateway/docs/reviews/review-5.md` | 3 |
| `gateway/docs/reviews/review-7.md` | 1 |
| `gateway/docs/reviews/review-send-71dc7b4.md` | 3 |
| `handoff/dev7-report.md` | 2 |
| `handoff/proposal-run-check.md` | 4 |
| `handoff/q119-report.md` | 6 |
| `handoff/q121-report.md` | 6 |
| `handoff/q513-report.md` | 3 |
| `proposal/02_impl_status.md` | 3 |
| `qa/repro-report-2026-12-01-v3.md` | 6 |
| `qa/video-storyboard.md` | 31 |
| `runs/kmesh-vm-20261203/mesh-run.json` | 3 |
| `web/mesh/fixtures/m1-state.json` | 4 |
| `web/mesh/fixtures/m2-state.json` | 3 |

## 검증

- 지정 가상 환경에서 `pytest -q -n 4`로 스캐너, 문서 속성 ID 정의·참조, 문서 루트 핀, 공식 루트, 시나리오 루트 시험을 실행했다. 124건이 통과했다.
- 기존 시드 42 M1 재실행 시험이 통과했다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값을 유지했다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없다.
- `scripts/ci_gate.sh --only pytest` 첫 실행은 1,481건 통과, 2건 실패, 1건 건너뜀, 29건 기대 실패를 기록했다.
- README 명령 검사 실패는 기준 작업 사본과 q538에서 모두 재현됐다. `scripts/ci_scenario_roots.py --help`는 옵션을 런 이름으로 해석해 2를 반환했고, `mesh.mcp_adapter --help`는 환경 설정을 요구하며 1을 반환했다.
- 서명기 소켓 복구 시험은 첫 게이트에서 소켓 주소 충돌과 자식 프로세스 대기 시간 초과를 기록했다. 두 실패 시험을 다시 실행한 결과 기준 작업 사본과 q538에서 모두 통과했다.
- 전체 게이트 재실행에서는 1,482건이 통과했고 README 명령 검사 1건이 실패했다. 1건을 건너뛰었고 29건이 기대 실패였다.

변경 커밋은 `0337da5630df1bff25423ca2d229ef4639e3c405`다.
