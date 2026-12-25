보안 감사 대상

# q758 하네스+광장 운영자 안내서 보고서

## 변경 파일

- `handoff/harness-plaza-operator-guide.md` (새 파일): 시연 운영자 안내서.
- `scripts/harness_plaza_guide_check.py` (새 파일): 안내서의 `python scripts/`·`bash scripts/` 백틱 명령 점검.
- `gateway/tests/test_harness_plaza_guide.py` (새 파일): LIVE-P606 시험 2개.
- `security/properties.md`: `## 하네스 광장 운영자 안내서` 절과 LIVE-P606 행 추가.
- `handoff/q758-report.md`: 이 보고서.

제품 코드(`gateway/gateway`, `mesh`, `web`, `deploy`, `sdk`)와 기존 시험의 기대값은 바꾸지 않았다.

## 감사자가 볼 지점

1. 안내서 4장의 사유 코드 표. 코드는 모두 소스에서 찾았다. `blocked`·`not_your_confirmation`·`unknown_owner`는 `mesh/harness_plaza.py`, `missing_owner_signature`는 `mesh/meetup.py:19`·`:80`, `no_write_down`은 `gateway/gateway/types.py:185`와 `gateway/gateway/labels.py:73`의 `write_reason`(호출 `mesh/gateway_node.py:127`·`:262`), `pending_owner_approval`·`forward_gateway`·`taint_report`는 `mesh/private_node.py`, HTTP 오류 코드는 `web/harness/api.py`, `invalid_host`는 `gateway/gateway/host_check.py:26`이다. 뜻 한 문장이 판정 조건과 맞는지 본다.
2. 안내서 5장의 종료 절차. 아래 결함 1 때문에 Ctrl+C 종료와 노드 PID 기록 절차를 적었다. 이름(`pgrep -f mesh.node`)으로 찾지 않게 한 것은 같은 기계에 다른 작업의 노드가 있어서다(실측에서 다른 작업의 `mesh.node` 9개가 보였다).
3. 점검 스크립트는 `scripts/` 밖을 가리키는 경로(`scripts/../deploy/env_check.py` 등)를 `파일이 없다`로 거부한다. 스크립트는 안내서 파일을 읽고 `--help`만 실행한다. 다른 인자로는 실행하지 않는다.
4. 인증·판정 경로는 건드리지 않았다. 안내서의 Host 400, 405, 413 행은 실측 응답을 적은 것이다.

## 기준

- integration/r21: `c3ca77112b3c73e4a6104cef6a1326e24adbe532` (작업 시작 때 최신, 작업 사본 `wt-q758` 분기점).
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `59f4c0554854aaaf0fa8914bca57aa7d6930f938` (feat/r21-multihost). `f10a873`은 integration/r21의 조상이다.

## 실측 (2026-12-04, `/home/box/gate-venv-t` 활성 셸, 저장소 루트)

| 항목 | 명령 | 결과 |
| --- | --- | --- |
| 파이썬 | `python --version` | `Python 3.13.5`. venv 밖에는 `python`이 없다 |
| 포트 | `ss -ltn \| grep -E ':(8766\|8769) '` | 출력 없음, 종료 코드 1 |
| 단독 서버 점검 | `python -m web.harness.server --check` | `GET /plaza/api/state 200 2343`, 0 |
| 재현 | `bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK`, 0, 15.2초 |
| 핀 | `python scripts/harness_plaza_pin_check.py` | `harness-plaza pin OK owners3 owners2`, 0, 11.4초 |
| 빌더 기동 | `BUILDER_SURFACE=demo BUILDER_PORT=8766 bash deploy/run_local.sh` | `builder-ready mode=demo port=8766 endpoints=5` |
| 빌더 점검 | `python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo --extra --plaza` | 0, 18행 모두 ok |
| 단독 기동 | `python -m web.harness.server --port 8769` | `http://127.0.0.1:8769/plaza/`, `/plaza/` 200 |
| API 전체 흐름 | attach A `openai`·B `anthropic`·C `mcp`, advance·confirm 반복(빌더 8766과 단독 8769 각각) | 18단계 판정이 M9 표와 같다. 단계 15 `deny` `missing_owner_signature` 403, 17·18 `deny` `no_write_down` 403, `shared_unchanged` true. 감사 `ok` true, `links` 16, `rows` 53, 다섯 노드 루트가 두 서버에서 같다 |
| 거부 응답 | 꽂기 전 advance, 틀린 주인 confirm, 틀린 어댑터·주인 attach, 실행 뒤 attach | `blocked`, `not_your_confirmation`, 400 `invalid_input`, 400 `invalid_input` |
| HTTP 경계 | `POST /plaza/api/state`, 5000바이트 본문, `{"owners":4}` reset, Host `evil.example`, `/plaza/nope` | 405 `Allow: GET`, 413, 400 `invalid_input`, 400 `invalid_host`, 404 |
| 두 주인 | `{"owners":2}` reset 뒤 owner-C attach | 200 `{"ok":false,"reason":"unknown_owner"}` |
| 화면 문구 | 실제 API 응답을 `harness.js`의 `renderHarness`로 그림(장면 0~7) | 안내서 3장 표의 배지, 버튼 활성, 감사 요약 문구와 같다 |
| 브라우저 | `python scripts/harness_browser_smoke.py` (`--shots`로 화면 저장도 확인) | `chain_verdict` ok, `audit_links` 16, `audit_rows` 53, 0 |
| 포트 점유 | 8766이 쓰이는 중 빌더 재기동, 단독 서버 `--port 8766` | 빌더 `address already in use`, 종료 코드 3. 단독 서버 `루프백 바인딩과 작업 디렉터리를 확인한다.`, 1 |
| Ctrl+C 종료 | 프로세스 그룹에 SIGINT(빌더, 단독 서버) | 노드 5개 종료, 임시 디렉터리 삭제. 빌더 `builder-stop`, 단독 서버 `KeyboardInterrupt` 추적 출력 |
| 안내서 점검 | `python scripts/harness_plaza_guide_check.py` | `harness-plaza guide OK 5 commands`, 0, 0.24초 |
| 안내서 점검 실패 | 없는 스크립트와 `scripts/..` 경로를 담은 임시 문서 | `2: python scripts/nope.py: 파일이 없다`, `4: ...: 파일이 없다`, 1 |

배포된 빌더 주소로는 실행하지 않았다. 안내서에는 `--base` 값만 바꾼다고 적고 그 사실을 함께 적었다. 이 기계에는 docker가 없어 이미지 기동은 확인하지 않았다.

## 발견한 결함 (고치지 않음)

### 1. 서버 프로세스에만 SIGTERM을 보내면 광장 노드 5개가 고아로 남는다

`deploy/builder_app.py`(데모 표면)와 `web/harness/server.py`는 종료할 때 `RunStore`의 현재 실행을 닫지 않는다(`HarnessPlazaRun.close`를 부르는 경로는 `reset`뿐이다). 터미널 Ctrl+C는 같은 프로세스 그룹의 노드에도 SIGINT가 가서 정리된다. 컨테이너 종료나 `kill -TERM <PID>`처럼 서버 PID에만 신호가 가면 `mesh.node` 5개가 PPID 54(재부모)로 남고 루프백 포트를 계속 쥔다. 빌더는 임시 디렉터리를 지우고, 단독 서버는 임시 디렉터리도 남는다. 포트는 19100~19999에서 빈 것을 고르므로 다음 기동을 막지는 않는다.

재현:

```sh
source /home/box/gate-venv-t/bin/activate
python -m web.harness.server --port 8769 &   # 빌더는 BUILDER_SURFACE=demo BUILDER_PORT=8766 bash deploy/run_local.sh &
S=$!
for p in "owner-A openai" "owner-B anthropic" "owner-C mcp"; do set -- $p
  curl -s -o /dev/null -X POST -d "{\"owner\":\"$1\",\"adapter\":\"$2\"}" http://127.0.0.1:8769/plaza/api/attach; done
curl -s -o /dev/null -X POST http://127.0.0.1:8769/plaza/api/advance
N=$(pgrep -P $S -f mesh.node); kill -TERM $S; sleep 3; ps -o pid=,ppid=,args= -p $N   # 노드 5개가 남는다
kill -TERM $N
```

빌더 실측: 서버 PID 585382에 run_local.sh를 거쳐 TERM, 노드 619748~619752가 PPID 54로 남았다. 단독 서버 실측: PID 623288에 TERM, 노드 623899~623903과 `/tmp/harness-plaza-ruqktawg`가 남았다. 남은 노드는 모두 이 작업이 띄운 것이라 PID로 종료했다. 소유 브리프는 q733(빌더)과 q732(하네스 서버)이다. 이 작업의 시험은 이 동작을 다루지 않으므로 xfail 표시는 없다.

### 2. 녹화 초안의 H-7 어긋남은 현재 기준에서 재현되지 않는다

`handoff/harness-plaza-recording-draft.md`의 H-7은 `summary.ok` false, `links` 14, `rows` 49였다. 기준 `c3ca771`에서는 빌더·단독 서버·브라우저 점검 모두 `ok` true, `links` 16, `rows` 53이고 private-C 행이 있다. 초안의 H-2 "어긋남"은 설계 메모가 "프로필 올리기 단계가 done"이라 적은 것과 달리 단계 1·2가 done이고 단계 3에서 주인 A 확인을 기다리는 동작이다. 실측도 같다. 안내서는 실측을 적었다.

## 시험

- 수용 기준: `cd gateway && python -m pytest tests/test_harness_plaza_guide.py tests/test_scripts_help.py -q` 통과(3개).
- `tests/test_docs_property_ids_defined.py`, `tests/test_design_docs_property_refs.py`를 함께 `-n 4`로 돌려 통과했다.
- 전체: `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 1641 passed, 1 failed, 1 skipped였다. 실패는 `tests/test_rec_day_check.py::test_live_p554_occupied_port`의 `RuntimeError: 점검에 쓸 빈 포트를 열지 못했다`다. 이 시험은 19171~19190에서 빈 포트를 찾는데, 같은 기계에서 돌던 다른 작업의 mesh 노드가 19100번대를 쓰고 있었다(LISTEN 19100~19144, TIME-WAIT 19160~19169 다수). 이 작업은 그 파일과 대상 스크립트를 바꾸지 않았다. 포트가 빈 뒤 `cd gateway && python -m pytest tests/test_rec_day_check.py -q`를 다시 실행해 4개 모두 통과했다. 전체 게이트는 다시 돌리지 않았다.

## 고정값

M1 18단계 감사 루트, S1~S3 핀(q94 루트), `scripts/harness_plaza_pin.json`, 기존 시험 기대값은 바꾸지 않았다. 핀 점검은 위 표대로 통과했다.

## 변이 검사

필요 없다. `gateway/gateway`를 포함해 제품 코드를 바꾸지 않았다. 변이 단계는 실행하지 않았다.

## 커밋

브랜치 `q758-harness-plaza-operator-guide`, push하지 않았다. `9a59446`(보고서 초안), `1594c11`(안내서·점검 스크립트), `9880401`(안내서 종료 절차 수정), `8409dc9`(LIVE-P606·시험), `0aef550`·`cb42686`(보고서). 이 절을 더한 커밋이 브랜치 끝이며 SHA는 `git -C /workspace/kakao-gateway/wt-q758 rev-parse HEAD`로 확인한다.

## 병합 때 주의

작업하는 동안 integration/r21이 `8dd0d3390c64545b80f149837003278c94bf0f83`으로 움직였다. 그 사이 `deploy/run_local.sh`(광장 모드 추가), `web/harness/static/index.html`·`harness.js`·`harness.css`, `security/properties.md`가 바뀌었다. 안내서 3장의 화면 문구와 2장의 기동 명령은 `c3ca771`에서 실측한 값이므로, 병합 뒤 화면 문구를 다시 확인해야 한다. `security/properties.md`는 끝에 절을 더한 것이라 합집합으로 푼다.
