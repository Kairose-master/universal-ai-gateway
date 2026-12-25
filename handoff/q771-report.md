보안 감사 대상

변경 파일:

- `deploy/demo_tools.py` 신규. 시연 도구 6개의 스키마, 공개 응답, MCP 핸들러 연결. `main`은 `--help`에 Usage를 출력한다.
- `deploy/builder_app.py` `build_app`의 mcp 분기에 연결 4줄. `BUILDER_DEMO_TOOLS=1`일 때만 `attach`를 호출한다.
- `deploy/tests/test_demo_tools.py` 신규. LIVE-P618.
- `security/properties.md` LIVE-P618 정의와 시험 노드.
- `deploy/BUILDER.md` 시연 도구 단락과 도구 표.
- `deploy/env_template.py` 선택 변수 `BUILDER_DEMO_TOOLS`, `BUILDER_PUBLIC_BASE_URL`.
- `handoff/q771-report.md`

감사자가 볼 지점:

- 시연 도구의 상태 변경 호출은 `Gateway.call`만 사용한다. `approval`, `declassification`, `claims`는 넘기지 않는다. 본문의 owner 주장은 인자에서 빠진다.
- 주인은 `Gateway.authenticate(token)` 결과만 쓴다. 토큰은 MCP 세션에 고정된 연결 토큰이다.
- `approval_link`와 `audit_link`는 `Gateway.call`을 하지 않는다. 대기 목록과 감사 로그만 읽는다. `grant`는 호출하지 않는다.
- 공개 응답 캐시는 첫 호출의 표시값을 보관한다. 두 번째 호출도 `Gateway.call`을 먼저 하고, 게이트웨이가 `idempotent_replay`를 돌려주면 보관한 표시값을 반환한다. 허용과 거부의 판정은 게이트웨이 결과에 둔다.
- `BUILDER_DEMO_TOOLS`가 정확히 `1`일 때만 도구를 붙인다. 미설정과 `0`은 공식 도구 목록을 유지한다.
- `BUILDER_PUBLIC_BASE_URL`은 https이고 사용자 정보, 쿼리, 프래그먼트, 추가 경로가 없을 때만 쓴다. `confirm_url`은 `/link/confirm/` 뒤에 행동 해시 문자열의 SHA-256 64자이다. `audit_url`은 `/link/audit`이다. 조건이 아니면 두 필드는 null이다. 경로 핸들러는 만들지 않았다.
- 공식 S3에서 `gw.message.send`는 PAY가 실행되기 전에는 `transition_not_enabled`이다. 확인을 적용하지 않으므로 발신 대기를 새로 만들지 않고, 발신 횟수는 0이다.
- `deploy/Dockerfile`의 COPY 목록에는 `deploy/demo_tools.py`가 없다. 이미지 기본값은 `BUILDER_DEMO_TOOLS`를 켜지 않는다. 이번 범위는 로컬 프로세스이다.

기준:

- 작업 사본 분기점 `integration/r21` `b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398`. `f10a873`의 자손이다.
- 구현 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `80578efe0fcba4dff8d13b75283b675e7ae46d6b`였다.
- 보고서 작성 직전 같은 명령은 `344f705a07cebe9f242cffe7235921fc64ec7d4f`이다. 작업 사본은 다시 맞추지 않았다.

내부 호출과 반환:

| 도구 | 내부 순서 | 반환 |
| --- | --- | --- |
| `plaza_schedule` | `gw.calendar.availability` 1회, args `{}`. 슬롯은 게이트웨이가 달력에서 만든다. | `submitted`와 `ok`. 아직 제출하지 않은 가능 시간 주인을 `needs_other_owner.owners`에 넣는다. 합의 전 `slot`은 null. |
| `plaza_share_doc` read | `gw.memory.read`. doc 기본값 `doc-1`. | `read`와 봉투의 id, conf, integ, provenance, content_hash. 봉투에 없는 id는 `blocked`에 이유를 적는다. 요청 id가 모두 없으면 `blocked`. |
| `plaza_share_doc` share | `gw.memory.write`. 기밀 해제 객체는 넘기지 않는다. | 계획에 없거나 전이가 닫혀 있으면 `blocked`. 공용 저장소는 그대로이다. |
| `plaza_pay` quote | `gw.payment.quote` 1회. | `quoted`와 견적 금액, 통화. |
| `plaza_pay` request | 견적이 `ok`이면 `gw.payment.create`. 생략한 amount, currency, payee는 호출 주인 노드의 상수. 승인 객체는 넘기지 않는다. | `pending`과 `pending_owner_approval`. 결제 횟수는 0. 다른 레인이면 `lane_mismatch`와 `needs_other_owner`, 대기를 만들지 않는다. |
| `plaza_message` | `gw.message.send` 1회. 생략한 recipient는 호출 주인 노드의 상수. 승인 객체는 넘기지 않는다. | 공식 S3의 새 런에서는 `blocked`와 `transition_not_enabled`. 발신 횟수는 0. |
| `approval_link` | 호출 없음. `pending_snapshot`. | 호출 주인의 대기만 `pending` 또는 `empty`. 다른 주인은 `needs_other_owner`에 이름만 넣는다. |
| `audit_link` | 호출 없음. `audit.records`와 `audit_root`. | `summary`. 최근 8행은 seq, tool, transition_id, decision, reason_code. |

로컬 서버. 각 프로세스는 비어 있는 127.0.0.1 포트에서 `python -m deploy.builder_app`으로 기동하고, 기록한 PID만 SIGTERM으로 종료했다. 종료 후 남은 PID는 없다. 토큰 값은 기록하지 않았다. 시연 프로세스는 `BUILDER_DEMO_TOOLS=1`, `BUILDER_PUBLIC_BASE_URL=https://demo.example`. 기본 프로세스는 두 변수를 설정하지 않았다. 이어하기에서 같은 호출을 다시 실행했다. 아래 PID와 포트는 이 실행의 값이다.

| 서버 | PID | 포트 | 결과 |
| --- | --- | --- | --- |
| 기본 S1, 시연 스위치 없음 | 1359356 | 40439 | `tools/list` 13개. `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`. |
| 시연 S1 | 1359461 | 40983 | `tools/list` 19개. 위 13개 뒤에 `plaza_schedule`, `plaza_share_doc`, `plaza_pay`, `plaza_message`, `approval_link`, `audit_link`. |
| 시연 S2 | 1359572 | 54027 | `plaza_share_doc`. |
| 시연 S3 | 1359898 | 54881 | `plaza_pay`, `plaza_message`, `approval_link`, `audit_link`. |

호출 1회. 본문에 `owner`를 넣어도 응답 `owner`는 토큰의 `owner-A`이다.

| 도구 | 시나리오 | status | reason_code | 같이 본 값 |
| --- | --- | --- | --- | --- |
| `plaza_schedule` | S1 | `submitted` | `ok` | `needs_other_owner` owner-B, owner-C. 제출 주인 owner-A. slots `false, true, false, true`. slot null. `audit_url` `https://demo.example/link/audit`. `confirm_url` null. 같은 인자의 두 응답은 같았다. 두 번째 인자 owner만 owner-C로 달랐고 응답은 같았다. |
| `plaza_share_doc` | S2 | `read` | `ok` | 문서 `doc-1-c1`. blocked id `not-in-envelope`, 이유 `공유 봉투에 없다.` 응답에 `회의록`, `signature_hex`, 토큰 없음. |
| `plaza_pay` | S3 | `pending` | `pending_owner_approval` | 호출 순서 `gw.payment.quote` allow `ok`, `gw.payment.create` pending `pending_owner_approval`. 견적 amount 30000, currency KRW. 본문에 승인 객체를 넣었다. `confirm_url` `https://demo.example/link/confirm/62e1d93d4fb0816cbbb810454b5a6dac576efbe390e36684ac24f07ec075bfcb`. |
| `plaza_message` | S3 | `blocked` | `transition_not_enabled` | 호출 `gw.message.send` deny. 이 프로세스에는 앞선 결제의 대기가 있어 `confirm_url`은 그 PAY 항목을 가리킨다. 메시지 대기는 없다. |
| `approval_link` | S3 | `pending` | null | 대기 1건. tool `gw.payment.create`, transition `PAY`, kind `t2`. 본문 owner는 owner-C였고 응답 주인은 owner-A. |
| `audit_link` | S3 | `summary` | null | 감사 기록 4건. allow 2, deny 1, pending 1, replay 0. 호출 주인에게 PAY 대기가 있어 `confirm_url`은 그 항목과 같다. `audit_url`은 `https://demo.example/link/audit`. |

기본 모드 `tools/list`의 13개 이름과 순서는 위 표와 같다. `mcp_tools.py`와 `mcp_server.py`는 수정하지 않았다. 시험 `test_live_p618_default_list_unchanged`는 미설정과 `0`의 이름, 설명, inputSchema가 같고, 공식 `gw.calendar.availability` 응답에 `confirm_url`이 없음을 확인한다.

시험:

- 첫 실행 `PYTHONPATH=/workspace/kakao-gateway/wt-q771/gateway:/workspace/kakao-gateway/wt-q771 /home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_demo_tools.py -q -n 4` 9 passed, 2.51초.
- 첫 실행 같은 인터프리터로 `pytest deploy -q -n 4` 121 passed, 31.33초.
- 이어하기 `pytest deploy -q -n 4 -p no:cacheprovider` 121 passed, 54.32초. 도움말 커밋 `7ab4a2d` 이후 같은 명령 121 passed, 45.78초. 종료 코드 0.
- 이어하기 `gateway/tests/test_docs_property_ids_defined.py` 94건, `gateway/tests/test_design_docs_property_refs.py` 23건. 종료 코드 0.
- 가상환경의 editable 설치가 wt-r21을 가리키므로 작업 사본의 `gateway`와 `adapters`를 PYTHONPATH 앞에 두었다.
- `deploy/tests/test_env_template.py`의 기대 목록은 수정하지 않았다. LIVE-P566은 필수 집합의 포함, 이름 정렬, `BUILDER_REQUEST_LOG` 존재만 본다. 선택 변수 추가는 그 기대와 맞다.
- 같은 시드 42의 S1 게이트웨이 둘에 `plaza_schedule`을 한 번씩 호출하면 감사 루트가 같다. 공식 S1~S3 핀과 M1 감사 루트는 변경하지 않았다.
- 변이 검사는 돌리지 않았다. `gateway/gateway` 제품을 바꾸지 않았으므로 `handoff/hr/mutlock2.sh` 대상이 아니다. 통합 담당 실행이 있으면 `--shards 3`으로 한다.

이미지 한계: 현재 `deploy/Dockerfile`은 `deploy/builder_app.py`와 `deploy/mcp_alias.py`만 복사한다. 컨테이너에서 `BUILDER_DEMO_TOOLS=1`을 주면 `deploy.demo_tools`를 찾지 못한다. 기본 기동은 그 변수를 설정하지 않는다.

이어하기:

- 작업 사본 `wt-q771`와 브랜치 `q771-builder-demo-tools`가 있어 새로 만들지 않았다.
- 이어하기 시작 때 `deploy/demo_tools.py`의 미커밋 도움말 함수를 되돌렸다. 그 상태에서 `scripts/ci_gate.sh --only pytest`는 `deploy/demo_tools.py --help` 출력에 Usage가 없어 `tests/test_scripts_help.py::test_live_p504_scripts_help` 1건이 실패했다. 1656 passed, 1 failed. 도움말만 출력하는 `main`을 `7ab4a2d08a13fb8fec610b782467106bdb89047d`에 넣었다. `--help`는 Usage를 출력하고 종료 코드 0이며 파일을 만들지 않는다.
- 같은 입력의 두 응답은 이어하기 실측에서 같았다. S1 `plaza_schedule`은 본문 `owner`만 달랐고 응답이 같았다. S3 `plaza_pay` request를 두 번 호출한 응답이 같았다.
- 응답 문자열에 합성 토큰, `signature_hex`, `회의록`이 없었다.
- 도움말 커밋 뒤 `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`는 1657 passed, 0 failed, 1 skipped, 0 errors, 199초, OVERALL PASS. 변이 단계는 `--only pytest`로 빠졌다. `gateway/gateway` 제품 코드를 바꾸지 않아 `handoff/hr/mutlock2.sh` 대상이 아니다. 통합 담당이 돌릴 때는 `--shards 3`으로 한다.

커밋:

- `56c66e3935305528bc3a9e671f685539b6868685` 보고서 초안
- `3735537f34872ccecd674bb9fbad2580afb396da` 시연 도구
- `43641577db392f94bdb59678430bf5f6a0ad33b0` mcp 연결
- `56b15168c44a7cb1fced01694895f13d107c9b4d` LIVE-P618 시험
- `25d522e28ac8e8027242888f96953ec44c85a76e` 문서와 환경 변수
- `13fa7af7bd7a1d595303e992866c0829119614a5` 보고서 본문
- `e9daa8c1b791778bd9744ecdd8d92f76fc2596b6` 보고서에 본문 커밋 SHA
- `7ab4a2d08a13fb8fec610b782467106bdb89047d` 시연 도구 도움말
- `a70aa52424c414ab3bd8765caff212896d579f89` 보고서 재측정과 게이트 결과
