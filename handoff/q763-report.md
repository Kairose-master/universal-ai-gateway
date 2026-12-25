보안 감사 대상

# q763 빌더 오픈 사용자 안내문 보고서

## 변경 파일

| 파일 | 내용 |
| --- | --- |
| `handoff/builder-open-guide.md` | 새 안내문. 소개, 처음 따라 하기 5단계, 화면별 설명, 자주 묻는 질문 12개, 지원 범위와 한계, 주인 2명 대체안, 운영자 점검 |
| `scripts/builder_open_guide_check.py` | 새 점검 스크립트. `python scripts/`·`bash scripts/` 명령의 파일 존재와 `--help` 종료 코드 0, http·https 주소 0건 확인 |
| `gateway/tests/test_builder_open_guide.py` | 새 시험 3건(LIVE-P610) |
| `security/properties.md` | `## 빌더 오픈 안내문 점검` 절과 LIVE-P610 정의 추가 |
| `handoff/q763-report.md` | 이 보고서 |

제품 코드(`gateway/gateway`)와 기존 시험, 핀, 감사 루트 기대값은 바꾸지 않았다. `git diff 8dd0d33..HEAD --name-only`에서 `gateway/gateway/` 경로는 0건이다.

## 기준

- 작업 사본 `/workspace/kakao-gateway/wt-q763`, 브랜치 `q763-builder-open-guide`, 기준 integration/r21 `8dd0d3390c64545b80f149837003278c94bf0f83`. `f10a873`의 후손임을 `merge-base --is-ancestor`로 확인했다.
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `32f2e5394171363611e4b89356d4b598bc509375`. wt-r21은 feat/r21-multihost를 가리키며 integration/r21과 다른 커밋이다. 브리프의 worktree 명령대로 integration/r21에서 분기했다.
- push하지 않았다. 외부 서비스에 접속하지 않았고 배포 명령(`deploy/deploy.sh`, docker)은 실행하지 않았다.

## 감사자가 봐야 할 지점

1. 점검 스크립트는 안내문에서 찾은 `scripts/` 아래 파일만 `--help`로 실행한다. 경로를 `resolve()`한 뒤 `scripts` 디렉터리 안인지 확인하므로 `scripts/../deploy/run_local.sh` 같은 경로는 실행하지 않고 어긋남으로 낸다(실측 아래 표). 실행기는 `python`이면 `sys.executable`, `bash`이면 `bash`이고 셸을 거치지 않는다. 시간 상한은 30초다.
2. 안내문 안의 모든 `http://`·`https://`를 어긋남으로 본다. 로컬 화면 주소는 `127.0.0.1:PORT/` 형태로 스킴 없이 적었다.
3. 점검 범위는 `python scripts/`·`bash scripts/` 명령이다. 안내문의 `deploy/`, `web/`, `gateway/scripts/`, `python -m mesh.harness_plaza` 명령은 스크립트가 보지 않으며 아래 실측 표로 확인했다.
4. 안내문의 한계 절에 두 가지 운영 사실을 적었다. 빌더 프로세스 하나의 광장 실행은 모든 방문자가 함께 쓴다(`deploy/builder_app.py`의 `_plaza_store` 하나). 화면은 주인 3명 고정이라 주인 2명은 화면으로 끝까지 진행할 수 없다(`web/harness/tests/test_reset_owners.py`의 strict xfail `test_live_p593_two_owner_ui_advance`와 같다). 2명 대체안은 CLI와 API로 적었다.
5. 변이 검사: 필요 없다. 제품 코드(`gateway/gateway`)를 바꾸지 않았다. 직접 실행하지 않았다.

## 실측 표

환경: `/home/box/gate-venv-t/bin/python`(PATH 앞에 venv), 작업 디렉터리 `/tmp/q763-run`. 띄운 서버는 자기 PID(751112, 751125, 756362, 756442)만 `kill -TERM`으로 끝내고 `kill -0` 실패와 포트 해제를 확인했다.

| 확인 | 명령 | 결과 |
| --- | --- | --- |
| 로컬 광장 기동 | `PYTHON=… ./deploy/run_local.sh plaza --port 19763` | `builder-ready mode=demo port=19763 endpoints=5` 다음 줄 `…127.0.0.1:19763/plaza/` |
| 광장 첫 상태 | `GET /plaza/api/state` | 200, `next` 1, 18단계 모두 `blocked`, `attached` 빈 객체 |
| 꽂기 전 실행 | `POST /plaza/api/advance` | 200 `{"ok":false,"reason":"blocked",…}` |
| 모르는 어댑터 | `POST /plaza/api/attach {"owner":"owner-C","adapter":"nope"}` | 400 `{"error":"invalid_input"}` |
| 세 주인 꽂기 뒤 실행 | `POST /plaza/api/advance` | 1~2단계 done, 3단계 `waiting_confirm` `confirm_by` owner-A |
| 차례 아닌 확인 | `POST /plaza/api/confirm {"owner":"owner-B"}` | `{"ok":false,"reason":"not_your_confirmation"}` |
| 끝까지 진행 | 대기 주인 확인·실행 반복 | `done` true, 15 `missing_owner_signature`, 17·18 `no_write_down` |
| 감사 요약 | `GET /plaza/api/audit` | `ok` true, `links` 16, `rows` 53, deny 3행 |
| 내보내기 | `GET /plaza/api/export` | 200 |
| 잘못된 JSON, 메서드, 경로 | `POST attach {bad`, `GET advance`, `GET /plaza/nope` | `invalid_json`, `method_not_allowed`, 404 `not_found` |
| 2명 초기화 | `POST /plaza/api/reset {"owners":2}` | `owners` A·B, 단계 14개(1~6, 10, 11, 13~18) |
| 2명 API 끝까지 | `web.harness.api.handle`로 같은 흐름 | 1·4는 400, 주인 C는 `unknown_owner`, 완료 뒤 `ok` true, `links` 12, `rows` 41 |
| 빌더에 없는 화면 | `GET /x402/`, `GET /mesh/` | 404, 404 |
| 빌더 점검 | `python deploy/endpoint_check.py --base …19763 --surface demo --plaza` | 종료 0, `ok` true, 15행 |
| 브라우저 완료 화면 | `python scripts/harness_browser_smoke.py --shots /tmp/q763-run/shots` | 종료 0, `chain_verdict` ok, `audit_rows` 53, 상태 표시줄 `주인 3/3 꽂힘 › 단계 18/18 › 감사 체인 ✓ 5a2a5801 › seed 42` |
| CLI 3명 | `python -m mesh.harness_plaza --dir … --auto --json` | 종료 0, 감사 `ok` true, 교차 16, 다섯 노드 루트가 API 실행과 같음 |
| CLI 2명 | `… --owners 2 --auto --json` | 종료 0, 네 노드, 교차 12, 거부 15·17·18 |
| 같은 시드 두 번 | CLI 3명 두 번의 표준 출력 SHA-256 | 둘 다 `0c3915ce0a0e40b055a6a01a3256c5012bbc06643796f899438aa6f7fb24c938` |
| 재현 스크립트 | `bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK`, 종료 0 |
| 핀 | `python scripts/harness_plaza_pin_check.py` | `harness-plaza pin OK owners3 owners2`, 종료 0 |
| 광장 지도 | `python web/mesh/server.py --state web/mesh/fixtures/m9-state.json --check` | `GET / 200 1655`, `GET /api/state 200 20589`, 종료 0 |
| x402 기록 | `python gateway/scripts/scenario_b3_copurchase.py --seed 42 --payment x402 --json` 뒤 `web/x402view/server.py --result … --check` | `GET / 200 12143`, 종료 0. 화면 문구 `모의 결제, 테스트넷 이름만 사용`, `40,126 KRW`, `mock:test` |
| x402 모의 거래 | `python scripts/x402_mock_feed.py --list`, `--profile normal --out …` 뒤 `--check` | 프로필 `empty heavy missing normal`, `GET / 200 22395` |
| 점검 스크립트, 안내문 | `python scripts/builder_open_guide_check.py` | `builder-open-guide OK commands=6`, 종료 0 |
| 점검 스크립트, 어긋난 문서 | 없는 파일, https 주소, `scripts/../deploy/run_local.sh`를 넣은 임시 문서 | 세 줄을 줄 번호 2·3·4로 출력, 종료 1 |
| 점검 스크립트 도움말 | `--help`, 인자 두 개 | `Usage: …` 종료 0, 인자 두 개는 종료 2 |
| 수용 기준 | `cd gateway && python -m pytest tests/test_builder_open_guide.py tests/test_scripts_help.py -q` | 4 passed, 종료 0 |
| 속성 ID 문서 시험 | `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`와 위 두 파일, `-n 4` | 모두 통과 |
| 전체 pytest | `GATE_PYTHON=… bash scripts/ci_gate.sh --only pytest` | PASS, 1645 passed, 0 failed, 1 skipped, 0 errors(88초), 종료 0 |

## 커밋

- 안내문 `3ab330a`, 점검 스크립트 `f4cfc5c`, 시험과 LIVE-P610 `71b4ebf`(이 커밋의 부모 `71b4ebfec0c0a8fb1a6b79cf36a30a2bd8c26fa3`).
- 보고서 최종 커밋 SHA는 `git log -1 q763-builder-open-guide`로 확인한다. 같은 커밋 안에 자기 SHA를 적을 수 없다.
