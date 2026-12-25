보안 감사 대상

변경 파일

- `handoff/recording-order-check.md`
- `handoff/q640-report.md`

감사자가 봐야 할 지점

1. 대조표는 촬영 순서 17행, 기준 값 12행, 주인 2명 13행, 5분 편집안 8행을 한 행씩 둔다. 명령, 기대, 실제 출력, 판정이 각 행에 있다.
2. 기대와 실제가 같았다. 고친 순서표 줄 번호는 없다. `handoff/memory-split/recording-order-r22-final.md`는 유지했다.
3. M1 `mesh-run.json`과 `mesh/fixtures/m1-state.sample.json`의 `cmp` 종료 코드는 0이다. 18단계 감사 루트와 레코드 수 9, 30, 7, 7은 순서표와 같다. 공식 S1~S3는 `scripts/ci_audit_roots.py`가 `ROOTS 3/3 match`를 출력했다. 종료 코드는 0이다.
4. 화면 서버는 이 작업이 띄운 PID만 종료했다. 채팅 2364786은 19066, 지도 2364995·2365026·2365059는 19067·19068·19069, x402 화면 2365103은 19070이다. `wait` 종료 코드는 143이다. 종료 뒤 다섯 PID는 없다. 문서와 코드의 기본 포트는 8766, 8767, 8768이다.
5. `scripts/ci_scenario_roots.py`의 런 이름에 M1은 없다. M1만 넘기면 종료 코드 2이다. 존재하는 M3, M4, M7, M8, M9, M9-2owner는 각각 `감사 루트 일치`이고 종료 코드는 0이다.
6. x402 대본은 q636 범위라 제외했다. B3 x402 화면 행은 실행했다. 화면 금액 표기는 `40,126`이고 JSON `payment_amount`는 40126이다.
7. 제품 코드, 시험, 픽스처, `scripts/scenario_roots.json`은 그대로다. 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다. 같은 시점의 `integration/r21`도 이 커밋이다. `72748be6854b4b15504800098026dc45dfb94617`은 이 커밋의 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q640`, 브랜치는 `q640-recording-order-check`이다. 동결일은 2026-12-09이다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정하지 않았다. 같은 시드 두 번 실행은 `scripts/ci_scenario_roots.py`가 각 런을 두 번 돌려 핀과 비교한다. 그 출력이 일치 행이다.

실행

저장소 루트에서 `PYTHONPATH=gateway:.`와 `/home/box/gate-venv-t/bin/python`을 썼다. 기록은 `/tmp/q640-takes`에 있다. 시나리오 표준 오류는 비어 있고 종료 코드는 0이다. M9 건강 검사 종료 뒤 9100, 9101, 9111, 9112, 9113은 닫혀 있다.

`gateway/tests/test_rerecord_step_numbers.py`는 `-q -n 4`에서 1건 통과, 종료 코드 0이다. `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only rerecord`는 `rerecord PASS`, `OVERALL: PASS`이다.

커밋

- `ec121a40c9f8437f972f7badddc1c3a0ec0428ac` 보고서 초안
- `d47d26c9197548df651fdead7de1f447203febf9` 대조표와 보고서 본문
- `6fa134ed136b894d8b323f3276607549ee0fa0d5` 대조표 SHA를 적은 보고서
