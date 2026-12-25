보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/tests/test_harness_integration.py` | 주인 확인, 공용 쓰기 판정, 감사 자료와 응답 재현 |
| `deploy/tests/test_plaza_e2e.py` | 루프백 빌더의 데모·MCP 경계와 기존 경로 |
| `security/properties.md` | LIVE-P590 정의와 두 시험 노드 |
| `handoff/q742-report.md` | 실행 결과와 재현 명령 |

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `4078f67a1e54998236efed2115ad0d5cbf5be468`이다. 동결일은 2026-12-09다.

| 경로 | 확인 판정 | 실제 결과 |
| --- | --- | --- |
| `handle → RunStore → advance` | 연결 전 차단 | `blocked`, 초기 상태 유지 |
| `attach → plaza_attach.attach_record` | SDK 어댑터 3개 연결 | A OpenAI, B Anthropic, C MCP의 실제 연결 레코드와 일치 |
| `confirm → M9 개인·공용 노드` | 다른 주인은 확인할 수 없고 첫 확인 전 공용 문구 0건 | `not_your_confirmation`, API 상태와 공용 저장소 유지. 확인 전 프로필·모임 문구 0건 |
| `confirm → M9 모임 제안` | 세 서명으로 모임 게시, 한 주인 서명 누락 시 거부 | 부분 서명 동안 공용 저장소 유지. 세 번째 서명 뒤 토요일 제안 게시. 15단계 `missing_owner_signature`와 403, 공용 저장소 유지 |
| `advance·confirm → M9 게이트웨이·공용 노드` | 개인 읽기 뒤 공용 쓰기 거부 | 16단계 개인 읽기 허용, 17·18단계 `no_write_down`과 403, 공용 저장소 유지. 18단계 전체 판정·사유·HTTP 코드가 M9 기대값과 일치 |
| `audit → harness_audit` | 공개 요약의 체인 검증 성공과 민감 값 0건 | 5개 노드를 포함하는 M9 검증은 성공, 교차 연결 16건. 공개 표는 49행, 교차 연결 14건, 개인 원문·실제 확인 서명값 0건. 공개 요약의 `ok=false` 단언만 두 시험에서 예상 실패 |
| `reset → RunStore` | 처음 상태, 빈 감사 표와 이전 노드 종료 | 초기 상태 및 빈 감사 표 확인. 이전 노드 종료 단언만 예상 실패 |
| 독립 디렉터리에서 시드 42 재실행 | 전체 API 응답과 감사 루트 동일 | 상태 코드·헤더·본문 바이트 전체 및 5개 감사 루트 일치 |
| `HTTP → 데모 빌더 → /plaza/*` | 실제 HTML, 정적 파일과 광장 API | HTML·JS·CSS가 저장소 파일과 바이트까지 일치. API 흐름 완료, 광장 HTTP 응답과 빌더 로그의 개인 원문 0건 |
| `HTTP → MCP 빌더` | 광장 경로 차단, 가용성 경로 유지 | 광장 화면·정적 파일·API 9개 요청 모두 404. `/healthz` 200 |
| `HTTP → 데모 빌더 → /healthz·/demo/*` | 기존 응답 유지 | `/healthz`, `/demo/health`, `/demo/state`, `/demo/approval` 응답 확인. `/demo/run`의 공식 S1~S3 감사 루트 일치 |

## 확인한 모듈 결함

1. `mesh/harness_audit.py`가 사용하는 `mesh.verify_audit.verify_dir`는 4개 노드의 체인을 읽는다. 실제 3주인 실행의 `private-C`가 빠져 `gateway#12: peer_record_hash does not resolve`가 발생하고 공개 감사 요약이 `ok=false`를 반환한다.
2. `web/harness/api.py`의 `RunStore.reset`은 새 실행으로 교체하고 이전 디렉터리를 지운 뒤에도 이전 노드 프로세스를 종료하지 않는다. 직접 시험은 이전 실행 객체의 PID가 살아 있는지 확인한 뒤 종료한다. HTTP 시험은 초기화 전에 이전 실행 객체를 보관하고 빌더가 종료할 때 해당 노드를 종료한다.

제품의 판정값은 그대로 검사한다. 예상 실패는 두 시험의 공개 요약 `ok` 단언과 직접 시험의 이전 노드 종료 단언에 적용한다. pytest 하위 검사 안에서 해당 단언만 `xfail`로 집계하고, 단언이 성공하면 `XPASS(strict=True)`로 실패시킨다. `--runxfail`로 세 단언의 원래 실패를 확인했다.

```bash
py=/home/box/gate-venv-t/bin/python
audit_dir=$(mktemp -d)
"$py" -m mesh.harness_plaza --dir "$audit_dir" --auto --json
"$py" -m mesh.harness_audit "$audit_dir" --json
"$py" -m mesh.verify_audit "$audit_dir"
"$py" -m pytest mesh/tests/test_harness_integration.py deploy/tests/test_plaza_e2e.py -q --runxfail
```

## 실행 결과

`/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_integration.py deploy/tests/test_plaza_e2e.py -q -n 4`를 세 차례 연속 실행했다.

| 회차 | 판정 | 경과 시간 |
| --- | --- | ---: |
| 1 | 2 passed, 3 xfailed, 종료 코드 0 | 7.325초 |
| 2 | 2 passed, 3 xfailed, 종료 코드 0 | 8.364초 |
| 3 | 2 passed, 3 xfailed, 종료 코드 0 | 9.914초 |

합계는 25.603초다. 90초 이내다. `-n 4`를 뺀 수용 명령도 11.13초에 2 passed, 3 xfailed로 종료 코드 0을 반환했다. 초기 병렬 측정에서는 HTTP 시험의 별도 `TMPDIR` 때문에 직접 시험과 HTTP 시험이 노드 포트 할당 잠금을 공유하지 못해 응답 바이트 불일치와 HTTP 500을 관찰했다. 시험이 호출자의 임시 경로 설정을 상속하도록 수정한 뒤 위 세 차례를 측정했다.

- `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py` 및 M1·S1~S3 핀 보존 시험이 통과했다.
- M1을 시드 42로 두 차례 실행한 기존 시험과 S1~S3 기존 재생 시험이 모두 통과했다. 핀 파일과 기존 시험의 기대값은 기준 커밋과 동일하다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 163초에 1628 passed, 1 skipped로 통과했다.
- 제품 코드 변경 범위가 비어 있어 변이 검사는 불필요하다.

작업 브랜치는 `q742-harness-plaza-integration-tests`다. 새 시험 두 개와 LIVE-P590을 포함한 검증 대상 커밋은 `1e7e339694e982452b82601ce09ca89a7839d6fd`다.
