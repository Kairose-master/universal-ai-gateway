보안 감사 대상

## 변경 파일

- `handoff/memory-split/rehearsal-recording-day.md`
- `handoff/q551-report.md`

코드, 시험, 핀은 그대로다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q551`, 브랜치는 `q551-rehearsal-recording-day`이다. push하지 않았다.

[리허설 기록](memory-split/rehearsal-recording-day.md)은 저장소 루트에서 `handoff/memory-split/recording-order-r22-final.md`와 `handoff/memory-split/rerecord-shotlist.md`의 명령을 순서대로 한 번 실행한 결과다. 표는 순서표의 M1, A1, A2, A4, B4, M9-0부터 M9-8, B3 터미널, B3 x402 화면, 감사 루트 대조를 덮는다. 단계마다 벽시계 시간과 종료 코드를 적었다. 서버는 필요한 것만 띄우고 띄운 PID만 SIGTERM으로 종료했다.

A1은 9100, 9101, 9111, 9112의 healthz가 연결 거절(종료 코드 7)이라 도구 호출을 입력하지 않았다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 두 번 실행의 감사 루트 일치는 장면 11의 `cmp` stdout `same`과 `scripts/ci_scenario_roots.py M9`의 `M9 감사 루트 일치`로 확인했다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. 측정된 M1 루트는 순서표와 `mesh/fixtures/m1-state.sample.json`과 같다. B3 루트는 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 코드·시험 변경이 없어 `pytest`와 `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

감사자가 볼 곳: 순서표와 지시서의 나란히 보기 단계 번호, M1 `verify_audit` 줄, `--json` 유무, 감사 행 명령, PNG·HTML 이름, HTML 프롬프트의 `python`과 `$PY`. 응답 페이지에 프레임 문구가 없고 A2 지도에 `checks.outcome`이 없다. 저장소 밖 HTML·PNG는 옛 접두 `91cb169e`, `8ac8b937`, `0c749ace`를 가진다.

리허설 기록 커밋은 `2f967c7b66908caef632a0286b66c7b36ce42831`이다.
