# review-send: feature/real-send-connector (71dc7b4)

**대상:** `feature/real-send-connector` = `71dc7b4b3e73cf42668f2bd5e4842b6fa1008aad` ("Add opt-in LIVE mail connector scaffold")
**검토일:** 2026-12-02 (KST), 검토자: Kakao_보안검증 (executor)
**상태:** 미커밋. 읽기 전용 검토 + 검토·테스트 파일만 작성.

## 0. 판단

**조건부 가 (조건 3개). 보안 결함으로 병합을 막을 건 없다. 다만 지금 SHA 그대로 main에 ff할 수는 없다.**

- 이 커밋은 **어떤 설정에서도 실제 발송을 하지 못한다.** `MailConnector._deliver`(`gateway/mail.py:43-45`)가 무조건 `RuntimeError("mail transport unavailable")`를 던지고 네트워크 코드가 없다. `GATEWAY_MAIL_LIVE_SEND=1`을 켜도 마찬가지다.
- 게이트·허용 목록·T2 승인·`low_integrity_t2`·감사 결합은 주장대로 동작한다(§3~§5). 높음 0, 중간 0(현재 코드 기준), 중간 1(전송 연결 시 잠재), 낮음 5, 정보 3.
- 조건:
  1. **병합 기준 SHA를 다시 잡을 것.** 이 브랜치는 `98abf68`(r10) 위에 있고, r11(`c670abb`)과 `gateway/gateway/live.py`·`tests/live/test_live_review2.py`에서 **충돌**한다. ff 불가. 아래 §6의 시험 병합(내 해소, 미커밋)은 충돌이 사소했고 통과했지만, 개발총괄이 만든 실제 병합 SHA는 별도로 확인해야 한다.
  2. **실제 전송 함수를 붙이기 전**에 F1(불확실 응답 재전송), F3(감사 구분), F4(예외·로그 자격증명)를 해소할 것. 이 브랜치의 병합 조건은 아니다. 전송 연결 브랜치의 병합 조건이다.
  3. 공격 테스트 `test_attacks_send.py`(§7)를 `tests/live/`에 옮기고, 테스트 전역에서 `GATEWAY_SEND_CONNECTOR`·`GATEWAY_MAIL_*`를 지울 것(F6).

주장 대 실측(전부 직접 재현):

| 주장 | 실측 |
|---|---|
| merge-base 98abf68, 커밋 1개 | **일치.** `git merge-base` = `98abf68478b041f2c0253f79847deabce5937054`. `98abf68..71dc7b4`는 71dc7b4 하나. 변경 4파일 +125/−0(`docs/deploy.md`, `gateway/live.py`, `gateway/mail.py` 신규, `tests/live/test_live_review2.py`) |
| 605 tests | **일치.** 98abf68 = 602, 71dc7b4 = 605 passed. 늘어난 3개는 새 테스트 3개(기존 테스트 삭제·수정 0, diff는 추가만) |
| env 게이트 + 허용 목록 + 기본 dry-run | **일치.** 단 §2의 "초기화 시점 한 번 읽기" 조건 |
| 실제 발송은 확인 전까지 막힘 | **더 강하다.** 확인 여부와 상관없이 이 커밋에서는 발송 자체가 불가(`_deliver`가 항상 예외). 오너 T2 승인 없이는 `_commit_effect`까지 가지도 못함 |

## 1. 수치

환경: 모든 실행을 `unshare -rn`(네트워크 네임스페이스, 외부 통신 불가) + `env -i`(실제 자격증명 제거, 가짜 값만)로 했다. 연결 토큰·서명키는 conftest의 합성 값. `/workspace/kakao-gateway-secrets/`, `old-git.tar`는 열지 않았다. 작업 트리: `/tmp/gw-review15/wt`(71dc7b4), `wt-base`(98abf68), `wt-merge`(시험 병합). 개발 저장소 `/workspace/kakao-gateway/gateway`에는 이 브랜치가 없어서 로컬 사본(`/tmp/q96` 클론)에서 객체를 받아 `/tmp/gw-review15/base`를 만들고 거기서 `git worktree add`로 만들었다. 전체 SHA는 `git cat-file`로 확인했다.

| 항목 | 결과 |
|---|---|
| pytest 98abf68 | 602 passed |
| pytest 71dc7b4 | **605 passed** |
| 테스트 약화(98abf68..71dc7b4) | 없음. 테스트 파일 변경은 +55줄(새 테스트 3개) / −0 |
| gitleaks | git `98abf68..71dc7b4` 0건, git `--all`(43 커밋) 0건, dir(워크트리 전체) 0건, dir(`gateway/`, 저장소 설정) 0건. 양성 대조: 가짜 AWS 키·가짜 `private_key_hex`·가짜 `tok_` 파일 3건 → **3건 검출** |
| S1~S3 v3 루트 | `test_official_roots.py` 10회 반복 × 3, 통과(27183bff…, 5a57d162…, 3f48bae7… 고정값과 일치) |
| 기본 e2e audit_root | 10/10 `sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374` |
| 보증 e2e audit_root | 10/10 `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006` |
| flow_audit_root 기본/보증 | 10/10 `de13882d…225` / 10/10 `2771a152…2ee` (r10과 같음) |
| pay-ext audit_root | 10/10 `sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0` (r10과 같음) |
| 기존 변이 러너 | **88/90 검출.** 생존 N-E2, N-E8c (기존 동등 판정 그대로). 러너 사본 md5 `57237e0dbe53785efe26e384abaf9c21`(원본과 같음), 결과 `security/live-regression/mutants/mutants-send-71dc7b4.json` |
| 새 공격 테스트(`test_attacks_send.py`) | **118 passed**, 모든 시험에서 네트워크 진입점 호출 0회 단언. 브랜치+공격 합계 723 passed |
| 새 변이 12개(발송 코드 한정, `/tmp/gw-review15/mut_send.py`) | 공격 테스트가 11개 검출, 생존 1개(S10, 동등). 개발 테스트만으로는 6개만 검출 |

e2e 세 예제는 메일 env 없이 돌렸으므로 모의 메신저 경로다. 이 브랜치가 기본 경로를 건드리지 않았다는 증거다. 루트가 하나도 바뀌지 않았다.

## 2. 발송 게이트 (`gateway/mail.py:20-28`, `gateway/live.py:97-99`)

- **커넥터 선택:** `os.environ.get("GATEWAY_SEND_CONNECTOR") != "mail"`이면 None, 정확히 `"mail"`만 선택된다. `Mail`, `MAIL`, ` mail`, `mail `, `mail\n`, `mails`, `smtp`, `1`, 빈 값, `mail,mock`은 전부 모의 메신저로 떨어진다(조용히, 경고 없음 → F7).
- **발송 스위치:** `GATEWAY_MAIL_LIVE_SEND == "1"` 정확 일치. `true`, `TRUE`, ` 1`, `1 `, `01`, `11`, `yes`, `on`, 빈 값, `0`, 전각 `１`, 아랍-인도 `١`, `1\n`, `+1`, `1.0` **모두 꺼짐**(16개 파라미터 시험).
- **기본값:** env 없음 → 모의 메신저. `CONNECTOR=mail`만 → `live_send=False`. dry-run.
- **읽는 시점:** `LiveGateway.__init__`에서 **한 번**. 생성 뒤에 `LIVE_SEND=1`, 다른 수신자, 다른 커넥터로 env를 바꿔도 이미 만든 게이트웨이는 그대로 dry-run이다(시험으로 확인, 전송 스텁 0회). 반대로 켜진 게이트(생성 시 `1`)를 런타임에 env로 끌 수는 없다. 끄려면 재기동. 판단식이 호출 시점이 아니라 초기화 시점인 건 안전한 쪽이다.
- **DEMO_MODE:** `prepare_unbound_gateway`는 `DEMO_MODE=1`이면 ValueError, `LiveGateway(demo_mode=True)`도 ValueError. 공식 `prepare_gateway("S3")`는 메일 env를 보지 않고 모의 메신저를 쓴다. 상호작용 없음.
- **dry-run은 네트워크를 안 건드린다.** 승인 뒤 실행 구간에서 소켓 connect/DNS/httpx/urllib/http.client/smtplib 진입점 0회(스텁+카운트), `GATEWAY_MAIL_API_KEY`는 env 읽기 0회(`os.environ`을 감시 객체로 바꿔 확인), `_deliver` 0회, `connectors.message.count == 0`. 인증·DNS도 없다.
- **진짜 `_deliver` 본문:** 스텁으로 바꾸지 않고 `LIVE_SEND=1`로 실행 → 즉시 RuntimeError, 발송 카운트 0, 네트워크 0.

## 3. 허용 목록

- **출처:** 서버 env `GATEWAY_MAIL_RECIPIENTS`(쉼표 구분)뿐. IR의 추가 필드(`allow`, `recipients`, `allowlist`), 호출 인자의 추가 키(`allow`, `env`), MCP 도구로는 못 바꾼다(도구 목록에 mail/env/allow/connector 이름 없음, 추가 필드는 적재 거부·`args_not_in_plan`). 쓰기 권한은 서버 프로세스의 환경을 정하는 운영자에게만 있다.
- **파싱(`mail.py:24-26`):** 각 항목을 `strip()` 후 `_MAILBOX.fullmatch`. 통과 못 하면 **조용히 버려진다**. 시험: `Name <ops@example.com>`, `a@b.co;c@d.co`, `*@example.com`, 빈 항목, 개행이 낀 항목, `À…`, `q@é.com`은 모두 버려지고 `qa@example.com`과 `OPS@Example.Com`만 남음. 비면 전부 거부(fail closed, 4가지 빈 설정 확인).
- **비교(`mail.py:30-31`):** `isinstance(str) and in frozenset`, **대소문자·공백까지 정확 일치.** `QA@example.com`, `qa@EXAMPLE.com`, 앞뒤 공백/탭, `qa+tag@…`, 후행 점, `qa@@…`, `evil@evil.com@example.com`, `qa@example.com@evil.com`, `Name <…>`, `<…>`, 따옴표, 쉼표·세미콜론·공백으로 이은 여러 수신자, `qa@[127.0.0.1]`, `mock-room-A`, 빈 값·공백만 → 전부 거부. 39개 변형.
- **개행·유니코드:** CRLF/LF 헤더 인젝션(`\r\nBcc:`), `%0d%0a`, NUL, U+2028, U+200B, U+202E(방향 제어), 전각 `ｑ`, 키릴 `а`(로컬·도메인 양쪽), 문장부호 `。`는 **IR 적재 단계에서 `schema_violation`**(인쇄 가능 ASCII만 허용하는 기존 검증기), 그 밖(공백·쉼표 등)은 호출 단계 `args_not_in_plan`. 허용 목록이 두 겹 중 둘째다. 승인 요청(pending)조차 생기지 않는다.
- **CC/BCC/본문 계열:** 이 도구의 인자 계약은 `{"recipient"}` 하나(`live_plan.py:87`). `body`, `subject`, `cc`, `bcc`, `to`, `attachments`, `headers`, `reply_to`, `html`, `text`를 넣으면 적재 거부, 호출은 `args_not_in_plan`(10개). **CC/BCC로 수신자를 늘리는 경로가 없다.**
- **IR 상수와 호출 인자:** 둘 다 허용 목록 안이어야 하고, 둘이 같아야 한다(`check_fire`가 고정 인자를 이미 대조). 목록 밖 상수는 호출 인자가 허용 주소여도 거부. `live.py:314-315`의 IR 상수 재검사(변이 S10)는 `check_fire`와 겹치는 중복 방어라 제거해도 결과가 같다(동등).
- 열린 부분: 로컬 파트에 `%`가 허용된다(`_MAILBOX`). 운영자가 `victim%evil.com@relay.example.com`을 목록에 넣으면 일부 MTA가 퍼센트 해킹으로 해석한다. 운영자가 쓴 값이라 위험은 낮지만 정규식에서 `%`를 뺄 것을 권한다(F7).

## 4. 게이트웨이 불변식과의 결합

- **T2 승인:** 승인 전 호출은 `pending_owner_approval`, 전송 스텁 0회. `grant` 자체도 전송하지 않는다. IR이 `risk_tier`를 `T0`/`T1`/`t2`/빈 값/None/`T3`로 적어도 IR 파싱이 `ValueError`로 막는다(전이 도구가 `T2`로 고정). 다른 행동 해시의 승인은 `approval_action_hash_mismatch`. 오너가 아닌 키의 서명은 거부.
- **방어 겹침:** `LiveGateway._commit_effect`(`live.py:298-302`)가 `cap.kind == "t2"`, `cap.approver_id == call.owner`, `cap.action_hash == call.action_hash`를 다시 확인한다. 정책 단계를 우회해 직접 부르면 RuntimeError, 전송 0회. 개발 테스트는 이 가드를 지워도 통과하지만(S8 생존) 내 테스트는 잡는다.
- **승인 1건 = 발송 최대 1회:** 같은 키 재호출은 `idempotent_replay`, 다른 키는 승인을 새로 받아야 하며 계획의 MSG 전이가 이미 소진돼 거부. 스텁 호출 총 1회.
- **`low_integrity_t2`:** 계획에 `gw.browser.act`(외부 읽기, LOW)를 앞세우고 오너가 승인해도 `low_integrity_t2`, 전송 0회.
- **행위자·계획:** `owner-B`, `owner-C`, `orchestrator`가 owner-A 레인의 발신을 부르면 거부. 계획 미적재 호출 거부.
- **우회 경로 없음:** 커넥터를 직접 부르는 MCP 도구·CLI·스크립트는 없다. `grep`상 `connectors.message.execute`는 `enforce.py:843` 한 곳뿐이고 스크립트는 카운터만 읽는다. 이름 변형(`gw.mail.send`, `gw.email.send`, `mail.send`, `smtp.send`, `gw.connector.send`, `gw.msg.send`, `gw.message.execute`, `http.post`, `fetch.get`, `browser.navigate`, `gw.message.send\n`)은 모두 거부 또는 입력 오류.
- **본문의 HIGH 데이터(No Write Down):** 이 도구에는 본문·제목이 **없다**(인자는 `recipient` 하나, 커넥터 payload는 IR 상수뿐). 따라서 이 커밋에서는 HIGH/L3 데이터가 발송물에 실릴 경로가 없고 No Write Down은 적용 대상이 없다. **본문을 도입하는 커밋이 이 검사를 새로 정의해야 한다**(F8).
- **M7(멱등키 행위자 범위):** 이 브랜치는 r10 기준이라 M7 수정(r11 `_connector_key`)이 없다. 다만 게이트웨이 단계의 멱등 대조(`scope=(actor, lane, run_id, action_hash)`)가 먼저 막아서 `owner-B`/`orchestrator`가 owner-A의 키로 호출해도 발송되지 않는다(시험). r11을 합치면 커넥터 키가 `sha256([run_id, actor, idem_key])`가 된다(§6, F5).

## 5. 발견

| ID | 심각도 | 위치 | 내용 | 재현 |
|---|---|---|---|---|
| F1 | **중간(전송 연결 시 잠재, 현재 도달 불가)** | `enforce.py:537-545`, `mail.py:39-40` | 전송 함수가 "제공자는 접수했는데 응답 타임아웃"으로 예외를 던지면 게이트웨이가 marking·승인 사용 횟수를 되돌린다. 같은 승인으로 **같은 키 재호출이 다시 전송**한다. 감사 레코드도 안 남는다. 중복 방지는 제공자가 멱등키를 지켜주는 데에만 의존한다. 이 커밋은 전송이 없어서 현재는 도달 불가. 반대 방향(전송 성공 뒤 멱등 기록 실패)은 전이가 이미 소진돼 재시도가 `transition_not_enabled`로 거부되는 안전한 쪽이다(중복 없음, 대신 호출자는 발송 여부를 모름) | `test_timeout_after_provider_accepts_allows_resend`, `test_post_send_commit_failure_fails_safe_no_resend` |
| F2 | 낮음 | `mail.py:33-41` | `MailConnector.execute`가 `MockConnector.execute`를 덮어써서 **커넥터 자체의 키 재생(replay)이 없다.** 같은 키로 두 번 부르면 두 번 `_deliver`한다(모의는 1회만 센다). 연결 상태도 `pending`에서 안 바뀐다(`status(key)` 계속 pending). 게이트웨이 멱등 저장소가 막고 있어서 지금은 도달 불가 | `test_connector_has_no_own_replay_unlike_mock` |
| F3 | 낮음 | `enforce.py:_audit`, `mail.py:38,41` | **감사 레코드가 dry-run과 실제 발송을 구분하지 못한다.** 둘 다 `allow/ok`, 같은 `approver_id`, 같은 필드(구분 필드 없음). 커넥터 응답의 `effect: dry_run/executed`는 감사 체인에 안 들어간다. 오너 승인 화면·pending 블록에도 "이 환경은 dry-run/실발송"이라는 표시가 없다. 오너는 같은 서명으로 어느 쪽에 동의했는지 알 수 없다 | `test_audit_cannot_distinguish_dry_run_from_executed` |
| F4 | 낮음(전송 연결 시 잠재) | `connectors.py:26` `mask_secrets` | 마스킹이 데모 카나리 하나만 안다. `GATEWAY_MAIL_API_KEY` 값이 전송 함수의 예외 메시지에 섞이면 **MCP 클라이언트에는 `Internal server error`만 가지만(누설 없음, 감사에도 없음), 서버 로그(트레이스백)에는 그대로 남는다.** 현재 `_deliver`의 메시지는 고정 문자열이라 도달 불가 | `test_credential_in_exception_reaches_server_log_not_client` |
| F5 | 낮음(병합 절차) | 병합 | r11(`c670abb`)과 `live.py`, `test_live_review2.py`에서 충돌(ff 불가). 해소 후 커넥터 키가 `sha256([run_id, actor, idem_key])`로 바뀌는데 `run_id`는 프로세스마다 `secrets.token_hex(32)`(`enforce.py:159`)라 **제공자 멱등키가 재기동 사이에 안정적이지 않다.** 재기동 뒤에는 오너 재승인이 필요하니 실제 위험은 오너 판단에 맡겨지지만, F1·F3와 같이 "이전에 보냈는지"를 오너가 알 길이 없다. LIVE-P23 워크플로가 고정한 `gateway/` 트리(`c1fcc2dc…`)가 이 변경으로 `ef41c840…`로 달라지므로(이 브랜치 단독 기준) 핀 갱신 필요 | §6 |
| F6 | 낮음(테스트 위생) | `tests/` 전체 | 테스트가 앰비언트 `GATEWAY_SEND_CONNECTOR`/`GATEWAY_MAIL_*`를 지우지 않는다. 셸에 `CONNECTOR=mail, RECIPIENTS=qa@example.com, LIVE_SEND=1`이 설정돼 있으면 **605개 중 8개 실패**(수신자 `mock-room-A`가 거부돼서. 닫히는 쪽 실패). 전송 함수가 붙은 뒤 허용 목록이 테스트 수신자와 겹치면 테스트가 실제 발송을 시도할 수 있다 | `GATEWAY_SEND_CONNECTOR=mail GATEWAY_MAIL_RECIPIENTS=qa@example.com GATEWAY_MAIL_LIVE_SEND=1 pytest tests` → 8 failed, 597 passed |
| F7 | 정보 | `mail.py:22,24-26` | (a) `CONNECTOR`에 오타가 나도 조용히 모의 메신저로 떨어진다. (b) 형식이 틀린 허용 목록 항목이 경고 없이 버려진다. (c) `_MAILBOX`가 `%`를 허용한다. (d) 기존 예제 `live-quote-pay-notify.json`의 수신자 `mock-room-A`는 정규식이 영원히 거부하므로 `CONNECTOR=mail`에서는 쓸 수 없다. 모두 닫히는 방향이다 | §3 시험 |
| F8 | 정보 | 설계 | 메시지에 본문·제목이 없다. 지금 형태로는 "이 주소로 신호 하나"만 보낼 수 있다. 본문 도입 시 HIGH/L3 데이터의 No Write Down, 본문의 헤더 인젝션, 본문 해시의 서명 포함을 같이 설계해야 한다 | §4 |
| F9 | 정보 | 테스트 | 개발 테스트만으로는 발송 코드 변이 12개 중 6개(S2 대소문자 무시, S3 `true` 허용, S5 선택 대소문자 무시, S7 `execute` 수신자 재검사 제거, S8 `_commit_effect` 승인 가드 제거, S12 멱등키 미전달)를 못 잡는다. 공격 테스트가 11개를 잡고 S10(동등)만 남는다 | `mut_send.py` |

심각도 기준: 실제 결제·발신·권한 상승으로 이어지는지. **현재 커밋에서 그런 경로는 0건이다.** 중간·낮음의 "잠재"는 전송 함수를 붙인 뒤에 의미가 생기는 항목이다.

## 6. r11 시험 병합 (커밋하지 않음)

`c670abbee10912879162b38c4f51d9dc7233e03e`(r11) 위에 `71dc7b4`를 `git merge --no-commit`으로 합쳤다(`/tmp/gw-review15/wt-merge`). 충돌 두 곳: `live.py` import 줄(`same_database_file` + `MailConnector`)과 `__init__` 순서, `test_live_review2.py` 끝(두 쪽 테스트 추가). 해소: import 둘 다 유지, `MailConnector.from_env()`는 r11의 `super().__init__(…, sqlite_path=…)` 뒤에 적용, 테스트는 양쪽 유지. 결과 **748 passed**(= r11 627 + 새 3 + 공격 118). 이 해소는 내 것이라 개발총괄이 만드는 병합 SHA는 따로 봐야 한다.

## 7. 새 공격 테스트

`security/live-regression/attacks/test_attacks_send.py` — 118개, 전부 통과. 안전 장치: autouse 픽스처가 소켓 `connect`/`connect_ex`/`create_connection`/`getaddrinfo`/`gethostbyname`, `http.client`, `smtplib`, `urllib.urlopen`, `httpx.Client/AsyncClient.send`를 예외+카운트 스텁으로 바꾸고 **시험마다 카운트 0을 단언**한다. 양성 대조(스텁이 실제로 걸리는지)를 한 개 둔다. 발송 스위치를 켜는 시험은 모두 `MailConnector._deliver`를 기록 전용 스텁으로 바꾼 뒤에만 한다(스텁 미교체 시험은 `_deliver` 본문이 즉시 예외인 것만 확인). 자격증명은 가짜 문자열 하나. 바깥에서는 `unshare -rn`으로 네트워크를 따로 막았다.

실행(복사본에서): `/tmp/gw-review15/runnet.sh <venv>/bin/python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks_send.py`

구성: 게이트 29("1" 정확 일치 16, 커넥터 선택 12, 기타 시점·DEMO_MODE·dry-run 시험 다수), 허용 목록 39+6+파싱·빈 목록·출처·불일치·양성 대조, 인자 계약 10, 위험 등급 6, T2·LOW·행위자·우회·가드, 재전송·키·M7·자격증명·감사, 정보용 표 1, 네트워크 양성 대조 1.

참고: 첫 병렬 실행에서 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`가 "Address already in use"로 한 번 실패했다. 변이 러너·다른 pytest와 병렬로 돌리던 중이었고 원인은 확정하지 못했다. 단독·직렬 재실행(126 passed)과 전체 직렬 실행(748 passed)에서는 재현되지 않았다.

## 8. 권고

1. 병합: 이 브랜치를 r11 위로 합친 SHA를 새로 만들고(내 시험 병합이 참고) 그 SHA와 LIVE-P23 트리 핀을 다시 올려 주세요. 보안 판정은 그 SHA에서 시험 병합과 같은 결과(748 통과, 루트 불변)면 가로 올릴 수 있습니다.
2. `test_attacks_send.py`를 `tests/live/`에 옮기고(개발 테스트가 못 잡는 6개 변이를 잡는다) conftest에서 `GATEWAY_SEND_CONNECTOR`·`GATEWAY_MAIL_RECIPIENTS`·`GATEWAY_MAIL_LIVE_SEND`·`GATEWAY_MAIL_API_KEY`를 모든 테스트에서 지워 주세요(F6, F9).
3. 전송 함수를 붙이는 브랜치의 병합 조건: (a) 응답 불확실·타임아웃은 "알 수 없음" 상태로 기록해 같은 승인으로 자동 재전송하지 않기, 제공자 멱등키는 재기동에도 안정적인 값(승인 행동 해시 등)으로(F1, F5), (b) 감사에 `effect: dry_run|executed`와 커넥터 종류를 넣고 승인 화면에도 모드를 표시(F3), (c) 예외 메시지·로그의 자격증명 마스킹을 `GATEWAY_MAIL_API_KEY` 값까지 확장(F4), (d) `MailConnector.execute`에서 키 재생 상태 기록(F2), (e) 전송 시험은 네트워크·전송 스텁으로만(이번 시험 구조 재사용), (f) 본문을 넣는다면 No Write Down과 본문 해시 서명을 먼저 설계(F8).
4. 정규식에서 `%` 제거, 허용 목록에서 버려진 항목과 선택값 오타는 기동 시 경고(F7).
