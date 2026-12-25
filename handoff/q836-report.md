보안 감사 대상

- `gateway/tests/test_live_transport_malformed.py`의 응답 격리, 거부, 실행 계속 여부를 검토한다.
- `handoff/live-transport-malformed.md`의 입력별 관측과 재현 명령을 검토한다.
- `security/properties.md`의 LIVE-P683 정의와 시험 연결을 검토한다.
- `handoff/q836-report.md`에 기준과 검증 결과를 기록한다.

작업 시작 시 wt-r21 HEAD는 `6aad70ab36a7ceeb437a2fde22f279a98ad0b733`이다.

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a873`을 포함한다. 광장 통합 설계 메모, 시연 스크립트의 UI 문제 13건과 생략·대체 장면, q801 전송 보고서를 읽었다. 실제 AI 모드와 UI 통합의 선행 기록은 `handoff/q780-report.md`, `handoff/q788-report.md`, `handoff/q786-report.md`에서 확인했다. 이번 변경 범위는 비정상 응답 시험과 문서 4개다. UI 13건의 브라우저 개별 재검증과 OmniRoute 운영 호출은 이번 실행에 포함하지 않았다.

## 검증 결과

실제 AI: 재현 보장 없음

| 검증 | 결과 |
| --- | --- |
| `python -m pytest gateway/tests/test_live_transport_malformed.py -q` | 14건 통과. 입력별 19단계 완료, 허용·예외 전파·공개 JSON 및 로그의 본문·표식 검출 0건 |
| `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_plaza_live_ai.py` | 2작업자로 119건 통과. 키 설정이 없을 때 HTTP 409와 지정 오류 응답 확인 |
| `test_live_p339_m1_and_s_pins_unchanged`, `test_live_p325_m1_twice_matches_pin`, `test_live_p594_pin_matches_real_run` | 3건 통과. M1 18단계 시드 42 재실행 두 번과 하네스 재현 핀 일치 |
| `python scripts/ci_audit_roots.py` | 공식 q94 S1~S3 감사 루트 3개 일치 |
| `deploy/tests/test_plaza_e2e.py`, `mesh/tests/test_harness_plaza.py::test_live_p571_confirmation` | 2건 통과. 빌더 데모 표면의 광장 경로, MCP 표면의 404, 주인 확인 판정 확인 |

신규 현상 14건은 `handoff/live-transport-malformed.md`에 기대와 관측을 함께 적었다. 제품 결함 재현과 신규 xfail은 0건이다. 기본 셸에서 `python`을 찾지 못해 지정 가상환경을 PATH에 추가해 실행했다. 가짜 서버는 루프백 임시 포트에서 스레드로 실행하고 종료 시 합류했다. 광장 노드는 RunStore가 종료하고 빌더 검증은 별도 프로세스 그룹에서 실행했다. 마지막 프로세스 목록에서 이번 작업의 잔여 메시 노드는 0개였고 전용 임시 디렉터리를 정리했다.

변이 검사는 필요하지 않다. 제품과 기존 시험 기대값의 변경은 0건이다. 전체 게이트와 변이 검사는 자원 규칙에 따라 실행 대상에서 제외했다.

| 커밋 | 내용 |
| --- | --- |
| `4ef4d874f186e300bf9c3e869d111eda8604d645` | 감사 보고서 초안 |
| `4be677574795ec82aefd1e3e470f43b71a013374` | 비정상 응답 시험과 LIVE-P683 |
| `02e05374337512b8bfb88f2a089c796e41c7a285` | 메시 노드 로그 검사와 속성 표 제목 |
| `20767286d3dd1f969a25d7e13c40f6cc1ccf5f35` | 입력별 결과표와 재실행 명령 |
