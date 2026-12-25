# 불안정 테스트 목록 (개발6, 갱신 2026-12-02 08:56 KST)

`fix/flaky-r13-q151`는 `origin/integration/r13` 654e625 위에 q151(288c656)만 올렸다. p19 20초 대기는 r13의 95b8f14에 이미 있고, 소켓 경로도 `signer-{pid}-{time_ns}.sock`로 바뀌어 있어 fb0148f는 건너뛰었다.

## 1. test_p19_signer_recovers_stale_socket_and_preserves_live_listener

- 위치: `gateway/tests/live/test_p19_isolation.py` 170행, 픽스처 `signer_process` 126행. r13에서는 소켓 경로가 `tmp_path / f"signer-{pid}-{time_ns}.sock"`이다. 한 시험 안의 original·restarted·duplicate는 같은 경로를 쓴다.
- 수정 전(d604f0c, 고정 경로 `signer.sock`, 대기 5초): 단독 20회는 통과, 동시 6개×3회에서 2건이 `duplicate.wait(timeout=5)`에서 `TimeoutExpired`, stderr에 `Address already in use`.
- r13 + q151 위 재현(2026-12-02 08:49:50–08:50:04 KST, `.venv` 직렬 pytest 프로세스 6개×3회, 시작 전 잔여 서명기 없음): **실패 0/18**. 회차 load(1·5·15분)는 1회 1.96/2.50/4.00, 2회 1.96/2.50/4.00, 3회 2.37/2.57/4.02. 각 프로세스 3 passed, 소요 3.29–3.97초.
- 중복 서명기 측정(시험 파일은 고치지 않은 임시 스크립트): 살아 있는 리스너가 있는 소켓에 두 번째 서명기를 띄우면 단독 30회는 모두 종료 코드 1, 소요 0.665–0.720초(평균 0.681초), stderr에 `OSError: [Errno 98] Address already in use`. 동시 6×3(18회)도 모두 종료 코드 1, 소요 0.715–1.168초(평균 0.801초), 25초 한도 초과 0건.

## 2. test_p19_signer_preserves_non_socket_paths[file], [symlink]

- 위치: 같은 파일의 `start().wait(timeout=20)`(199행).
- 위와 같은 동시 6×3에서 실패 0건. 이전 재현에서도 실패를 관찰하지 못했다.

## 3. test_attacks13.py::test_r8_signer_framing_and_peer

- 위치: `security/live-regression/attacks/test_attacks13.py`. `_start_signer`는 q151(288c656)이 이 브랜치에 반영했다. 자식 stderr를 모으고, 준비 전 종료와 준비 시간 초과를 다른 메시지로 구분한다. 대기 한도는 10초.
- 이 브랜치에서 이 시험을 추가로 재실행하지는 않았다.

## 실행 중 추가로 관찰한 것

- 게이트 직렬 pytest(`.venv`, `-n` 없음, 기본 TMPDIR)는 502 passed, 5 failed. 실패 5건은 `test_demo_harness.py` 3개와 `test_workflow_replay.py` 2개로, `ValueError: unsafe external MCP path ownership or permissions: /tmp`이다. 같은 5건은 정리된 r13(654e625) 사본에서도 재현됐다. q151 반영과는 별개다.
- `test_c11_metrics.py`는 공격 시험 파일 해시가 바뀌어 한동안 `stale`이었다가, 결과 JSON을 다시 받아 통과했다.
