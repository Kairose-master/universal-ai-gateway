보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `web/harness/__init__.py` | 하네스 패키지 경계 |
| `web/harness/api.py` | 본문 상한, 정적 파일 경계, 코어 판정 전달, 감사 자료 연결 |
| `web/harness/server.py` | 루프백 바인딩, Host 검사, HTTP 본문 처리, 점검 모드 |
| `web/harness/tests/__init__.py`, `web/harness/tests/test_api.py` | 계약·재현성·Host 거부 시험 |
| `security/properties.md` | LIVE-P573 정의와 시험 노드 |
| `handoff/q732-report.md` | 실행 증거와 커밋 기록 |

시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `c9b104425034feba49280dba40ca22e459713a04`다. `f10a873`이 기준 커밋의 조상임을 확인했다. 설계 메모 §1–§6을 읽었다.

## 기존 서버 규칙

| 서버 | Host와 바인딩 | 경로와 메서드 | 점검 |
| --- | --- | --- | --- |
| `web/mesh/server.py` | 루프백 주소만 바인딩한다. `MESH_MAP_ALLOWED_HOSTS`와 공통 검사를 적용한다. | GET·HEAD를 처리한다. 없는 파일은 404이고 미구현 메서드는 표준 핸들러가 501로 처리한다. | 빈 포트에서 `/`와 `/api/state`를 GET한다. |
| `web/x402view/server.py` | 127.0.0.1에 바인딩하고 `X402VIEW_ALLOWED_HOSTS`와 공통 검사를 적용한다. | 화면과 CSV를 제공한다. 없는 경로는 404이고 CSV HEAD 및 미구현 메서드는 501이다. 오류 본문은 고정 문구다. | 빈 포트에서 `/`를 GET한다. |
| `web/chat/server.py` | `CHAT_HOST`로 바인딩 주소를 설정할 수 있다. `CHAT_ALLOWED_HOSTS`와 공통 검사를 적용한다. | 없는 경로는 JSON 404다. 광장 읽기 경로의 GET 외 메서드는 405다. 다른 경로의 미구현 메서드는 표준 핸들러가 501로 처리한다. | 루프백에서 `/`와 `/api/health`를 GET한다. `CHAT_PORT`를 지정하지 않으면 빈 포트를 쓴다. |

세 서버는 공통 검사로 Host 한 개를 요구한다. 호스트 이름을 대소문자 구분 없이 정확히 비교하고 유효한 포트 표기는 비교에서 제외한다. 누락·중복·형식 오류·허용 목록 밖 Host는 라우팅 전에 400이다. 점검은 HTTP 상태와 본문 바이트 수를 출력하고 모든 응답이 200일 때 성공한다.

## 하네스 서버와 저장소

서버는 127.0.0.1에 바인딩한다. `HARNESS_ALLOWED_HOSTS`를 생략하면 `localhost,127.0.0.1`을 사용한다. Host 형식과 허용 여부는 `gateway.host_check`가 판정한다. 등록 경로의 미허용 메서드는 §3.4의 405와 `Allow`를 반환한다. HTTP 본문은 길이를 검사한 뒤 최대 4096바이트만 읽는다. 요청 접근 로그를 생략하며 처리 오류 로그는 고정 문구를 사용한다.

`RunStore(workdir)`는 생성 시점에 코어와 감사 모듈을 불러오고 시드 42와 주인 수 3으로 실행을 시작한다. 초기화는 호출자가 제공한 디렉터리 아래에 새 실행을 만든 뒤 교체하고 이전 실행 디렉터리를 정리한다. 서버는 잠금으로 저장소 요청을 직렬화한다. API는 코어 결과를 정렬된 JSON으로 전달한다. 감사 응답은 공개 행과 요약을 `rows` 및 `summary`에 담는다. 현재 작업 트리의 코어와 감사 모듈 연결은 계약에 따른 모의 구현으로 확인했다. 실제 모듈과 빌더를 포함하는 시연 점검은 설계 메모의 병합 뒤 통합 단계에서 수행한다.

`gateway/gateway` 제품 코드는 수정 범위 밖이다. 이 변경은 변이 검사 대상이 아니며 변이 단계는 실행하지 않았다.

## 모의 서버 HTTP 실측

`/home/box/gate-venv-t/bin/python -m web.harness.server --mock --port 0`을 기동했다. 같은 연결 상태로 시작하도록 순서 안에서 초기화했으며 각 행의 요청을 두 번 수행해 상태 코드, 헤더와 본문 바이트를 비교했다. 정적 파일의 성공 응답은 임시 디렉터리를 연결한 별도 모의 서버에서 측정했다. 두 자식 서버는 각각 기동한 PID로 종료하고 회수했다.

| 메서드 | 경로 | 입력·조건 | 상태 | 본문 바이트 | 두 응답 |
| --- | --- | --- | ---: | ---: | --- |
| GET | `/plaza/` | 임시 HTML | 200 | 86 | 일치 |
| GET | `/plaza/static/harness.js` | 미배치 파일 | 404 | 21 | 일치 |
| GET | `/plaza/api/state` | 시작 상태 | 200 | 91 | 일치 |
| POST | `/plaza/api/attach` | 유효한 본문 | 200 | 147 | 일치 |
| POST | `/plaza/api/advance` | 단계 진행 | 200 | 31 | 일치 |
| POST | `/plaza/api/confirm` | 확인 요청 | 200 | 45 | 일치 |
| GET | `/plaza/api/audit` | 행과 요약 | 200 | 64 | 일치 |
| POST | `/plaza/api/reset` | 초기 상태 | 200 | 91 | 일치 |
| POST | `/plaza/api/attach` | 잘못된 JSON | 400 | 24 | 일치 |
| POST | `/plaza/api/confirm` | 잘못된 필드 타입 | 400 | 24 | 일치 |
| GET | `/plaza/missing` | 미등록 경로 | 404 | 21 | 일치 |
| GET | `/plaza/static/%2e%2e/api.py` | 정적 경계 | 404 | 21 | 일치 |
| GET | `/plaza/api/advance` | 허용 메서드 POST | 405 | 30 | 일치 |
| PATCH | `/plaza/api/state` | 허용 메서드 GET | 405 | 30 | 일치 |
| POST | `/plaza/api/advance` | 본문 4097바이트 | 413 | 26 | 일치 |
| POST | `/plaza/api/advance` | 본문 4096바이트 | 200 | 31 | 일치 |
| GET | `/plaza/api/state` | 허용 목록 밖 Host | 400 | 24 | 일치 |
| POST | `/plaza/api/reset` | 잘못된 길이 | 400 | 31 | 일치 |
| GET | `/plaza/static/harness.js` | 임시 자료 | 200 | 8 | 일치 |

`--mock --check` 두 번의 표준 출력은 모두 `GET /plaza/api/state 200 91` 한 줄이었고 종료 코드는 0이었다.

## 변경 커밋

| 커밋 | 범위 |
| --- | --- |
| `7bb77753d929341825fc420c8534a665b3016f82` | 보고서 초안 |
| `b3ac3ca41377564bb22ab644f4093cb739ebfaef` | API와 실행 저장소 |
| `ffb835d61740efea08a71f15ae0ec0c4431fe1b4` | 루프백 서버와 점검 |
| `5da5a3d23cfdb8ab82793ce734e8a95feca5dd13` | 모의 연결 레코드와 오류 로그 |
| `f8e0c51f96c47af97024929501a59ba3c9c4112a` | LIVE-P573 정의와 시험 |
| `38709ea38fabaec4cdc72db73fa8a3f8d11a1f51` | 계약 모듈 연결과 판정 전달 시험 |
| `1ef7c634f41432064984eb8eef3b27772a60fd58` | 모의 서버 HTTP 실측 기록 |
| `ba2bfeabc12b60e6538aafa85b6c62e9a195af13` | 모의 상태 스냅샷 |
| `c3534867fa3ee4cd4aabec9c3da6e1278bffcd1d` | 실행 디렉터리 권한 및 최종 구현 SHA |

## 시험 결과

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness -q -n 4` | 최종 구현에서 15개 통과 |
| `/home/box/gate-venv-t/bin/python -m pytest web -q -n 4` | 181개 통과, 기존 LIVE-P492 1개 실패 |
| 같은 웹 명령에 `--deselect web/tests/test_host_reject_contract.py::test_live_p492_host_reject_contract` 추가 | 181개 통과, 1개 제외 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py` | 두 문서 검사 통과, 종료 코드 0 |
| `test_m1_recording_roots_repeat`, `test_s1_p19_q94_roots_unchanged_by_c16`, `tests/live/test_official_roots.py` | 시드 42로 실행한 두 M1 기록에서 18단계와 감사 루트 일치, 공식 S1~S3 및 q94 루트 검사 통과 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 통과 1624개, 건너뜀 1개, 예상 실패 29개, 실패 0개 |
| `git diff --check c9b1044` | 통과 |

LIVE-P492는 빌더가 `Server.run()`으로 127.0.0.1:8765에 바인딩하려다 이미 사용 중인 포트에서 종료 코드 3을 냈다. 시험의 모의 처리는 `uvicorn.run`에 걸려 있다. 시작 커밋 `c9b1044`를 별도 임시 디렉터리에 풀어 같은 시험을 실행했으며 같은 바인딩 오류를 재현했다. 빌더와 기존 웹 시험은 수정 범위 밖이므로 전체 웹 시험 통과 기준은 미충족이다.
