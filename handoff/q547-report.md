보안 감사 대상

## 변경 파일과 감사 지점

- `handoff/memory-split/judge-qa-evidence.md`에 심사 예상 질문 20행이 있다. 감사자는 근거 칸의 파일과 줄이 현재 트리의 문장과 맞는지, 16행부터 20행의 `근거 없음`이 `docs/proposal-evidence-gaps.md` 102, 65, 96, 90, 369행(행 번호 764, 727, 758, 752, 1031)과 맞는지 본다.
- 같은 파일의 실행 기록에서 S1, S2, S3 감사 루트가 q94 핀과 같은지 본다. B3 루트 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`은 공식 S1~S3 핀과 다른 확장 런 값이다. M8의 `mock-messenger`와 `mock-kakao`는 이번 실행에서 같은 게이트웨이 감사 루트를 출력했다.
- `handoff/q547-report.md`는 기준 커밋, 실행 명령, 근거 표 커밋을 적는다.

## 작업 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다.
- 작업 사본은 `/workspace/kakao-gateway/wt-q547`이고 브랜치는 `q547-judge-qa-evidence`다. `feat/r21-multihost`의 `09068e3`에서 만들었다.
- 수정한 수용 파일은 `handoff/memory-split/judge-qa-evidence.md` 하나다. 제품 코드, `security/properties.md`, 시험, M1 18단계 감사 루트, 공식 S1~S3 핀을 바꾸지 않았다.
- 속성 ID를 추가하지 않았다. 재현성 시험을 새로 두지 않고 기존 `test_sec_iso_p01_official_run_uses_a_fresh_gateway_each_time`과 B3 두 번 실행으로 같은 시드 결과를 확인했다.
- 변이 검사 대상은 `gateway/gateway` 제품 코드다. 이번 차이에 제품 코드가 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.
- 전체 `scripts/ci_gate.sh --only pytest`는 실행하지 않았다. 차이는 문서다.

## 검증

- `PYTHONPATH="$PWD/gateway:$PWD"`와 `/home/box/gate-venv-t/bin/python`으로 저장소 루트에서 근거 표의 명령을 실행했다. 기록한 명령의 종료 코드는 0이다.
- `scripts/ci_audit_roots.py`는 `ROOTS 3/3 match`다. S1 7/1, S2 2/0, S3 1/2와 q94 루트가 그대로다.
- 속성 시험 6개 노드를 `-q -n 4`로 모아 실행해 점 8개를 확인했다. MCP 무토큰 시험은 점 1개다.
- `deploy/smoke_local.py`는 mcp 401과 demo 표면의 q94 루트, 교차 반복의 바이트 일치를 출력했다. 자식 프로세스는 가상환경 editable 설치를 쓰며 그 커밋은 위 기준과 같다.
- B3 x402 v2 `mock:test` seed 42를 두 번 실행해 감사 루트가 같았다. M8 두 채널은 `live_send` 거짓과 모의 발신 1건을 기록했다.

## 커밋

근거 표를 추가한 커밋은 `bfe69e826a9b62a47f3c5c71b09bf1232ba9b1e2`다.
