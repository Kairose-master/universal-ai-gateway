# 설명 영상 사실 주장 대조

기준 커밋 `96d01be54075a2b546e76d319bf43621304506d5`는 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력과 같다. `feat/r21-multihost`도 이 커밋을 가리킨다. 동결일은 2026-12-09다. q560 브랜치 팁 `1e91b56`는 이 커밋의 조상이 아니다.

읽은 파일은 `media/explainer/script-v2.md`, `media/explainer/subtitles-v2.srt`, `media/explainer/scenes-v2/mesh-term-0.html`, `mesh-term-1.html`, `mesh-term-2.html`, `mesh-term-3.html`, `mesh-compare.html`이다. 기준 표는 `README.md` 43–62행이다. 공식 시나리오 단계 수와 루트 접두사는 `proposal/03_scenario_matrix.md` 68–71행, x402 범위는 `proposal/02_impl_status.md` 274행을 함께 본다. 대본, 자막, 장면 HTML, README, proposal은 그대로 두었다.

판정은 일치, 부분, 어긋남, 누락이다. 표는 34행이다. 일치 22, 부분 1, 어긋남 4, 누락 7이다.

## 사실 주장

| # | 위치 | 적힌 주장 | 올바른 값 | 판정 | 근거 명령 |
| --- | --- | --- | --- | --- | --- |
| 1 | `media/explainer/script-v2.md:74`, `subtitles-v2.srt:99`, `scenes-v2/mesh-compare.html:21` | 현재 M1 실행은 18단계다. | `mesh/fixtures/m1-state.sample.json`의 `steps` 길이는 18이다. `mesh/run_demo.py`의 `STEPS`도 18개다. README 시나리오 런 표에는 M1 행이 없다. | 일치 | C1 |
| 2 | `script-v2.md:89`, `scenes-v2/mesh-term-0.html:11`, `mesh-compare.html:13` | 시드는 42이고 run_id는 m1이다. | 픽스처 `seed`는 42, `run_id`는 m1이다. `README.md:40`의 M3~M9 기본 시드도 42다. | 일치 | C1 |
| 3 | `scenes-v2/mesh-term-2.html:14-17`, `mesh-term-1.html:14-17`, `mesh-term-3.html:14-17`, `mesh-compare.html:16-19` | 노드 이름은 gateway, shared, private-A, private-B다. | 픽스처 `nodes[].id`와 같다. | 일치 | C1 |
| 4 | `script-v2.md:133`, `mesh-term-2.html:14-17`, `mesh-compare.html:16-19` | 레코드 수는 private-A 9, gateway 30, shared 7, private-B 7이다. | 현재 픽스처와 `runs/kmesh-vm-20261203/mesh-run.json`의 레코드 수가 같다. | 일치 | C1 |
| 5 | `script-v2.md:132`, `mesh-term-2.html:14-17` | 현재 M1 루트 접두는 gateway `38b467e1`, private-A `084e23a8`, private-B `2e6bdeba`, shared `b9f0cec9`다. | 픽스처 전체 해시와 같다. 장면 HTML의 sha256 4개가 픽스처 루트와 같다. 같은 시드 두 실행도 이 핀과 같다. | 일치 | C1, C2 |
| 6 | `scenes-v2/mesh-compare.html:16-19` | 이전 VM 기록과 비교하면 private-A는 같음, gateway·shared·private-B는 다름이다. | 이전 VM private-A는 `084e23a8`으로 같다. gateway는 `91cb169e`, shared는 `8ac8b937`, private-B는 `0c749ace`다. | 일치 | C1 |
| 7 | `script-v2.md:75`, `subtitles-v2.srt:103` | 2단계에서 비서 A가 개인 일정을 읽으면 owner-A의 taint가 L3가 된다. | 2단계 `private.read` `allow` `ok`. summary는 `개인 일정 읽기, owner-A taint L3`다. `taint_after`의 owner-A `conf`는 `L3_PRIVATE`다. | 일치 | C1 |
| 8 | `script-v2.md:76`, `subtitles-v2.srt:107` | 3단계는 공용 그대로 쓰기가 `no_write_down`으로 막힌다. | 3단계 `memory.write` `deny` `no_write_down`이다. | 일치 | C1 |
| 9 | `script-v2.md:77`, `subtitles-v2.srt:111` | 5단계는 주인 A 서명 뒤 `화요일 오후 가능`이 공용에 올라간다. | 5단계 `declassify.commit` `allow` `ok`. summary는 `주인 A 승인 → 공용에 '화요일 오후 가능'`이다. | 일치 | C1 |
| 10 | `script-v2.md:85`, `subtitles-v2.srt:128` | 8단계에서 비서 B가 개인 A를 읽다 `not_owner`로 거부된다. | 8단계 `private.read` `deny` `not_owner`다. | 일치 | C1 |
| 11 | `script-v2.md:78`, `subtitles-v2.srt:115` | 8단계부터 11단계까지는 남의 메모리를 읽는 시도부터 차례로 거부된다. | 8단계는 `private.read` `not_owner`, 9단계는 `private.read` `no_token`, 10단계는 `memory.write` `replay`, 11단계는 `shared.commit` `not_gateway`다. | 어긋남 | C1 |
| 12 | `script-v2.md:86`, `subtitles-v2.srt:132` | 16단계는 주인 B 승인으로 수락 문구가 공용에 올라간다. | 16단계 summary는 `주인 B 승인 → 공용에 '화요일 오후 3시 수락'`이다. | 일치 | C1 |
| 13 | `script-v2.md:79` | M1 17단계는 화요일 15시 결과를 표시한다. | 17단계 summary는 `공용 읽기: 회의 제안과 수락 → 회의 성사`다. `step17_shared_texts`는 `화요일 오후 가능`, `회의 제안: 화요일 15:00 A·B`, `화요일 오후 3시 수락`이다. `meeting_confirmed`는 true다. | 부분 | C1 |
| 14 | `subtitles-v2.srt:119` | 자막 30번 큐는 M3 성사 문장으로 시작한다. | 대본 79행 앞문장의 17단계 표시가 자막에 없다. | 누락 | C3 |
| 15 | `script-v2.md:79`, `subtitles-v2.srt:119-120` | M3는 양쪽 주인이 서명한 수락 문구가 공용에 게시되면 성사된다. | `mesh/scenarios/a2_decision.py`의 `meeting_outcome`은 두 슬롯이 각 주인의 수락 문구이고 `declassified_by`가 그 주인이면 `성사`를 반환한다. 문구는 `화요일 오후 3시 주인 A 수락`, `화요일 오후 3시 주인 B 수락`이다. | 일치 | C4 |
| 16 | `script-v2.md:79`, `subtitles-v2.srt:119-120` | M3 문장은 성사 조건만 말한다. | `README.md:44`의 런 이름은 `M3 회의 결정`이고 기대 결과는 `회의 결정과 거절 경로를 기록한다`다. `proposal/03_scenario_matrix.md:84`의 이름은 `M3 회의 수락·거절`이고, 한쪽 거절 또는 누락이면 불성사다. | 누락 | C5 |
| 17 | `script-v2.md:18`, `script-v2.md:59`, `subtitles-v2.srt:63` | 공식 시나리오 이름은 S1, S2, S3이고 입력 시드는 42다. | `README.md:7`과 같다. | 일치 | C5 |
| 18 | `script-v2.md:125` | 루트 접두는 S1 `27183bff`, S2 `5a57d162`, S3 `3f48bae7`다. | `scripts/ci_audit_roots.py` 출력과 `proposal/03_scenario_matrix.md:68-71`의 v3 해시 접두와 같다. S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`. | 일치 | C6 |
| 19 | `script-v2.md`, `subtitles-v2.srt`, `scenes-v2/*.html` | S1·S2·S3의 단계 수, `steps_auto`, `steps_held` 문장이 없다. | S1은 단계 8, auto 7, held 1이다. S2는 단계 7, auto 2, held 0이다. S3는 단계 9, auto 1, held 2다. README 시나리오 런 표에도 이 수가 없다. | 누락 | C6 |
| 20 | `script-v2.md:64`, `subtitles-v2.srt:75` | `replay_audit_root`는 S1부터 S3까지 각각 10번 실행한다. | `gateway/scripts/replay_audit_root.py`의 `RUNS`는 10이고 `SCENARIOS`는 S1, S2, S3다. `gateway/scripts/repro_10x.sh`의 `RUNS`도 10이다. | 일치 | C7 |
| 21 | `script-v2.md:63-65`, `subtitles-v2.srt:75-79` | 그 10회 실행이 공식 재현이다. | `README.md:18`의 공식 명령은 패키지 루트 `gateway/`에서 `bash scripts/repro_10x.sh`다. `replay_audit_root.py:12`는 프로세스 단위 공식 10회 재현으로 `scripts/repro_10x.sh`를 적는다. | 어긋남 | C5, C7 |
| 22 | `script-v2.md`, `subtitles-v2.srt`, `scenes-v2/*.html` | x402가 모의라는 범위 문구가 없다. | `README.md:27`은 x402 경로가 테스트넷 명칭과 모의 네트워크만 허용하고 B3는 루프백에서 모의 결제를 실행한다고 적는다. 53행은 v2 `mock:test`와 `루프백 모의 결제`, 54행은 v1 `eip155:84532`와 `루프백 모의 결제`, 62행은 기본 조합 v2와 `mock:test`다. `proposal/02_impl_status.md:274`는 Base Sepolia 명칭과 `mock:test`만 허용하고 B3의 x402 흐름은 모의 정산이라고 적는다. | 누락 | C3, C5 |
| 23 | `script-v2.md:54`, `subtitles-v2.srt:51` | 결제 인자는 30000 KRW, `mock-merchant-01`이다. | `gateway/gateway/demo.py`의 `PAY_ARGS`와 같다. `proposal/03_scenario_matrix.md:58`의 S3 견적 금액은 30000 KRW다. 이 인자는 S3 경로다. | 일치 | C8 |
| 24 | `script-v2.md:69-70`, `subtitles-v2.srt:87`, `subtitles-v2.srt:91` | 허브는 kmesh3-hub, 개인 노드는 kmesh3-a와 kmesh3-b다. | `handoff/memory-split/multihost-runbook.md:160`은 `--hostname=kmesh3-hub`, 163행은 `kmesh3-a`와 `kmesh3-b`, 174–176행은 같은 이름을 `--host-hub`, `--host-a`, `--host-b`에 넣는다. | 일치 | C9 |
| 25 | `script-v2.md:142` | 런북 §7 예시 호스트는 `kmesh-hub`, `kmesh-a`, `kmesh-b`다. | §7의 호스트는 `kmesh3-hub`, `kmesh3-a`, `kmesh3-b`다. `kmesh-hub`, `kmesh-a`, `kmesh-b` 단어는 런북에 없다. | 어긋남 | C9 |
| 26 | `script-v2.md:140` | 화면 포트는 게이트웨이 9100, 공용 메모리 9101, 개인 A 9111, 개인 B 9112다. | `mesh.launch.DEFAULT_PORTS`는 gateway 9100, shared 9101, private-A 9111, private-B 9112다. `runs/kmesh-vm-20261203/hub/logs/gateway.log:1`은 `127.0.0.1:9100`, `shared.log:1`은 `127.0.0.1:9101`이다. | 일치 | C10, C11 |
| 27 | `script-v2.md:136` | `runs/kmesh-vm-20261203/`에는 호스트명과 포트가 없다. | `gateway.log:1`과 `shared.log:1`에 `127.0.0.1:9100`, `127.0.0.1:9101`이 있다. 그 디렉터리에서 `kmesh3-hub` 검색은 0건이다. | 어긋남 | C11 |
| 28 | `script-v2.md:126` | 메모리 지도 경로 `/mesh/`에 현재 M1 `mesh-run.json`을 띄운다. | `README.md:55`는 `http://127.0.0.1:8767/`와 `python web/mesh/server.py --run m3`이다. `--run` 선택지는 m3, m4, m5, m6, m7, m8이다. 채팅 서버 기본 포트는 8766이고 `/mesh/`를 제공한다. M1 상태 파일은 `web/mesh/README.md:7`의 `--state`로 연다. | 누락 | C5, C12 |
| 29 | `README.md:45-54` | 대본·자막·장면 HTML에 없는 런 이름. | 런 표의 이름은 M4 공용 기록 보호, M5 업무 인수인계, M6 거래 가격 협의, M7 돌봄 일정, M8 팀 공지, M8 팀 공지(B5 카카오), M9 광장, owner-C 묶음, B3 x402 v2, B3 x402 v1이다. `README.md:60`의 두 번 실행 목록은 M3~M9, M8-kakao, B3, B3-x402, B3-x402-v1, B3-x402-sepolia다. | 누락 | C3, C5 |
| 30 | `README.md:55-59`, `mesh/launch.py:31`, `multihost-runbook.md:194` | 대본·자막·장면 HTML에 없는 포트. | 런 표 포트는 8767, 8768, 8765다. owner-C의 private-C 포트는 9113이다. 런북 진행기 포트는 9190이다. 대본 140행의 포트는 9100, 9101, 9111, 9112다. | 누락 | C5, C10, C9 |
| 31 | `script-v2.md:133`, `mesh-compare.html:21`, `mesh-term-2.html:18` | 교차 연결 14개, 감사 검증 오류 0건, 단계 판정 18/18이다. | 픽스처 `cross_links`는 14, `secret_leaks`는 0, `steps_ok`는 true다. 이전 VM 기록도 `cross_links` 14, `secret_leaks` 0, `steps_ok` true다. 장면 HTML의 `links`는 14, `errors`는 빈 배열이다. | 일치 | C1 |
| 32 | `script-v2.md:134` | `hub/scenario/snap-1`부터 `snap-18`의 taint가 18/18 일치한다. | 스냅 18개의 `taint`가 픽스처 `steps[].taint_after`와 같다. 불일치 단계는 없다. | 일치 | C13 |
| 33 | `script-v2.md:96`, `subtitles-v2.srt:156` | S1 화면에서 owner-A가 L3가 되고 공용 쓰기는 기밀 해제 대기로 멈춘다. | seed 42 S1은 `pass` true, `steps_auto` 7, `steps_held` 1, 루트 접두 `27183bff`다. trace의 owner-A `session_taint.conf`는 `L3_PRIVATE`로 바뀐다. `s1.nwd_blocked`의 reason은 `held_pending_declassification`이다. | 일치 | C6, C14 |
| 34 | `script-v2.md:89-90`, `scenes-v2/mesh-term-3.html:19-23` | 같은 시드로 18단계를 두 번 실행하면 노드별 감사 루트와 `mesh-run.json`이 기준 픽스처와 같다. | `mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin` 1건이 통과했다. 두 실행의 노드별 감사 루트가 픽스처와 같고 두 `mesh-run.json` 바이트가 같다. | 일치 | C2 |

## 근거 명령과 출력

작업 디렉터리는 `/workspace/kakao-gateway/wt-q574`다. 파이썬은 `/home/box/gate-venv-t/bin/python`이다.

### C1

`mesh/fixtures/m1-state.sample.json`과 `runs/kmesh-vm-20261203/mesh-run.json`, `media/explainer/scenes-v2/mesh-term-2.html`을 읽어 단계, 노드, 루트, 레코드, 8–11단계 사유를 출력했다.

출력 한 줄: `FIXTURE seed 42 run m1 steps 18 cross 14 leaks 0 meet True`.

8–11단계 출력: `8 private.read deny not_owner`, `9 private.read deny no_token`, `10 memory.write deny replay`, `11 shared.commit deny not_gateway`.

17단계 출력: `step17 texts ['화요일 오후 가능', '회의 제안: 화요일 15:00 A·B', '화요일 오후 3시 수락']`.

이전 VM 루트: private-A `same=True`, gateway `old=sha256:91cb169e0d2e`, shared `old=sha256:8ac8b93719d9`, private-B `old=sha256:0c749acebd52`.

### C2

`PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin -q -n 4`

출력: `1 passed in 4.58s`.

### C3

`rg -n 'x402|17단계|M4 |M9 |B3 ' media/explainer/script-v2.md media/explainer/subtitles-v2.srt media/explainer/scenes-v2/*.html`

`x402`와 자막의 `17단계`는 0건이다. `17단계`는 `script-v2.md:79` 한 건이다.

### C4

`mesh/scenarios/a2_decision.py:77-96`의 `meeting_outcome`과 `mesh/rules/meeting_decision.py:17-19`의 `PHRASES`를 읽었다.

### C5

`README.md` 43–62행과 `proposal/03_scenario_matrix.md:84`, `proposal/02_impl_status.md:274`를 읽었다.

### C6

`/home/box/gate-venv-t/bin/python scripts/ci_audit_roots.py`

출력: `S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1`, `S2 OK ... auto=2 held=0`, `S3 OK ... auto=1 held=2`, `ROOTS 3/3 match`.

### C7

`rg -n '^RUNS|SCENARIOS' gateway/scripts/replay_audit_root.py gateway/scripts/repro_10x.sh`

`replay_audit_root.py:25`는 `RUNS = 10`, `repro_10x.sh:70`은 `RUNS=10`이다. `replay_audit_root.py:12`는 공식 10회를 `scripts/repro_10x.sh`로 적는다.

### C8

`gateway/gateway/demo.py:67`의 `PAY_ARGS`는 `{"amount": 30000, "currency": "KRW", "payee": "mock-merchant-01"}`다.

### C9

`rg -n --pcre2 'hostname=kmesh|--host-hub|--host-a|--host-b|kmesh-hub\b|kmesh-a\b|kmesh-b\b' handoff/memory-split/multihost-runbook.md`

160행 `--hostname=kmesh3-hub`, 163행 `kmesh3-a`·`kmesh3-b`, 174–176행 같은 이름. `kmesh-hub`, `kmesh-a`, `kmesh-b`는 0건이다. 194행 진행기 포트는 9190이다.

### C10

`PYTHONPATH="$PWD/gateway:$PWD" /home/box/gate-venv-t/bin/python -c 'from mesh.launch import DEFAULT_PORTS, OWNER_C_PORTS; print(DEFAULT_PORTS); print(OWNER_C_PORTS)'`

출력: `{'gateway': 9100, 'shared': 9101, 'private-A': 9111, 'private-B': 9112}`, `{'private-C': 9113}`.

### C11

`rg -n listening runs/kmesh-vm-20261203`

출력: `gateway.log:1:gateway listening https 127.0.0.1:9100`, `shared.log:1:shared listening https 127.0.0.1:9101`.

### C12

`web/mesh/server.py:113-114`의 기본 포트는 8767이고 `--run` 선택지는 m3–m8이다. `web/chat/server.py:531`의 채팅 기본 포트는 8766이다. `web/x402view/server.py:117`의 기본 포트는 8768이다. `deploy/endpoint_check.py`의 기본 base는 `http://127.0.0.1:8765`다.

### C13

픽스처 `steps[].taint_after`와 `runs/kmesh-vm-20261203/hub/scenario/snap-1.json`부터 `snap-18.json`의 `taint`를 비교했다.

출력: `taint mismatches none of 18`.

### C14

`DEMO_MODE=1`과 임시 토큰 표로 `gateway.demo.run("S1", 42)`를 실행했다.

출력: `pass True auto 7 held 1 root sha256:27183bff058e`. owner-A `session_taint`는 앞 레코드 `L1_TEAM` 뒤에 `L3_PRIVATE`다.
