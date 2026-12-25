보안 감사 대상

- `web/chat/server.py`의 자체 HTTP 점검과 서버 종료 경로를 확인한다.
- `web/chat/tests/test_check_flag.py`의 종료 코드, 출력 형식과 재현성 시험을 확인한다.
- `web/chat/README.md`의 옵션 설명을 확인한다.
- `security/properties.md`의 LIVE-P543 정의와 시험 노드 연결을 확인한다.
- `handoff/q702-report.md`에 실행 결과와 커밋을 기록한다.

작업 시작 시 `integration/r21`은 `7711c44c2818654315bcb226cf920002f5461f1f`다.
`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b725dbc8b5d7aa02f86767234a83cd8fbce6eef3`다.

## 점검 방식

`--check`는 `127.0.0.1`에 바인드한다. `CHAT_PORT`를 생략하면 운영체제가 빈 포트를 배정하며, 값을 주면 해당 포트에 바인드한다. 요청은 기존 Host 검사와 GET 핸들러를 통과한다. 점검 모드에서는 정상 기동의 시나리오 사전 로드와 요청 로그를 생략한다. 두 GET을 마치면 서버 루프를 종료하고 소켓을 닫는다.

## 실제 실행

저장소 루트에서 `/home/box/gate-venv-t/bin/python web/chat/server.py --check`를 실행했다. 기본 환경에서는 `CHAT_PORT`, `CHAT_ALLOWED_HOSTS`, `MESH_BUNDLE`을 비웠다. 각 출력 표기의 `\n`은 줄바꿈 바이트다.

| 실행 | 종료 코드 | 표준 출력 | 표준 오류 |
| --- | --- | --- | --- |
| 기본 환경 1회 | 0 | `GET / 200 3551 bytes\nGET /api/health 200 11 bytes\n` | 0바이트 |
| 기본 환경 2회 | 0 | `GET / 200 3551 bytes\nGET /api/health 200 11 bytes\n` | 0바이트 |
| `CHAT_ALLOWED_HOSTS=chat.example` | 1 | `GET / 400 24 bytes\nGET /api/health 400 24 bytes\n` | 0바이트 |
| 루프백 리스너가 점유한 포트를 `CHAT_PORT`로 지정 | 1 | 0바이트 | `--check: 포트 사용 중\n` |

정상 두 실행의 표준 출력과 표준 오류를 각각 바이트 단위로 비교했다. 모두 일치했으며 표준 출력의 SHA-256은 `c65606bf511945b4e9d7a24cb0d910626e0fafd781b2d1f9e33ff47849b8caa0`다.

## 시험과 범위

| 실행 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest web/chat -q -n 4` | 110개 통과, 종료 코드 0 |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 117개 통과, 종료 코드 0 (`-o addopts=`로 집계 표시) |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_web_ports_docs.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -o addopts= -q -n 4` | 118개 통과, 종료 코드 0 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` 1차 | 1606개 통과, 3개 실패, 1개 건너뜀, 예상 실패 29개, 종료 코드 1 |
| 같은 전체 게이트 2차 | 1608개 통과, 1개 실패, 1개 건너뜀, 예상 실패 29개, 종료 코드 1 |
| 시작 기준에서 문서 공백과 M5-C 시험 재실행 | 문서 공백 실패, M5-C 통과, 종료 코드 1 |
| `git diff --check 7711c44 HEAD` | 종료 코드 0 |

기준과의 파일 차이를 확인했다. M1 18단계 감사 루트와 공식 S1~S3 핀 파일, 기존 시험의 변경은 0건이다. 새 시험 세 개를 LIVE-P543에 연결했다. 변경 범위에 `gateway/gateway` 제품 코드가 없어 변이 검사는 불필요하다.

1차 게이트에서 기본 포트 문서 시험이 점검용 포트 0을 상시 서버 기본값과 함께 집계했다. 점검용 환경 변수 조회와 포트 파싱을 분리한 뒤 기본 포트 문서 시험이 통과했다. 1차에서 M5-C의 공용 노드가 기동 중 종료됐으며 2차에서 해당 시험이 통과했다. 2차의 유일한 실패는 `test_live_p519_docs_whitespace`다. `handoff/builder-deploy-checklist-run.md` 63행과 68행의 줄 끝 공백이 시작 기준에서도 재현됐다.

기능 변경이 모두 포함된 커밋은 `a2bd5da5bc1c8c31a4f39c9bf8bd7bb39af4943c`다. 시험과 속성 정의는 선행 커밋 `e27dc3f`에 포함됐다.
