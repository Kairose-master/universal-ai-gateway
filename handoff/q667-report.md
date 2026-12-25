보안 감사 대상

- `gateway/tests/test_web_ports_docs.py`에서 서버 코드의 기본 포트 추출, 문서의 포트 연결, 검사 수 하한을 확인한다.
- `security/properties.md`에서 `LIVE-P518`과 시험 노드의 연결을 확인한다.
- `handoff/memory-split/a1-recording-script.md:26`에서 지도 경로를 제공하는 서버 이름을 확인한다.
- `handoff/q667-report.md`에 문서 대조 및 실행 결과를 기록한다.

작업 시작 시 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `dca18b1b47f6fb3371cf4b1e44eff404504c8265`다.

## 포트 대조

| 화면 | 코드 기본값 | README 표기 수 | handoff 표기 수 |
| --- | --- | --- | --- |
| 채팅 | 8766 | 4 | 4 |
| 메모리 지도 | 8767 | 3 | 7 |
| x402 | 8768 | 1 | 11 |
| 합계 | | 8 | 22 |

채팅 표기 4개 중 하나는 지도 README의 `/mesh/` 중계 주소다. 문서 시험은 루프백 주소, 실행 옵션 및 포트 설명의 숫자를 읽는다. 한 줄에 여러 서버 이름이 나오면 문장 단위로 서버를 식별한다. LLM API와 모의 판매 서버의 URL은 별도 리스너다.

## 어긋난 문서 줄

- `handoff/memory-split/a1-recording-script.md:26`은 8766 주소를 지도 서버로 지칭했다. 해당 줄의 이름을 채팅 서버로 고쳤다. 문서의 실행 명령이 `web/chat/server.py`이므로 주소는 8766을 사용한다.

## 실행 결과

| 검사 | 결과 |
| --- | --- |
| 변경 전 문서에 대한 포트 시험 | A1 대본 26행의 서버 이름과 포트 조합에서 실패했다. 녹화 리허설 43행의 37907은 같은 줄에 기록된 모의 판매 서버의 `/premium-data` 주소로 확인했다. |
| 포트 시험과 두 속성 ID 참조 시험 | `test_web_ports_docs.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 지정해 `pytest -q -n 4`로 실행했다. 118개가 통과했다. |
| 문서 포트 한 개 변경 | `web/mesh/README.md:3`의 8767을 8768로 바꿨다. 포트 시험이 종료 코드 1과 함께 해당 경로, 줄 번호, 관측값 8768, 기본값 8767을 출력했다. 실행 직후 원문을 복원했다. |
| M1과 공식 S1~S3 핀 | 기존 `test_live_p325_m1_twice_matches_pin` 및 `test_s1_p19_q94_roots_unchanged_by_c16`을 지정해 실행했다. 두 시험이 통과했다. |
| 전체 pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 통과했다. 1601개 통과, 1개 건너뜀, 29개 예상 실패다. |
| 변경 범위 | 기준 대비 `git diff --check`가 통과했다. 변경은 위 네 파일에 한정된다. |

제품 코드 변경이 없어 변이 검사는 필요하지 않다.

시험, 속성 정의 및 문서 수정 커밋은 `12ca4e815f56478dadeff0f507fa78f493cd3594`다.
