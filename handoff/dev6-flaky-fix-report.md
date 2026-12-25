# 불안정 시험 수정 보고 (fix/flaky-r13-q151, 개발6, 2026-12-02 KST)

- 브랜치 `fix/flaky-r13-q151`
- 기준 `origin/integration/r13` 654e625cd125df2e26f44955cc670dfb4218f66a
- 올린 커밋: `d0060b6` (cherry-pick 288c656, `security/live-regression/attacks/test_attacks13.py`만). `9964041`은 공격 결과 JSON 갱신. 보고서 커밋이 마지막이며 최종 SHA는 전달 메시지에 적는다.

## 브랜치 구성

- q151(288c656)은 r13에 없었다. 부모는 1f7f67f이고, `test_attacks13.py`만 바꾼다. 654e625 위에 충돌 없이 cherry-pick됐다. 우선할 충돌은 없었다.
- `fix/flaky-r13`의 fb0148f는 건너뛰었다. r13에 이미 `95b8f14 test: widen P19 signer wait timeouts (dev6 patch)`가 있고, 대기 한도 20초는 같다. r13은 여기에 소켓 경로를 `signer-{pid}-{time_ns}.sock`로 바꿔 두어 fb0148f의 blob과 다르다(22줄 diff). 공식 패치를 다시 적용하면 그 경로 변경이 되돌아간다.
- CI 파일은 r13에 이미 있어 1b61a6e에서 다시 가져오지 않았다. `live-p23.yml`과 `scripts/signer_server.py`는 고치지 않았다.

## 동시 6×3 재현 (p19 recover + non_socket file/symlink)

시작 전 `pgrep`에 서명기 프로세스가 없었다. 인터프리터 `/workspace/kakao-gateway/gateway/.venv/bin/python`. 시각 2026-12-02 08:49:50–08:50:04 KST.

| 회차 | 종료 load(1·5·15분) | 결과 |
| --- | --- | --- |
| 시작 | 1.61, 2.44, 3.99 | — |
| 1 | 1.96, 2.50, 4.00 | 6/6 통과(각 3 passed, 3.37–3.43초) |
| 2 | 1.96, 2.50, 4.00 | 6/6 통과(3.29–3.42초) |
| 3 | 2.37, 2.57, 4.02 | 6/6 통과(3.52–3.97초) |

**실패 수 0/18.** 항목 1과 2 모두 실패 없음.

## 중복 서명기 종료 측정

시험 파일은 고치지 않고 `/tmp/dev6-work/dup-signer-measure.py`(커밋하지 않음)로, 살아 있는 리스너가 있는 Unix 소켓 경로에 같은 명령의 두 번째 서명기를 띄워 종료까지 시간과 코드, stderr를 봤다. 08:50:21–08:51:08 KST.

| 조건 | n | 종료 코드 | 소요(초) | 25초 초과 | stderr |
| --- | --- | --- | --- | --- | --- |
| 단독 | 30 | 모두 1 | min 0.6650, max 0.7203, 평균 0.6808 | 0 | `OSError: [Errno 98] Address already in use` |
| 동시 6×3 | 18 | 모두 1 | min 0.7148, max 1.1680, 평균 0.8013 | 0 | 같은 EADDRINUSE |

동시 실패가 없어 중단 상태(wchan)를 남길 자식은 없었다. 종료까지 약 0.7초인 것은 자식이 `scripts.signer_server`를 import한 뒤에야 `bind`에 닿기 때문이다.

## 직렬 pytest와 게이트

인터프리터 `/workspace/kakao-gateway/gateway/.venv/bin/python`, `GATE_JOBS=1`. xdist가 없어 `-n` 없이 실행했다.

JSON 갱신 전 같은 명령: 501 passed, 6 failed. 그중 `test_c11_metrics.py` 1건은 q151로 `test_attacks13.py` 해시가 바뀌어 기록 결과가 `stale`인 것이었다. `scripts/ci_attacks.py --no-netns`로 결과 파일을 다시 받았다(통과 1033, xfail strict 3, netns off, 수치는 r13의 b289dcd와 같다).

JSON 갱신 후 `ci_gate.sh --only pytest`:

```
pytest    | FAIL   | 502 passed, 5 failed, 0 skipped, 0 errors   | xdist unavailable, serial
```

요약줄 `5 failed, 502 passed in 41.75s`, 단계 소요 43초(08:55:36–08:56:19 KST). 남은 5건:

- `tests/test_demo_harness.py` 3개(`test_official_scenario_hashes`, `test_x1_result_hash`, `test_x1_external_injection_is_blocked`)
- `tests/test_workflow_replay.py` 2개(`test_workflow_hashes`, `test_replay_screen_schema_and_cursors`)

원인: `ValueError: unsafe external MCP path ownership or permissions: /tmp`. 정리된 r13(654e625) 사본에서 같은 6개 시험을 돌리면 c11은 통과하고 이 5건은 같은 오류로 실패한다. q151 반영의 결과가 아니다. `TMPDIR`을 `/home/box` 아래로 두면 이 5건은 통과한다. 다만 그 경로가 길어지면 p19 소켓 경로가 `AF_UNIX path too long`이 된다.

`ci_gate.sh --skip-mutants --skip p23 --skip pytest`:

```
roots     | PASS   | 3/3 match                                   | S1=27183bff058e6df3 S2=5a57d162134cb289 S3=3f48bae765900949
gitleaks  | PASS   | history=0 tree=0                            | baseline=32
diffcheck | PASS   | clean                                       | -
```

변이 검사는 돌리지 않았다.

## P23 트리 ID

- r13 핀(그대로 둠): `f56208019698d22a0e189c4d108442d788cd31d3`
- q151만 올렸을 때(`d0060b6`, `gateway/` 밖 파일만 변경): `f56208019698d22a0e189c4d108442d788cd31d3` (핀과 같음)
- 결과 JSON 갱신 후(`9964041`, `gateway/docs/live-regression-attacks.json`): `9d931d302930b1c5b9799181aaf42bca6e8f1407`

`live-p23.yml`은 고치지 않았다. JSON 갱신 뒤에는 Actions의 P23 단계가 실패한다.

## 막힌 점

- 로컬 직렬 pytest의 5건 실패는 기본 TMPDIR(`/tmp`)의 외부 MCP 경로 소유권 검사다. r13 원본에서도 같다.
- p19 동시 6×3은 이 환경(load 약 2, r13의 고유 소켓 이름 + 20초 대기)에서 0/18이었다. 이전 d604f0c(고정 `signer.sock`, 5초)에서는 같은 동시 조건에서 실패가 있었다.
