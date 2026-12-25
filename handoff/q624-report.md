보안 감사 대상

# q624 보고서

## 변경 파일

- `handoff/walkthrough-triage-status.md` (새 파일, 수용 기준 산출물)
- `handoff/q624-report.md` (이 보고서, 공통 규칙의 보고서)

제품 코드, 시험, `security/properties.md`, 문서 본문은 바꾸지 않았다.

## 감사자가 볼 지점

- 현황표의 13행(R1, B1~B12)이 `handoff/memory-split/walkthrough-triage.md` 어긋남 표의 13행과 하나씩 맞는지 본다.
- 병합 커밋 대응: 후보 1 q592 `b265cb6`, 후보 2 q601 `1bbcd39`, 후보 3 q594 `da4cb78`, 후보 4·5 q602 `d78b1d0`. 내용 커밋은 각각 `70c1b06`, `575436a`, `2390c8c`, `6898b64`이고 `git log -S`로 찾았다.
- q593은 커밋 없이 병합되지 않았고 후보 2는 q601이 처리했다. q596은 triage 행과 연결되지 않는다.
- 상태는 13행 모두 `처리`다. 미처리 행은 없다.
- 남은 점: `docs/builder.md:175`는 `gateway/docs/deploy.md`에 링크를 "추가한다"는 예정 문장이다. 링크는 `gateway/docs/deploy.md:32`에 이미 있다. 수정 범위 밖이라 고치지 않았다.

## 기준

- 작업 사본: `/workspace/kakao-gateway/wt-q624`, 브랜치 `q624-triage-status`(integration/r21에서 분기). push하지 않았다.
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `a446cfd06874b270bad229b4073913faa5695639`. integration/r21도 같은 커밋이다.

## 확인

- 현황표의 확인 명령 13개를 표에서 뽑아 그대로 실행했고 모두 결과 열의 줄을 출력했다.
- 문서 문장과 실제 동작 대조: 시드 42 B3 x402 v1은 종료 코드 0, pass true, verify·settle·headers_built 각 1, payee `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`. `endpoint_check.py` 오류 JSON 두 건은 문서 바이트와 같고 종료 코드 1이다. `./deploy/deploy.sh registry.example.com/team`은 종료 코드 0이다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`: 통과.
- `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`: PASS, 1509 passed, 0 failed, 1 skipped. `GATE_VENV` 없이 실행하면 `/usr/bin/python3`에 pytest가 없어 FAIL이 나서 venv를 지정했다.

## 시험과 변이 검사

- 새 시험은 두지 않았다. 문서 표 하나라 속성 ID와 재현성 시나리오에 묶을 동작이 없다. 속성 ID는 (속성 ID 없음)이고 `security/properties.md`는 바꾸지 않았다.
- M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값은 바뀌지 않았다.
- 제품 코드(`gateway/gateway`)를 바꾸지 않았으므로 변이 검사(`handoff/hr/mutlock2.sh`)는 필요 없다.

## 커밋

- `27ea3e6` 보고서 초안
- `6498a90` 현황표 추가
- `30b9607` 확인 명령 정정
- 이 보고서 커밋의 SHA는 `git log -1 q624-triage-status`로 본다. 커밋 전에 자기 SHA를 파일에 적을 수 없다.
