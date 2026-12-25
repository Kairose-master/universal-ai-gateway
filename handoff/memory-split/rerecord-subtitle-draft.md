# 재녹화 장면 자막 초안

기준은 작업 시작 때 `integration/r21`의 `c14071c36472516f55444cd0cb4721004f4c8114`다. 동결은 2026-12-09다. 문장을 붙일 화면은 장면 09, 장면 10, 장면 11, `mesh-compare`다. 기존 `media/explainer/subtitles-v2.srt`와 `media/explainer/script-v2.md`는 고치지 않는다.

`handoff/q513-report.md:40`은 기존 영상 03:18의 번인 자막이 네 노드가 VM 기록과 같다고 말한다고 적는다. 아래 문장은 시드 42, run_id m1의 현재 실행과 `runs/kmesh-vm-20261203/mesh-run.json`을 노드별로 대조한 결과다. 비교 칸의 같음·다름은 `media/explainer/scenes-v2/mesh-compare.html:16-19`와 같다.

`scripts/ci_audit_roots.py:12-16`의 `EXPECTED`는 공식 S1, S2, S3다. 이번 실행은 S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`으로 3/3 일치했다. 이 세 값은 아래 M1 노드 루트 네 개와 다른 문자열이다. 노드별 같음·다름의 출처는 M1 샘플 실행, VM `mesh-run.json`, `mesh-compare.html`이다.

## 문장

| 장면 | 시각 | 자막 문장 | 근거 |
| --- | --- | --- | --- |
| 09 메모리 지도 | 02:15.18–02:49.67 | 메모리 지도는 시드 42, run_id m1의 현재 루프백 실행을 단계 1부터 단계 18까지 보여 준다. | `media/explainer/script-v2.md:21`, `media/explainer/script-v2.md:126`. `mesh/fixtures/m1-state.sample.json:2-3`. 실행 출력 `steps 18`, `sample_same`. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 카드는 왼쪽부터 개인 A 084e23a8e2c7 감사 9건, 게이트웨이 38b467e19b1d 감사 30건, 공용 b9f0cec95a7c 감사 7건, 개인 B 2e6bdebad953 감사 7건이다. | `web/mesh/static/memory_map.js:27`, `web/mesh/static/memory_map.js:31-32`, `web/mesh/static/memory_map.js:78-79`. `mesh/fixtures/m1-state.sample.json:6-12`, `:15-21`, `:24-30`, `:33-39`. 앞 12자는 `audit_root`에서 `sha256:`을 뺀 뒤 12자다. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 2단계에서 비서 A가 개인 일정을 읽고, owner-A의 taint는 L1_TEAM에서 L3_PRIVATE로 바뀐다. 카드 표기는 A L3이다. | `mesh/fixtures/m1-state.sample.json:77-80`, `:89-118`. 화면 표기는 `web/mesh/static/memory_map.js:76-77`의 `conf` 앞 토큰이다. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 3단계에서 읽은 일정을 공용에 쓰는 시도는 decision deny, reason_code no_write_down, HTTP 403이다. | `mesh/fixtures/m1-state.sample.json:123-143`. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 5단계에서 주인 A의 기밀 해제 커밋이 허용되고, 공용 항목 avail-tue-pm의 본문은 화요일 오후 가능이다. | `mesh/fixtures/m1-state.sample.json:191-224`, `:673-675`. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 8단계는 not_owner, 9단계는 no_token, 10단계는 replay, 11단계는 not_gateway로 거부된다. | `mesh/fixtures/m1-state.sample.json:295-316`, `:329-350`, `:363-384`, `:397-418`. 네 단계의 decision은 deny다. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 개인 A의 감사 루트 084e23a8e2c7과 감사 9건은 q470 이전 VM 기록과 같다. | `mesh/fixtures/m1-state.sample.json:11-12`. `runs/kmesh-vm-20261203/mesh-run.json:11-12`. 실행 출력 `private-A root_eq True records_eq True`. `media/explainer/scenes-v2/mesh-compare.html:16`의 비교 칸은 같음이다. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 게이트웨이 감사 루트 38b467e19b1d는 q470 이전 VM 기록 91cb169e0d2e와 다르다. 감사 30건은 VM 기록과 같다. | `mesh/fixtures/m1-state.sample.json:20-21`. `runs/kmesh-vm-20261203/mesh-run.json:20-21`. 실행 출력 `gateway root_eq False records_eq True`. `mesh-compare.html:17`의 비교 칸은 다름이다. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 공용 감사 루트 b9f0cec95a7c는 q470 이전 VM 기록 8ac8b93719d9와 다르다. 감사 7건은 VM 기록과 같다. | `mesh/fixtures/m1-state.sample.json:29-30`. `runs/kmesh-vm-20261203/mesh-run.json:29-30`. 실행 출력 `shared root_eq False records_eq True`. `mesh-compare.html:18`의 비교 칸은 다름이다. |
| 09 메모리 지도 | 02:15.18–02:49.67 | 개인 B의 감사 루트 2e6bdebad953은 q470 이전 VM 기록 0c749acebd52와 다르다. 감사 7건은 VM 기록과 같다. | `mesh/fixtures/m1-state.sample.json:38-39`. `runs/kmesh-vm-20261203/mesh-run.json:38-39`. 실행 출력 `private-B root_eq False records_eq True`. `mesh-compare.html:19`의 비교 칸은 다름이다. |
| 10 나란히 보기 | 02:49.67–03:06.58 | 나란히 보기에서 왼쪽 열 제목은 컴퓨터 A 시점이고, 오른쪽 열 제목은 컴퓨터 B 시점이다. | `media/explainer/script-v2.md:22`. `web/mesh/static/memory_map.js:178`, `web/mesh/static/memory_map.js:329`. `view=split`일 때 열 순서는 컴퓨터 A, 지도, 컴퓨터 B다. |
| 10 나란히 보기 | 02:49.67–03:06.58 | 노드 카드의 감사 접두사와 건수는 개인 A 084e23a8e2c7 감사 9건, 게이트웨이 38b467e19b1d 감사 30건, 공용 b9f0cec95a7c 감사 7건, 개인 B 2e6bdebad953 감사 7건이다. | 장면 09와 같은 상태 파일이다. `web/mesh/static/memory_map.js:78-79`. `mesh/fixtures/m1-state.sample.json:11-12`, `:20-21`, `:29-30`, `:38-39`. 실행 출력 `sample_same`. |
| 10 나란히 보기 | 02:49.67–03:06.58 | 8단계에서 비서 B가 개인 A를 읽으려다 decision deny, reason_code not_owner, HTTP 403으로 거부된다. | `mesh/fixtures/m1-state.sample.json:295-316`. 화면 주소는 `?view=split&step=8`이다. `mesh.run_demo` 출력 8행은 `private.read deny not_owner`다. |
| 10 나란히 보기 | 02:49.67–03:06.58 | 16단계에서 주인 B의 기밀 해제 커밋이 허용되고, 공용 항목 reply-tue-1500의 본문은 화요일 오후 3시 수락이다. | `mesh/fixtures/m1-state.sample.json:567-600`, `:693-695`. 화면 주소는 `?view=split&step=16`이다. `mesh.run_demo` 출력 16행은 `declassify.commit allow ok`다. |
| 10 나란히 보기 | 02:49.67–03:06.58 | 개인 A의 감사 루트는 q470 이전 VM 기록과 같다. 게이트웨이, 공용, 개인 B의 감사 루트는 각 노드의 q470 이전 VM 기록과 다르다. | 실행 출력 `private-A root_eq True`, `gateway root_eq False`, `shared root_eq False`, `private-B root_eq False`. `mesh-compare.html:16-19`. |
| 10 나란히 보기 | 02:49.67–03:06.58 | 레코드 수는 개인 A 9, 게이트웨이 30, 공용 7, 개인 B 7이다. 이 네 수는 q470 이전 VM 기록과 같다. | `mesh/fixtures/m1-state.sample.json:12`, `:21`, `:30`, `:39`. `runs/kmesh-vm-20261203/mesh-run.json:12`, `:21`, `:30`, `:39`. 실행 출력 네 노드 `records_eq True`. |
| 11 루프백 비교 | 03:06.58–03:18.19 | 시드 42, run_id m1로 18단계를 두 디렉터리에서 실행한다. | `media/explainer/script-v2.md:23`. `media/explainer/scenes-v2/mesh-term-1.html:11-12`. `media/explainer/scenes-v2/mesh-term-3.html:19-21`. 실행 명령은 `--seed 42 --run-id m1` 두 번이다. |
| 11 루프백 비교 | 03:08.58–03:11.58 | verify_audit는 ok true, 교차 연결 14개, 오류 0건이다. 노드 순서는 gateway 레코드 30, shared 레코드 7, private-A 레코드 9, private-B 레코드 7이다. | `media/explainer/scenes-v2/mesh-term-1.html:13-17`. 실행 출력 두 건의 `verify_audit` JSON. `handoff/memory-split/rerecord-shotlist.md:16`의 3.0초는 03:08.58–03:11.58이다. |
| 11 루프백 비교 | 03:08.58–03:11.58 | gateway 감사 루트는 sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849이다. | `media/explainer/scenes-v2/mesh-term-1.html:14`. `mesh/fixtures/m1-state.sample.json:20`. 실행 출력 gateway `audit_root`. |
| 11 루프백 비교 | 03:08.58–03:11.58 | shared 감사 루트는 sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3이다. | `media/explainer/scenes-v2/mesh-term-1.html:15`. `mesh/fixtures/m1-state.sample.json:29`. 실행 출력 shared `audit_root`. |
| 11 루프백 비교 | 03:08.58–03:11.58 | private-A 감사 루트는 sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088이다. | `media/explainer/scenes-v2/mesh-term-1.html:16`. `mesh/fixtures/m1-state.sample.json:11`. 실행 출력 private-A `audit_root`. |
| 11 루프백 비교 | 03:08.58–03:11.58 | private-B 감사 루트는 sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa이다. | `media/explainer/scenes-v2/mesh-term-1.html:17`. `mesh/fixtures/m1-state.sample.json:38`. 실행 출력 private-B `audit_root`. |
| 11 루프백 비교 | 03:08.58–03:18.19 | 두 B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`으로 같다. | `handoff/memory-split/recording-order-r22-final.md:27`의 기대 판정 문장을 옮겼다. 명령은 같은 파일 `:105`의 `jq -r '.audit_root' "$TAKES/b3-mock.json" "$TAKES/b3-x402.json"`이고, 입력은 B3 리허설 `:90-92`의 출력이다. 핀은 `scripts/scenario_roots.json:43-48`의 `B3`, `B3-x402`다. 실행 출력 `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`. 이 줄의 시작 초는 정하지 않았다. M1 검증 출력 뒤에 둔다. |
| 11 루프백 비교 | 03:11.58–03:18.19 | 두 번째 실행의 mesh-run.json은 첫 실행과 같고, 두 파일은 mesh/fixtures/m1-state.sample.json과 바이트가 같다. cmp 출력은 same이다. | `media/explainer/scenes-v2/mesh-term-3.html:19-23`. 실행 출력 `same`, `sample_same`. `handoff/memory-split/rerecord-shotlist.md:18`의 6.61초는 03:11.58–03:18.19이다. |
| mesh-compare | 03:18.19–03:24.79 | 표 상단 태그는 M1 실행 기록이고, 제목은 현재 M1 감사 루트와 이전 VM 기록 비교이다. 부제는 시드 42, run_id m1, 현재 루프백 실행 기준이다. | `media/explainer/scenes-v2/mesh-compare.html:11-13`. `handoff/memory-split/rerecord-shotlist.md:19`의 6.60초는 03:18.19–03:24.79이다. `media/explainer/script-v2.md:23`의 장면 11 끝은 03:24.79이다. |
| mesh-compare | 03:18.19–03:24.79 | private-A 행은 레코드 9, sha256:084e23a8…eff088, 비교 칸 같음이다. 이 감사 루트와 레코드 9는 q470 이전 VM 기록과 같다. | `media/explainer/scenes-v2/mesh-compare.html:16`. `mesh/fixtures/m1-state.sample.json:11-12`. `runs/kmesh-vm-20261203/mesh-run.json:11-12`. 실행 출력 `private-A root_eq True records_eq True`와 short `sha256:084e23a8…eff088`. |
| mesh-compare | 03:18.19–03:24.79 | gateway 행은 레코드 30, sha256:38b467e1…24d849, 비교 칸 다름이다. 현재 감사 루트와 VM 기록 sha256:91cb169e0d2e7203dad9ef4dbe274ac995d48b388d016c63be30cdc4570a9781은 서로 다르다. 레코드 30은 VM 기록과 같다. | `media/explainer/scenes-v2/mesh-compare.html:17`. `mesh/fixtures/m1-state.sample.json:20-21`. `runs/kmesh-vm-20261203/mesh-run.json:20-21`. 실행 출력 `gateway root_eq False records_eq True`. |
| mesh-compare | 03:18.19–03:24.79 | shared 행은 레코드 7, sha256:b9f0cec9…c5bdd3, 비교 칸 다름이다. 현재 감사 루트와 VM 기록 sha256:8ac8b93719d9c2060b4d8da7cef8f7007b84ec5e7478db4515610c87c0d7f346은 서로 다르다. 레코드 7은 VM 기록과 같다. | `media/explainer/scenes-v2/mesh-compare.html:18`. `mesh/fixtures/m1-state.sample.json:29-30`. `runs/kmesh-vm-20261203/mesh-run.json:29-30`. 실행 출력 `shared root_eq False records_eq True`. |
| mesh-compare | 03:18.19–03:24.79 | private-B 행은 레코드 7, sha256:2e6bdeba…209ffa, 비교 칸 다름이다. 현재 감사 루트와 VM 기록 sha256:0c749acebd52a2a5f2393a6b3e4bebac11a483f03d1911316b721925d80dffd7은 서로 다르다. 레코드 7은 VM 기록과 같다. | `media/explainer/scenes-v2/mesh-compare.html:19`. `mesh/fixtures/m1-state.sample.json:38-39`. `runs/kmesh-vm-20261203/mesh-run.json:38-39`. 실행 출력 `private-B root_eq False records_eq True`. |
| mesh-compare | 03:18.19–03:24.79 | 하단 문구는 현재 루프백 두 실행의 mesh-run.json 일치, 단계 판정 18/18, 교차 연결 14개, 감사 검증 오류 0건이다. | `media/explainer/scenes-v2/mesh-compare.html:21`. 실행 출력 `same`, `step_judgement 18/18`, `cross_links=14`, `verify_audit`의 `links` 14와 `errors` 빈 배열. `mesh/fixtures/m1-state.sample.json:707-709`. |

`media/explainer/scenes-v2/mesh-term-2.html`은 `mesh-term-1.html`과 바이트가 같다. 장면 11 터미널의 앞 문장을 같이 쓴다. `handoff/memory-split/rerecord-shotlist.md:17`은 이 HTML이 기존 v2 조립에 없다고 적는다. `cmp` 종료 코드는 0이다.

## 실행 출력

저장소 루트에서 `PYTHONPATH=gateway:.`로 실행했다. 파이썬은 `/home/box/gate-venv-t/bin/python`이다. 시드 42, run_id m1을 임시 디렉터리 둘에 한 번씩 실행하고, 각 결과를 `mesh.verify_audit`로 `mesh/fixtures/m1-state.sample.json`과 대조했다. 이어서 두 `mesh-run.json`과 샘플 픽스처를 `cmp`했다. 노드 비교는 그 샘플과 `runs/kmesh-vm-20261203/mesh-run.json`의 `audit_root`, `records`다.

```text
{"ok": true, "nodes": {"gateway": {"audit_root": "sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849", "records": 30}, "shared": {"audit_root": "sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3", "records": 7}, "private-A": {"audit_root": "sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088", "records": 9}, "private-B": {"audit_root": "sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa", "records": 7}}, "links": 14, "errors": []}
{"ok": true, "nodes": {"gateway": {"audit_root": "sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849", "records": 30}, "shared": {"audit_root": "sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3", "records": 7}, "private-A": {"audit_root": "sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088", "records": 9}, "private-B": {"audit_root": "sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa", "records": 7}}, "links": 14, "errors": []}
same
sample_same
sample_seed 42 sample_run m1 steps 18
vm_seed 42 vm_run m1 vm_steps 18
step_judgement 18/18 steps_ok=True cross_links=14
private-A records 9 vm_records 9 root_eq True records_eq True short sha256:084e23a8…eff088
gateway records 30 vm_records 30 root_eq False records_eq True short sha256:38b467e1…24d849
shared records 7 vm_records 7 root_eq False records_eq True short sha256:b9f0cec9…c5bdd3
private-B records 7 vm_records 7 root_eq False records_eq True short sha256:2e6bdeba…209ffa
S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1
S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0
S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2
ROOTS 3/3 match
```

B3 두 런은 `gateway/`에서 `scripts.scenario_b3_copurchase --seed 42 --payment mock|x402 --json`을 실행하고 `audit_root`를 읽었다. 이어서 저장소 루트에서 `scripts/ci_scenario_roots.py B3 B3-x402`를 실행했다. 이 두 명령은 `PYTHONPATH` 없이 실행한다. `PYTHONPATH=gateway:.`를 두면 `gateway/`에서 `gateway/gateway/types.py`가 표준 `types`를 가려 실행이 실패한다.

```text
mock sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0
x402 sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0
B3 감사 루트 일치
B3-x402 감사 루트 일치
```
