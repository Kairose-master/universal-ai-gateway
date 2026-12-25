보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/harness_plaza.py` | `_PROTECT_STEP`를 `m9.STEPS` 뒤에 붙인다. 19단계 철회는 `POST /v1/shared/commit`과 허브 게이트웨이 서명으로 보낸다. `not_owner` 판정은 `mesh/shared_node.py`가 내린다. 확인 서명, 주인 확인, `no_write_down`, `not_your_confirmation` 분기는 기준 코드 그대로다. |
| `scripts/harness_plaza_pin.json` | 시드 42 세 주인·두 주인 전체 JSON 핀. 아래 핀 표의 5회 값과 대조한다. |
| `mesh/tests/test_harness_plaza_protect_step.py` | LIVE-P639. 19단계 `deny` `not_owner` HTTP 403, 감사 사유, 공용 저장 바이트와 프로필 문구·버전·종류, 같은 시드 두 실행의 감사 파일 바이트. |
| `security/properties.md` | LIVE-P639 행. LIVE-P571, LIVE-P590, LIVE-P613에 19단계 `not_owner` 문장이 있다. LIVE-P552는 18단계·14단계 그대로다. |
| `mesh/tests/test_harness_plaza.py`, `mesh/tests/test_harness_integration.py`, `mesh/tests/test_harness_invariants.py`, `deploy/tests/test_plaza_mcp.py` | 1~18 판정은 `_steps(3)`의 M9 튜플과 같다. 확인 루프 뒤에 `advance()` 한 번이 19단계를 실행한다. |
| `mesh/tests/test_harness_plaza_two_owner.py`, `web/harness/tests/test_reset_owners.py` | 두 주인 단계 번호 `1~6, 10, 11, 13~19`. 교차 연결 13. 세 주인 결과·감사 해시는 핀 표의 이후 값이다. |
| `scripts/harness_to_mesh_state.py`, `gateway/tests/test_harness_to_mesh_state.py` | `not_owner`를 사유 목록에 두고, `shared.revoke`는 마지막 `shared`/`gateway`/`shared.commit` 감사 행과 맞춘다. 이벤트 `op`은 `shared.revoke`다. |
| `scripts/harness_plaza_rehearsal.py` | 단계 목록 길이 19. 17·18단계 `no_write_down` 반환의 HTTP는 `[403, 403]` 그대로다. |
| `web/harness/static/harness.js`, `web/harness/tests/test_ui.py`, `web/harness/tests/test_ui_style.py` | 종류 `revoke`의 화면 문구 `철회`. 상태 표시 `단계 1/19`, `단계 19/19`. |
| `web/harness/tests/test_guide.py` | 안내 진행 길이 `len(steps) - 1 == 21`. 거부 대상 목록 끝에 `#advance`가 하나 더 있다. `guide.js`의 `REJECT_STEPS`는 `(15, 17, 18)` 그대로다. |
| `handoff/harness-plaza-operator-guide.md`, `handoff/builder-open-guide.md`, `handoff/builder-agent-flow-guide.md` | 광장 단계 수, 교차 연결, 감사 행, 상태 바이트, 19단계 `not_owner`. 엔드포인트 점검의 `18행 모두 ok` 문장은 그대로다. |
| `handoff/q792-report.md` | 기준 SHA, 삽입 위치, 핀 전후, 재현 명령, 검증 출력. |

## 기준

- 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `d3b6b4a4b6a03d3a407797035781b001c598295d`다.
- 이 브랜치의 기준은 `integration/r21` `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`다. `feat/r21-multihost` `f10a873`의 후손이다.
- 보고서를 쓰는 시점의 `wt-r21`과 `integration/r21` HEAD는 `feeb4d30993de9003de691f2b5d85c64c5fa78ba`다. 이 브랜치는 `0f62ad15` 위에 있다.
- 동결은 2026-12-09다.
- `gateway/gateway`는 diff에 없다. 변이 검사는 필요 없다. `scripts/ci_gate.sh --only pytest`로 변이 단계를 건너뛰었다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 삽입 위치

M4 `mesh/scenarios/a4_protect.py` 4단계는 비서 B가 주인 A의 `avail-tue-pm` 철회를 요청하면 공용 노드가 `not_owner`와 HTTP 403을 반환한다. 광장 3단계에서 주인 A의 프로필이 공용에 생긴 뒤 17·18단계는 그 항목을 바꾸지 않는다.

19단계를 1~18 뒤에 붙였다. 번호 1~18과 확인 순서는 유지된다. 비서 B가 주인 A의 프로필 키 `m9.PROFILE_KEYS[0]`, 문구 `m9.PROFILE_TEXTS[0]`, 버전 1을 기존 공용 커밋 API로 철회 요청한다. 기대는 `deny`, `not_owner`, HTTP 403, 공용 저장 바이트 유지, 감사 행의 사유 코드 `not_owner`다. 두 주인 구성도 같은 19번을 붙인다. 두 주인 단계 번호는 `1, 2, 3, 4, 5, 6, 10, 11, 13, 14, 15, 16, 17, 18, 19`다.

`m9.STEPS` 길이는 18이다. `scripts/scenario_roots.json`, M1 18단계 감사 루트, 공식 S1~S3 핀은 diff에 없다. `media/harness-plaza/script.md`는 작업 사본 밖에 있다. 장면이 인용하는 3, 10~13, 15, 17, 18은 그대로라 그 파일은 커밋에 없다.

## 핀 전후

시드 42로 `python -m mesh.harness_plaza --dir DIR --seed 42 --auto --json`을 세 주인은 5회, `--owners 2`는 5회 실행했다. 핀은 `json.dumps(..., ensure_ascii=False, sort_keys=True)` 바이트의 SHA-256 앞에 `sha256:`를 붙인 값이고 줄바꿈은 넣지 않는다. 결과 해시는 그 바이트에 줄바꿈을 더한 SHA-256이다. 감사 해시는 `{"rows": rows(DIR), "summary": summary(DIR)}`를 `ensure_ascii=False`로 덤프하고 줄바꿈을 더한 SHA-256이며 키 정렬은 하지 않는다. 다섯 실행의 핀, 결과 해시, 감사 해시는 구성별로 각각 한 값이다.

| 항목 | 이전 | 이후 | 5회 |
| --- | --- | --- | --- |
| `owners3` | `sha256:5c6988cc206e3239cb7d3776cd5736d32457aef1b15bc593e9fedc63dc1dce59` | `sha256:c7048fd01bb1b64428e81cc90b4348b9f2e807a372fe77a1c56f7fbff6892b4f` | 동일 |
| `owners2` | `sha256:a6183d51297e8db8bcf50a50a3963e4eda19e16e37adf2e2844609e427895c5a` | `sha256:2923e20c66638eb18d03973ba6ac2ea61812b3a346d0d651a48976fdb0e3d614` | 동일 |
| 세 주인 결과 JSON SHA-256 | `0c3915ce0a0e40b055a6a01a3256c5012bbc06643796f899438aa6f7fb24c938` | `c2256daefc4b3849ec18c41004c5ec7ccda20005e28dace1ea1f6ca929ff4486` | 동일 |
| 세 주인 감사 행·요약 SHA-256 | `851690876288a7b0bca315515b58dd3f281c7e2d7e9e630bba71c3a9eb8bcbeb` | `88ae4fb776a9a6880296d91e7c03b2801a672e0dbca818784503f95dfb0ee86f` | 동일 |
| 두 주인 결과 JSON SHA-256 | 기준 시험에 상수 없음 | `ed18e37a99fb50a96321583d2d68724304c28e70d768d81bab469300d8fc5ffc` | 동일 |
| 두 주인 감사 행·요약 SHA-256 | 기준 시험에 상수 없음 | `3610323095dcb72b45d1ee0652acd49d313cbecf19b85a7d75790a4561a0659a` | 동일 |

세 주인 마지막 단계는 `n=19`, `deny`, `not_owner`, `shared_unchanged` 참, 교차 연결 17, 감사 행 55다. 두 주인은 단계 15개, 마지막 번호 19, 같은 판정, 교차 연결 13, 감사 행 43이다. 공개 거부 행은 두 구성 모두 게이트웨이 `meetup.propose` `missing_owner_signature` 1, 게이트웨이 `memory.write` `no_write_down` 1, 게이트웨이 `meetup.propose` `no_write_down` 1, 공용 `shared.commit` `not_owner` 1이다.

세 주인 노드 감사 루트다. 개인 노드 세 개는 `scripts/scenario_roots.json`의 M9와 같다. 게이트웨이와 공용은 19단계 기록이 더해진 값이다. 공식 M9 파일은 그대로다.

| 노드 | 공식 M9 | 이번 세 주인 실행 |
| --- | --- | --- |
| gateway | `sha256:5a2a580102bad3d2cc4ebdb3f35e719f1b7afb64485aa199e5aed923ab32ab44` | `sha256:f96a81c388bfc6afd5dc4806ee6fddfcc31cb6e863f6b6e47cbd2e0c5b43d4b9`, 기록 32 |
| shared | `sha256:fa06a92549797246d5b6304cccce80c33ab11bfd221caf86f6b0f0567ef6aa95` | `sha256:a7541534e47c349442c7e7fc429c0a874fd707b30f483d4f38763f5b1ce02121`, 기록 9 |
| private-A | `sha256:59f50bcb15d399e6cc650b1d3331d829f2765fdcb9648c4855638e48d1d88833` | 같은 값, 기록 6 |
| private-B | `sha256:dff16641323e119016dfa9e368bd36e83fd1c5665daee06dd11fde8e3eb65bdb` | 같은 값, 기록 4 |
| private-C | `sha256:f33bd93fc9a3d269a04bde379fc36c4b2fdf017d7fe64872dd97f43632ad39b9` | 같은 값, 기록 4 |

두 주인 개인 노드 루트는 공식 M9-2owner와 같다. 게이트웨이는 `sha256:0670220c608ff2ddf5fdf65652ccf7987773356f504ae86f47828e60fb1be495`, 기록 26이다. 공용은 `sha256:4c8e110a138928824ffccb84d893c02d467862d07f83ab2b9d66a235fd5985ef`, 기록 7이다. 상태 표시 앞 8자는 `f96a81c3`다.

주인 A 프로필 항목 키는 `author`, `content_hash`, `declassified_by`, `kind`, `label`, `prev_hash`, `text`, `version`이다. 문구는 `PROFILE_TEXTS[0]`, 버전 1, 종류 `declassify`, 작성자는 `assistant-A`와 `owner-A`다.

초기 `GET /plaza/api/state` 본문은 2470바이트다. 진행 중 상태 본문은 2470~2962바이트다. 끝난 감사 JSON은 8117바이트, 55행이다.

## 검증

| 명령 | 결과 |
| --- | --- |
| 시드 42 세 주인 5회, 두 주인 5회 | 구성별 핀·결과 해시·감사 해시가 한 값. 로그의 `pin_same`, `result_same`, `audit_same`이 참 |
| `/home/box/gate-venv-t/bin/python -m pytest mesh/tests web/harness -q -n 4` | 268 passed, 7 xfailed, 91.84s |
| `GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q792-ci bash scripts/ci_gate.sh --only pytest` | PASS. 1713 passed, 1 skipped, 34 xfailed, 99.16s. mutants SKIP |
| `/home/box/gate-venv-t/bin/python scripts/harness_browser_smoke.py --shots /tmp/q792-shots` | 종료 코드 0. `audit_links` 17, `audit_rows` 55, `chain_verdict` `ok`. 화면 루트 `gateway f96a81c38`, `shared a7541534e`, `private-A 59f50bcb1`, `private-B dff166413`, `private-C f33bd93fc`. 완료 화면 상태 줄은 `단계 19/19`, 체인 `f96a81c3` |

재현 명령은 작업 사본에서 다음이다.

```
/home/box/gate-venv-t/bin/python -m mesh.harness_plaza --dir DIR --seed 42 --auto --json
/home/box/gate-venv-t/bin/python -m mesh.harness_plaza --dir DIR --seed 42 --owners 2 --auto --json
/home/box/gate-venv-t/bin/python scripts/harness_plaza_pin_check.py
```

모듈 결함으로 추가한 strict xfail은 없다. 수용 시험의 xfail 7건과 전체 pytest의 xfail 34건은 기존 목록이다.

구현 커밋은 아래 네 개다.

- `2c6bc8ec7b92c4d25453087cce8f47ab54fc9e0a` 보고서 초안
- `4d7fa4881194b6d02a3e7d571447663d193c4f66` 19단계 단계 표
- `5936d0bc57b8fecaddb8551d6c39db833033aa89` 핀, LIVE-P639, 운영 문서
- `7e8f0b03e0b5a5cea41be0e48b929311c2220a81` 안내 진행 횟수
