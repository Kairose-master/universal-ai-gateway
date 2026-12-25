# r25 보안 판정 — 최종

**판정: OK (안 A 허용). 낮음 발견 2건(F-29, F-30)과 권고 3건(R-1~R-3)을 붙인다. 필수 수정 없음.**
막는 항목이 없어 조건부로 올리지 않았다. 다만 F-29·F-30은 두 줄 패치라 `handoff/r25-fix.diff`로 같이 낸다(선택, 아래 7절).

> 최종본 09:05 KST (초안 08:44 KST, 요청 접수 08:40). 판단 자료이며 사용자가 방향을 아직 고르지 않았다.
> 대상: /tmp/r25 (읽기만), feat/r25-builder-connect, HEAD 2e942948, 코드 4b216325, 기준 main 54a06373. 작업 복사본 /tmp/gw-review32.
> 토큰 값은 쓰지도 출력하지도 않았다. 길이와 엔트로피만 적었다.

## 1. 요청서 주장 대조

| 주장 | 확인 |
| --- | --- |
| 토큰 표가 없어도 종료하지 않고 닫힌 채로 뜬다 | 맞음. 실제 `python -m deploy.builder_app` 기동(nonet, env -i)에서 healthz 200, 로그 5줄, tools/call 401 |
| 무인증은 initialize·initialized·ping·tools/list만, tools/call은 항상 401 | 맞음(예외 1건: F-29의 500, 이것도 도구 실행은 아님). 표 있음/없음 두 모드에서 응답이 같다 |
| LIVE-P777~P779 | 3 passed |
| 나머지 수치 | 아래 게이트 표 |

## 2. 게이트(순차, `--jobs 1`/-n 1, nonet+env -i)

| 항목 | 요청서 | 내 결과 |
| --- | --- | --- |
| ci_gate pytest | 1976/0/22 | **1976 passed, 0 failed, 22 skipped, 0 errors** |
| ci_gate roots | 3/3 | 3/3 match (S1 27183bff…, S2 5a57d162…, S3 3f48bae7…) |
| ci_gate gitleaks | 기준 38 | history=0 tree=0, baseline=38 |
| ci_gate p23 / rerecord / diffcheck | PASS | PASS / PASS / clean. OVERALL PASS |
| mesh | 200 / 5xf | **200 passed, 5 xfailed** |
| ci_attacks --jobs 1 --check | 1362 / strict 12 | **passed=1362, xfail_strict=12, xpass=0, errors=0** (check same) |
| attacks26 | — | 23 passed, 1 xfailed |
| 이전 라운드 시험 28c / 29b / 30 | — | 5p+1xf(F-24) / 7p+2xf / 4p+3xf. 모두 기대대로 |
| deploy 시험 | P718만 실패 | 176 passed, **1 failed = P718**(venv 버전 차이, 환경 문제. 이전 라운드와 동일) |
| LIVE-P777~P779 | 3건 | 3 passed |
| gitleaks git / dir | 0건 | no leaks / no leaks |
| gitleaks 양성 대조(`tok_…`, `AKIA…` 합성 문자열 2건) | 탐지 | **2건 탐지(exit 1)**. 도구가 살아 있음 |
| P23 | 2ede608b | expected_tree = `git rev-parse HEAD:gateway` = 2ede608bbb1d51fb63faeb088d87e4b54e7eabd6 |
| M9·M10 | 일치 | 일치 |
| demo/repro.sh | — | exit 0 (S2·S3·X1 10/10) |
| --check-applied | 231/0 | `CHECK total=231 not_applied=0` |
| 작업 트리 | 깨끗 | `git status --porcelain` 비어 있음 |
| 외부 네트워크 | 0 | 차단 기록은 Chrome 화면 시험(test_live_p643)뿐이고 Python 프로세스 0건. 이전 라운드와 같음 |
| Final4 | 실행 안 함 | 나도 실행하지 않음 |

게이트는 코드 커밋 4b216325에서 돌렸다. 2e942948은 문서 3개(handoff/index.md, r25 보고서, 요청서)만 바뀌어 코드·시험 입력이 같다.

## 3. 커밋 확인

| 확인 | 결과 |
| --- | --- |
| 54a06373 → 4b216325 | main의 직계 후손. 코드: `deploy/discovery_gate.py`(새), `deploy/builder_app.py`, `scripts/mcp_conformance_check.py`, `scripts/builder_connect_probe.py`(새, 이미지 밖), 시험, Dockerfile·.dockerignore 복사 목록 |
| 4b216325 → 2e942948 | 문서만 |
| `gateway/`, `mesh/` 트리 | 변경 0. P23 일치 |
| bind 주소, `BUILDER_LINK_ROUTES` 기본값 | diff에 없음. `GATEWAY_MCP_HTTP_HOST=0.0.0.0` 그대로, LINK_ROUTES 미설정 |
| 숨은 코드 변경 | 커밋별 diff에서 위 목록 밖의 코드 변경 없음. 이미지 복사 목록 증가는 새 모듈 1개 |
| F-16·F-17·F-23·F-24 회귀 | `gateway/`·`mesh/` 불변, mesh 200, ci_attacks 1362 통과, 이전 라운드 시험 28c·29b·30(통과 항목 그대로, F-24·F-27·F-28 등은 기존 xfail 그대로). 무인증 탐색은 세션 묶음을 만들지 않아(80회 반복 요청 모두 응답에 `mcp-session-id`가 없고, 인증 없이는 세션 관리자까지 닿지 않음) F-24의 상한을 건드리지 않음 |

## 4. 쟁점 A — 임시 토큰 표가 토큰 필수 검사를 통과해도 되는가

**판단: 허용. "표 없음"을 암묵 상태가 아니라 명시 상태로 만들 것을 권고한다(R-1).**

| 질문 | 사실 |
| --- | --- |
| 만드는 법 | `secrets.token_urlsafe(48)`을 `REQUIRED_TOKEN_ACTORS` 4명에게 하나씩. 길이 64자, 엔트로피 약 384비트(OS CSPRNG), 서로 다름. 프로세스 기동마다 새로 만듦(시험으로 두 번 기동한 표가 서로소임을 확인) |
| 누가 아나 | 아무도 모른다. 환경변수는 구성 직후 `finally`에서 지운다(예외가 나도 지움) |
| 로그·프로세스 노출 | 실제 기동 로그에 40자 이상 토큰 모양 문자열 0건. `/proc/<pid>/environ` 키 목록에 `GATEWAY_CONNECTION_TOKEN` 없음(파이썬의 `os.environ` 대입은 시작 시 환경 블록을 바꾸지 않는다), `cmdline`에도 없음. 파일에 쓰지 않음. 같은 uid가 `/proc/<pid>/mem`을 읽으면 보이는데, 이는 모든 설계의 한계이고 컨테이너는 단일 프로세스 비루트 전제 |
| 실제 인증이 되나 | 추측 성공 확률 2^-384. 게다가 `DiscoveryGateway._authenticated`가 표 없음 상태에서 무조건 False라 임시 토큰을 알아도 `/mcp`의 tools/call은 401(시험으로 확인, 값은 출력하지 않음). 방어가 2겹(토큰 비밀성 + 인증 경로 폐쇄) |
| 검사의 취지를 무력화하나 | 취지는 "인증 없는 서버가 도구를 실행하지 못하게 한다"이다. 표 없음 상태에서는 도구 실행이 어디서도 불가능해 취지가 지켜진다. Cedar의 기본 거부와 같은 방향이다. 잃는 것은 운영 안전망이다. 표를 깜빡한 배포가 종료되지 않고 건강하게 뜨고(healthz 200) 호출만 전부 401이 된다. 보안 사고가 아니라 장애를 늦게 발견하는 문제다 |
| 앞으로의 위험 | 닫힘의 한 겹이 `DiscoveryGateway` 한 곳의 `False`에 기대고, 나머지 한 겹은 토큰 비밀성이다. 나중에 인증 경로를 하나 더 만들 때(예: 링크 화면, 새 경로) 그 경로가 `gateway.authenticate`를 쓰면 임시 토큰만 지켜 준다. 비밀성이 강해 지금은 문제없지만 주석이나 시험으로 못 박아 둘 것(본 라운드의 test_attacks31이 그 시험) |
| 더 안전한 대안 | **R-1**: 명시 플래그 `BUILDER_DISCOVERY_ONLY=1`을 Dockerfile ENV에 둔다. 플래그 없이 표가 비면 이전처럼 종료한다. 표가 있으면 플래그와 무관하게 정상 모드. 검수기는 이미지로 띄우므로 동작이 같고, 개발자가 로컬에서 표를 빼먹은 경우는 계속 즉시 발견된다. **R-2**: `/healthz`와 기동 로그에 모드(`discovery-only`)를 표시해 운영에서 구분. **R-3**: 표가 있는 배포에서 무인증 탐색을 끌 수 있는 스위치(지금은 켜짐이 고정). 무인증 `tools/list`는 이제 인터넷에 도구 목록 16개를 보여 준다 |

공개 정보의 질: serverInfo `{"name":"kakao-gateway","version":"1"}`, capabilities `tools.listChanged=false`, instructions 없음, 도구 16개 이름·설명(합계 약 1.1KB, r24의 정제 문구). 내부 경로·호스트명·토큰·키·스택 문구 없음(시험으로 `/tmp`, `/home`, `/app`, `Traceback`, `sqlite`, `GATEWAY_`, `BUILDER_` 등 부재 확인). 도구 설명은 AgentDojo가 다루는 주입 표면이므로 설명 문구가 앞으로 정적으로 유지되는지 계속 봐야 한다(현재는 정적).

## 5. 쟁점 B — 남는 토큰 캐시

**판단: 파일 캐시가 없다. 메모리 안에만 있고 프로세스 수명과 같다. 문제 없음.**

| 질문 | 사실 |
| --- | --- |
| 어디에 | `gateway.types._connection_tokens`, `_token_to_owner`(모듈 전역)와 `StreamableHTTPGateway.managers`의 키. 모두 프로세스 메모리 |
| 파일·모드·기간 | 파일 없음. 실제 기동 후 작업 디렉터리·TMPDIR 점검, SQLite 스키마는 idempotency·nonce·attempt 표뿐이고 토큰 열 없음. SQLite 파일은 0600 |
| 재시작 후 재사용 | 없음(매 기동 새 표) |
| 다른 세션·프로세스 | MCP 응답·로그·오류 문구에 나오지 않음. 같은 uid의 메모리 읽기만 가능 |
| 이미지·레이어 | 런타임에만 생기므로 이미지에 없음. Dockerfile COPY는 코드 파일뿐이고 `.dockerignore`가 `**/.env*`, `**/*secret*`, `**/*token*.{json,txt,yaml,yml,env}`, `**/*.sqlite*`를 제외 |
| 정리 제안 | 필수 아님. 표 없음 상태에서 전역을 비우는 방법은 이후 지연 로딩이 `GATEWAY_CONNECTION_TOKEN is required`로 터질 수 있어 권하지 않는다. 대신 R-1처럼 상태를 명시. 개발 도구 `scripts/builder_connect_probe.py`가 `/tmp/r25-gw-<port>.sqlite3` 같은 예측 가능한 이름을 `/tmp`에 쓰므로 `mkdtemp`로 바꿀 것(이미지 밖, 낮음, 심볼릭 링크 선점 여지) |

## 6. 발견

| 번호 | 등급 | 내용 | 시험 |
| --- | --- | --- | --- |
| F-29 | 낮음 | `method`가 JSON 배열·객체이면 `payload.get("method") not in DISCOVERY_METHODS`에서 `TypeError`(해시 불가)로 무인증 HTTP 500, 본문 비어 있음. 표 있음/없음 모두. 우회는 아니다(닫힌 쪽 실패, 도구 실행 불가). "항상 401" 주장과 어긋나고 서버 로그에 스택이 쌓인다. 수정: `isinstance(method, str)` 선행 | test_attacks31 `test_f29…` strict xfail ×2 |
| F-30 | 낮음 | `MAX_DISCOVERY_BODY`(16384)가 `more_body=False`인 단일 청크에서 적용되지 않는다. 20KB 패딩 initialize가 200. 바깥 64KB 한도가 상한 | `test_f30…` strict xfail ×2 |
| F-31 | 권고(설계) | 표 없음 상태가 명시 플래그 없이 조용히 열린다(R-1) | `test_f31…` strict xfail |
| 정보 | — | 무인증 tools/list 약 0.57ms 대 401 약 0.22ms. 속도 제한 없음. 인증 비교는 `Gateway.authenticate`의 dict 조회로 상수 시간이 아니나 이번 범위 밖 기존 사항이고, 해시 시드가 프로세스마다 무작위이며 토큰이 384비트라 실질 위험 낮음 | — |

401 일관성(두 모드, 실제 HTTP/ASGI): 대소문자·공백·제로폭 문자 변형, 경로식 변형, 알림 형태, 배치와 빈 배치, 알 수 없는 메서드(resources/read, prompts/list, logging/setLevel, completion/complete), method가 null·정수, jsonrpc 누락·1.0, 스칼라·문자열·null·깊은 중첩·쓰레기·빈 본문, GET/DELETE/OPTIONS/PUT/PATCH, 잘못된 Authorization 형식(Bearer만, Basic, 소문자, 틀린 토큰, 5000자 토큰)이 모두 같은 401(`www-authenticate: Bearer`, `{"id":null,"error":{"code":-32001,"message":"authentication_failed"}}`). 예외는 F-29뿐. 경로는 `/mcp`·`/health`만이고 `/mcp/`는 바깥 층이 404.

## 7. 산출물

- `handoff/test_attacks31.py`: 통과 3건(401 일관성 2모드, 탐색 무세션·무노출, 표 없음 상태의 환경·강도·재사용 없음) + strict xfail 5건(F-29 ×2, F-30 ×2, F-31). 결과 `5 passed, 5 xfailed`.
- `handoff/r25-fix.diff`(22줄, 선택): `discovery_gate.py`에 본문 길이 선검사와 `isinstance(method, str)` 추가. 적용한 복사본에서 F-29·F-30 시험이 XPASS(strict)로 바뀌고 P777~P779 등 기존 시험 8건은 통과. 적용하면 test_attacks31의 해당 xfail 표시를 지울 것. R-1~R-3은 diff에 넣지 않았다(Dockerfile ENV와 P777·P779 기대가 함께 바뀌어 개발총괄이 정할 일).

## 8. 안 B(체험 게이트웨이) 참고 의견

보고서의 안 B는 무인증 `tools/call`을 허용하므로 무인증 상태 생성이 새로 생긴다. 안 A와 달리 F-24 구조(전역 상한을 무인증 호출이 소진)가 그대로 재현된다. 안 A를 먼저 내고 반려 시에만 안 B로 간다는 보고서의 순서에 동의한다. 안 B를 할 경우 별도 감사 라운드가 필요하고, 체험 묶음 상한 분리, T2 항상 보류, 감사 로그 분리가 선결 조건이다.

## 9. 규칙 준수

원본 /tmp/r25 읽기만. commit·push·merge·fetch·원격 쓰기 없음. 외부 네트워크 0(Python 프로세스 0건). secrets 폴더·old-git.tar 열지 않음. 토큰 값 출력·기록 없음(길이·엔트로피만). 이전 /tmp/gw-review* 보존. 내가 띄운 `mesh.node` 잔여 프로세스만 정리(남은 것 0). 변이 검사는 `--check-applied`만. pytest는 직렬. 출처는 AgentDojo·CaMeL·FIDES·Cedar 범위에서만 언급(Cedar 기본 거부, AgentDojo 주입 표면). Docker 빌드·pull 없음.
