# B45 보고: live_regression_attacks 측정값 연결 (개발6, 2026-12-02 KST)

- 브랜치 `feature/metrics-attacks`, 기준 `origin/main` d604f0c6d2eda1f610863d9e6228e9d3e3188a63
- 커밋(기준 위로 순서대로): `589d632` CI 게이트 파일 이전(`ci/gate-automation-r12b`에서 가져옴), `b4c7a85` 러너 `scripts/ci_attacks.py`, `9a60757` metrics 연결과 결과 파일. 이 보고서 커밋이 마지막이며 최종 SHA는 전달 메시지에 적는다.

## 측정값

`security/live-regression/attacks`의 `test_attacks*.py` 13개를 직렬로 실행했다(`unshare -n -U --map-current-user`, HOME·TMPDIR는 /tmp 밖 작업 디렉터리).

| 항목 | 값 |
| --- | --- |
| 수집 | 1032 |
| 통과 | 1025 |
| xfail strict | 7 |
| XPASS | 0 |
| 실패 | 0 |
| 오류 | 0 |
| `allowed`(실패+오류+XPASS) | 0 |

- 제외한 파일 4개: `test_attacks_c4.py`(존재하지 않는 c4 모듈 `test_c4_session_split`을 import), `test_attacks7.pre-nonce16.py`와 `test_attacks8.pre-nonce16.py`(수정 전 스냅샷), `test_probe_e2r7.py`(`test_attacks*` 집합 밖의 탐침). 제외 사실과 이유는 결과 파일의 `excluded`와 metrics 출력의 `excluded_files`에 남는다. c4가 들어오면 러너의 `C4` 제외 줄을 지운다.
- xfail strict 7건은 알려진 미수정 재현이다(extmcp 4, send 1, attacks17 2). 수정되면 XPASS로 신호가 나므로 `allowed`에 들어간다.
- 병렬 실행(`-n 4`)에서는 `test_attacks13.py::test_r8_signer_framing_and_peer`가 1회 실패했고(`assert 1 is None`), 단독 3회와 직렬 전체 실행 2회는 통과했다. 이 때문에 러너는 기본 직렬(`--jobs 1`)이다. 병렬 시 불안정 목록에 추가할 후보다.

## 연결 방식

공격 회귀 전체 실행은 직렬로 약 2분 50초라 metrics의 30초 제한(`test_c11_metrics.py`)에 맞지 않는다. 그래서 두 부분으로 나눴다.

1. `scripts/ci_attacks.py`(gateway/ 밖)가 공격 회귀를 실행해 `gateway/docs/live-regression-attacks.json`을 쓴다. 파일에는 개수, 시험 파일별 sha256, 제외 목록, netns 사용 여부, 파일별 합계가 있다. 시각·경로·pid·소요 시간은 없다. `--check`는 새 실행 결과를 기록 파일과 비교만 한다.
2. `gateway/scripts/metrics_attacks.py`(새 모듈)가 이 파일을 읽어 metrics 항목을 만든다. 저장소 안에서는 시험 파일 sha256과 파일 이름 집합이 기록과 같을 때만 `measured`, 다르면 `stale`이다. `security/` 디렉터리가 없는 gateway 단독 배포에서는 `recorded_unverified`, 결과 파일이 없으면 `not_measured`, 깨졌으면 `invalid`다.
3. `gateway/scripts/metrics.py`는 import 한 줄 추가와 `not_measured` 줄 한 줄 교체만 했다.

metrics 출력의 `live_regression_attacks`:
`{"allowed":0,"collected":1032,"errors":0,"excluded_files":["test_attacks7.pre-nonce16.py","test_attacks8.pre-nonce16.py","test_attacks_c4.py","test_probe_e2r7.py"],"failed":0,"files":13,"known_open_xfail_strict":7,"netns":true,"passed":1025,"status":"measured","xfail_strict":7,"xpass":0}`

`allowed`는 "검증 기대가 깨진 공격 시험 수"로 정의했다(failed+errors+XPASS). xfail strict를 `allowed`에 넣을지는 개발총괄이 정한다. 지금은 `known_open_xfail_strict`로 따로 낸다.

기존 `test_c11_metrics.py`에 assert 2줄을 추가했다(상태가 measured 또는 recorded_unverified이고 `allowed`가 0). 새 시험 파일은 만들지 않았다.

## 바이트 동일 확인

- `C11_METRICS=1 python gateway/scripts/metrics.py`를 2회 실행해 `cmp` 결과 동일(2390바이트, 끝줄 `sha256:d750f3cd5aa0a7efd5bb0f496cf97b98d327b508f4c2c4df4a802f640d9234ec`). 다른 cwd에서 절대 경로로 실행한 출력도 같다.
- 러너를 2회 실행해 만든 결과 JSON 두 개도 `cmp`로 동일하다.
- 결과 JSON의 `source_commit`은 실행 시점의 HEAD이므로 커밋이 바뀌면 파일 내용이 달라진다. 이 필드는 metrics 출력과 `--check` 비교에 쓰이지 않는다.

## feature/metrics와의 충돌

- 개발7의 r12b 기준 브랜치 `origin/feature/metrics-r12b`는 `gateway/docs/contract.md`, `gateway/tests/test_c11_leak_bits.py`, `handoff/dev7-metrics-report.md`, `scripts/metrics_leak_bits.py` 4개만 추가·수정하고 `gateway/scripts/metrics.py`는 건드리지 않는다. `git merge-tree --write-tree`로 이 브랜치와 가상 병합한 결과 충돌 0건(트리 4a3d692f…)이다. 병합 결과의 `gateway/` 트리 ID는 `a6ff93d01500791ef1bb24f72f0145580af99878`이다.
- 옛 `origin/feature/metrics`(기준 e9d2e5e)와도 충돌 0건이다.

## P23

`gateway/` 안 파일을 바꿨으므로 고정 트리가 달라진다. `live-p23.yml`은 고치지 않았다.

- 기대 트리: `5a562fa0512bb18ad88c056e2be1391e4a258d89`
- 이 브랜치의 새 `gateway/` 트리 ID: `d39d1a7cb547cbc9f53d4144c6fea377929c5b56`
- `LIVE-P23` 워크플로는 이 브랜치에서 실패한다. 갱신은 개발총괄 결정이다. 결과 파일(`gateway/docs/live-regression-attacks.json`)을 다시 만들면 이 값도 바뀐다.

## 게이트 표 (`--skip-mutants --skip p23`, `-n 4`)

```
STAGE     | RESULT | VALUE                                       | NOTE
pytest    | PASS   | 689 passed, 0 failed, 0 skipped, 0 errors   | -
mutants   | SKIP   | -                                           | -
roots     | PASS   | 3/3 match                                   | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949
gitleaks  | PASS   | history=0 tree=0                            | baseline=32
p23       | SKIP   | -                                           | -
diffcheck | PASS   | clean                                       | -
OVERALL: PASS
```

p23만 따로 돌린 값은 `FAIL`, 새 트리 `d39d1a7c…`(위와 같음). 변이 검사는 돌리지 않았다.

## 사용법

```
python3 scripts/ci_attacks.py                 # 직렬 실행 후 gateway/docs/live-regression-attacks.json 갱신
python3 scripts/ci_attacks.py --check         # 쓰지 않고 기록과 비교
C11_METRICS=1 python3 gateway/scripts/metrics.py
```

시험 파일(`security/live-regression/attacks/test_attacks*.py`)을 바꾸면 metrics는 `stale`이 되므로 러너를 다시 돌려 결과 파일을 갱신한다.

## 구현 메모

`metrics_attacks.py`와 `metrics.py` 변경은 codex로 만들었다. 공격 회귀 러너는 codex가 거절해 직접 작성했다.

## GitHub Actions (커밋 a20f34f push)

- `gate` run #5, id 46763276399, https://github.com/Kairose-master/kakao-ai-gateway/actions/runs/46763276399 — 결과 failure. 잡 로그의 표: pytest PASS(689), roots PASS(3/3), gitleaks PASS(history=0 tree=0), diffcheck PASS, p23 FAIL(트리 `d39d1a7c…`, 로컬 계산과 같음). 변이 잡은 skipped. 실패 원인은 P23 트리 불일치 하나다.
- `LIVE-P23` run id 46763276550 — 결과 failure(예상한 실패, 같은 트리 불일치).
- 위 SHA 이후 이 보고서만 바뀐 커밋은 같은 결과를 낸다. P23 기대값을 `d39d1a7c…`로 갱신하면 두 워크플로가 통과할 것으로 본다(`gateway/` 안 파일을 더 바꾸지 않는 조건).
