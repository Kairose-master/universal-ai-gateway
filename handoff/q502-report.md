보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/mesh/static/memory_map.js` | 요청된 다섯 사유의 한국어 문장을 추가했다. 주인 승인 대기는 기존 `pending_owner_approval` 문장을 사용한다. 표 밖 사유의 안내 문구와 원래 코드는 각각 텍스트로 표시한다. |
| `web/mesh/server.py` | `--run`은 고정된 여섯 값으로 픽스처를 고른다. `--state`가 우선이며 기본값은 M2다. 루프백 바인딩과 Host 허용 목록 검사 경로를 그대로 사용한다. |
| `web/mesh/README.md` | 실행 예와 `--state` 우선순위를 한 줄로 안내한다. |
| `web/mesh/tests/test_reason_table.py` | 각 상태 픽스처에서 사유 코드를 찾아 화면에 전달하는 안내 문구와 원래 코드를 검사한다. 픽스처에 없는 지정 코드와 미등록 코드도 넣어 검사한다. |
| `security/properties.md` | LIVE-P350을 정의한다. |
| `handoff/q502-report.md` | 변경 범위와 감사 확인 결과를 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `836d72a668ce359df4e3e73101d8a0460459baab`였다. 작업 브랜치는 `q502-memory-map-run-reasons`다.

M8의 `args_not_in_plan`과 `body_mismatch`는 표 밖 표시 규칙을 적용한다. 픽스처, 감사 루트 핀, 기존 시험 기대값은 기준 커밋과 같다. 신규 시험 한 건은 LIVE-P350을 검증한다. 같은 시드의 감사 루트 재현성은 기존 시험을 사용한다.

## 확인 결과

- 로컬 HTTP 요청으로 기본 M2, M3~M8 여섯 선택, `--state` 우선순위를 확인했다. 지원 범위 밖의 `--run m2`는 종료 코드 2를 반환했다.
- `git diff --check`를 통과했다.
- `gateway/gateway` 변경이 없어 변이 검사 대상에 해당하지 않는다.
- 지정 가상환경에서 pytest `-q -n 4`로 `web/mesh/tests`, `web/chat/tests`, 속성 문서 검사 두 파일, `mesh/tests/test_conductor.py`, `mesh/tests/test_demo.py`를 실행해 통과했다. M1 18단계는 기존 감사 루트 핀과 일치했고, 기존 재현 시험에서 같은 시드의 두 실행 결과가 일치했다.
- `scripts/ci_gate.sh --only pytest,roots`의 pytest 단계는 1,471건 통과, 1건 건너뜀이었다. roots 단계는 공식 S1~S3 q94 핀 3건과 일치했다.

변경 커밋은 `dd66a28fa3d5a6defe7b95d751602c6080c91f40`이다. 이 SHA는 후속 보고서 커밋에 기록했다.
