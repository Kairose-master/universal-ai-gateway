보안 감사 대상

- `README.md`에 저장소 루트 기준 시나리오 명령과 기대 결과를 정리했다. x402 두 예제가 루프백 모의 결제라는 점과 빌더 점검이 대상 표면의 실제 HTTP 응답을 검사한다는 점을 확인한다.
- `mesh/README.md`에 M3~M9 모듈과 owner-C 초기화 진입점을 정리했다. M9에서 자체 묶음을 만드는 경로와 배치용 `mesh.launch init --owner-c`의 동작을 확인한다.
- `docs/glossary.md`에 광장, 다중 서명 모임 제안, 예약 접두사, x402, 테스트넷 이름을 추가했다. 공개 승인, 전원 서명, 일반 공용 쓰기 경계를 확인한다.
- `handoff/q519-report.md`에 실행 결과와 문서 변경 커밋을 기록한다.

## 기준과 범위

작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 결과는 `2b49f76da56de463147cc8649b16ef3a8e5f4eb0`이며 `integration/r21`과 일치한다. 작업 사본은 `/workspace/kakao-gateway/wt-q519`, 브랜치는 `q519-docs-new-commands`다.

(속성 ID 없음). 실행 안내와 기존 동작의 용어 정의를 추가했다. 제품 코드 변경이 없어 변이 검사는 필요 없다.

## 실행 확인

`/home/box/gate-venv-t/bin/python`과 현재 작업 사본의 절대 `PYTHONPATH`를 사용했다. 시연 산출물은 임시 디렉터리에 저장했고 빌더는 새로 생성한 로컬 검증용 자격으로 기동했다.

| 확인 대상 | 관찰 결과 |
| --- | --- |
| M3~M8 기본 런 | 각 실행이 `ok`와 런별 결과 JSON을 생성했다. |
| M8 `mock-kakao` | `mesh-run-m8-kakao.json`에 `kakao_mock_calls=1`, `live_sends=0`을 기록했다. |
| M9 | 18단계를 완료했다. 광장 게시, 전원 서명 모임 성사, 서명 누락 거부, 광장과 모임의 하향 쓰기 거부를 확인했다. |
| owner-C 초기화 | `ok: true`와 `machine-C`, `owner-C` 묶음을 확인했다. |
| B3 x402 | v2 `mock:test`와 v1 `eip155:84532`에서 각각 `pass=true`, HTTP 200, 검증 1회, 정산 1회를 기록했다. |
| 메모리 지도 | `--run m3`과 M9 결과를 지정한 `--state`의 `/api/state`가 HTTP 200으로 각각 12단계와 18단계를 반환했다. |
| x402 화면 | 표준 B3 x402 v2 JSON으로 HTTP 200을 받았고 HTML의 서명·정산 성공 문구를 확인했다. |
| 빌더 HTTP 점검 | 로컬 8765 포트에서 MCP와 데모 표면을 각각 기동해 점검했다. 표면별 11개 항목이 모두 통과했고 `ok=true`와 종료 코드 0을 확인했다. |
| 시나리오 감사 루트 | `scripts/ci_scenario_roots.py`가 M3~M9, B3, B3-x402의 두 실행 결과와 핀의 일치를 보고했다. |
| 기존 감사 핀 | M1을 시드 42로 두 번 실행하는 기존 시험과 M1·S1~S3 핀 고정 시험이 통과했다. `scripts/ci_audit_roots.py`에서 공식 q94 루트가 `ROOTS 3/3 match`로 나왔다. |

## 시험 결과

- `test_design_docs_property_refs.py`, `test_env_vars_doc_complete.py`, `test_docs_property_ids_defined.py`를 `-q -n 4`로 실행해 149개를 통과했다.
- `scripts/ci_gate.sh --only pytest`에서 1,476개 통과, 1개 건너뜀, 실패와 오류 0건을 확인했다.
- `git diff --check`가 통과했다.

문서와 검증 보고서 커밋은 `a93ebdf6d5f11acea60298eadaaaeb3f60ce10bd`다.
