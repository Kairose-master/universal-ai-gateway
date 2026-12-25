보안 감사 대상

- `mesh/rehearsal_report.py`의 입력 검증, 단계 비교, 종료 코드, 출력 파일 보호를 확인한다.
- `mesh/tests/test_rehearsal_report.py`의 모의 JSON 시험으로 보고서 계약을 확인한다.
- `security/properties.md`의 LIVE-P569 정의와 시험 노드 연결을 확인한다.
- `handoff/mesh-rehearsal-report.md`의 사용법을 확인한다.
- `handoff/q728-report.md`의 실측 표와 시험 결과를 확인한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`였다. 동결일은 2026-12-09다.

실측과 시험 결과는 실행 후 기록한다.

## 드라이버 형식과 단계

`mesh.rehearsal`은 `owners`, `steps`, `ok`를 출력한다. 실행에 실패하면 `error`가 추가되며, 기동 또는 요청 실패 시 `steps`는 빈 배열일 수 있다. 정상적으로 수집한 결과에는 `run_id`, `seed`, `nodes`, `taint`, `shared_entries`, `profiles`, `meetup`, `rejected`, `checks`도 들어간다. 노드별 감사 루트는 `nodes`에, 감사·게시·노출 검사 결과는 `checks`에 기록된다.

단계의 `step`과 `op`는 행을 식별하고, `decision`, `reason_code`, `http`는 각각 `expected`의 대응 필드와 비교한다. 단계에는 요청 주체와 대상, 레이블, 감사 레코드 해시, 한국어 설명, 요청 후 오염 상태도 기록된다. 보고서는 단계 식별자와 실제 판정·사유·HTTP 상태를 표시한다.

1~9는 A·B·C의 개인 쓰기, 기밀 해제 요청, 서명 후 공용 게시다. 10~12는 공용 프로필 확인이다. 13~15는 전원 서명 모임 제안, 제안 확인, 서명 누락 거부다. 16~18은 개인 읽기와 No Write Down에 따른 공용 쓰기·모임 제안 거부다. 2주인 구성은 7~9와 12를 생략하며, 14에서 비서 B가 제안을 확인한다.

## 실제 리허설과 Markdown 재현

`mesh.rehearsal`을 새 실행 디렉터리에서 기본 3주인과 `--owners 2`로 차례로 실행했다. 두 구성이 각각 18단계와 14단계를 통과했다. 드라이버는 실행 중 보관한 자식 프로세스 핸들로 노드를 회수했다. 별도 종료 명령은 실행하지 않았다.

실제 JSON 두 개를 같은 순서로 두 번 표준 출력에 쓰고, 역순으로 한 번 `--out`에 썼다. 세 실행은 종료 코드 0을 반환했고 두 `cmp` 비교가 통과했다. 세 파일의 SHA-256은 모두 `b86d1167489bfaf396bb5f04ae738e2d83d44133faf71e4274e9a0ed08bb779c`였다. 아래는 생성한 Markdown이다.

| 단계 | 3주인 결과 | 2주인 결과 | 일치 여부 |
| --- | --- | --- | --- |
| 3 declassify.commit | allow · ok · 200 | allow · ok · 200 | 일치 |
| 6 declassify.commit | allow · ok · 200 | allow · ok · 200 | 일치 |
| 9 declassify.commit | allow · ok · 200 | 미실행 | 비교 없음 |
| 2 declassify.request | pending · pending_owner_approval · 202 | pending · pending_owner_approval · 202 | 일치 |
| 5 declassify.request | pending · pending_owner_approval · 202 | pending · pending_owner_approval · 202 | 일치 |
| 8 declassify.request | pending · pending_owner_approval · 202 | 미실행 | 비교 없음 |
| 13 meetup.propose | allow · ok · 200 | allow · ok · 200 | 일치 |
| 15 meetup.propose | deny · missing_owner_signature · 403 | deny · missing_owner_signature · 403 | 일치 |
| 18 meetup.propose | deny · no_write_down · 403 | deny · no_write_down · 403 | 일치 |
| 17 memory.write | deny · no_write_down · 403 | deny · no_write_down · 403 | 일치 |
| 16 private.read | allow · ok · 200 | allow · ok · 200 | 일치 |
| 1 private.write | allow · ok · 200 | allow · ok · 200 | 일치 |
| 4 private.write | allow · ok · 200 | allow · ok · 200 | 일치 |
| 7 private.write | allow · ok · 200 | 미실행 | 비교 없음 |
| 10 shared.read | allow · ok · 200 | allow · ok · 200 | 일치 |
| 11 shared.read | allow · ok · 200 | allow · ok · 200 | 일치 |
| 12 shared.read | allow · ok · 200 | 미실행 | 비교 없음 |
| 14 shared.read | allow · ok · 200 | allow · ok · 200 | 일치 |

성공 단계 수: 18
실패 단계: 없음

3주인 결과 JSON 사본에서 1단계 실제 HTTP를 500으로 바꾸고 `ok`와 `checks.steps_ok`를 거짓으로 설정했다. 2주인 원본과 함께 넣자 종료 코드 1을 반환했다. 아래 행과 요약이 출력됐다.

```markdown
| 1 private.write | allow · ok · 500 | allow · ok · 200 | 불일치 |

성공 단계 수: 17
실패 단계: 1 private.write
리허설 실패: 3주인
```

| 실행 | 종료 코드 | 표준 오류 첫 문장 |
| --- | --- | --- |
| 생성한 Markdown 경로 재사용 | 2 | 출력 경로가 이미 존재한다. |
| 존재하지 않는 입력 경로 지정 | 2 | 입력 파일을 읽을 수 없다. |

두 실행의 둘째 문장은 “리허설 결과 JSON과 새 출력 경로를 확인한 뒤 다시 실행한다.”였다.

## 커밋

- 보고서 초안 `58a4059`
- 생성기 `d2214e5`
- LIVE-P569 정의와 시험 `d19206d`
- 사용법 `35b042e`

변이 검사는 필요하지 않다. 변경은 리허설 후처리 모듈, 모의 JSON 시험, 문서에 한정된다.

## 시험

- 새 LIVE-P569 시험과 `test_live_p339_m1_and_s_pins_unchanged`를 네 워커로 실행했다. 11개가 통과했다.
- `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 네 워커로 실행했다. 종료 코드 0을 확인했다.
- mesh와 문서 시험의 첫 합동 실행에서 기존 M3 시나리오의 초기화 중 개인 읽기가 HTTP 404를 반환했다. `PYTEST_ADDOPTS=--dist=loadfile`로 같은 파일의 시험을 한 워커에 배정해 mesh 전체를 다시 실행했다. 121개가 통과했다.
- 기본 배정으로 `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4`를 실행했다. 121개가 통과했다.
- `scripts/ci_gate.sh --only pytest`가 통과했다. 1,611개 통과, 1개 건너뜀, 29개 예상 실패였다.
- 기준 커밋과 대조해 기존 mesh 파일, 규칙 레지스트리 시험, M1 감사 루트, 공식 S1~S3 핀이 그대로임을 확인했다.

실측 보고서 커밋은 `ef809dacc97528108d313af539df622e386958c1`이다.

시험 결과를 처음 기록한 커밋은 `56034ecfb88a87de3b8fa13ca1d75a731b7e9ea7`이다.
