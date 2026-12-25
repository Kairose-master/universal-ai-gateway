보안 감사 대상

# q628 보고서

변경 파일:
- `handoff/rerecord-readiness-recheck.md`: q619 병합 기준에서 장면 09~11 준비 상태를 다시 점검한 결과다.
- `handoff/q628-report.md`: 이 보고서.

감사자가 봐야 할 지점:
- q610 어긋남 3건 중 2건이 남아 있다. 장면 10 단계 번호(순서표 `recording-order-r22-final.md:11`이 `step=13`·`step=18`만 적고 초안 `rerecord-subtitle-draft.md:25-26`은 단계 8·16을 말한다)와 mesh-term PNG 배정(순서표 `:11`이 M1 행에 두고 `scenes_v2.py:49`와 초안 `:29-36`은 장면 11에 둔다)이다. q619는 초안만 고쳤고 순서표는 고치지 않았다.
- 해소된 1건은 초안 `:35`의 B3 루트 줄이다. 값 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`은 `scripts/scenario_roots.json:43-48`의 `B3`·`B3-x402` 핀과 같고, `scripts/ci_scenario_roots.py B3 B3-x402`가 두 런 모두 `감사 루트 일치`를 출력했다. 화면에 넣으려면 B3 리허설(순서표 `:89-99`)을 먼저 실행해야 한다.
- q610 표의 `rec21/mesh` "PNG 프레임 109개"는 디렉터리 파일 수다. PNG는 107개이고 `.json` 1개와 `.txt` 1개가 있다. 디렉터리 수정 시각은 2026-12-03이라 q610 이후 바뀌지 않았다.
- 제품 코드, 핀, 시험 기대값, 다른 문서는 바꾸지 않았다.

## 기준

`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `f636ece6986b3b2cb1f847db8da4d032dd4a32e7`이다. 작업 시작 때 `integration/r21`과 같고, 과제가 정한 `f636ece`와 같다. `q619-subtitle-draft-fix`는 이 기준의 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q628`, 브랜치는 `q628-rerecord-recheck`다. push하지 않았다.

## 확인

- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord`: 종료 코드 0, `rerecord | PASS`, `OVERALL: PASS`.
- `python scripts/ci_scenario_roots.py B3 B3-x402`: `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`, 종료 코드 0.
- `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -n 4`: 117개 통과.
- `git diff --check`: 출력 없음.
- `web/chat/server.py`는 `--help`를 읽지 않고 서버를 띄운다(q610 기록). 이번에는 띄우지 않았고, 포트는 `web/chat/server.py:531`로 확인했다. 띄운 프로세스가 없어서 종료한 PID도 없다.

## 시험과 변이 검사

새 시험과 속성 ID 정의는 넣지 않았다. 변경이 handoff 문서이고, 속성이나 시나리오 재현성을 새로 주장하지 않는다. `security/properties.md`는 바꾸지 않았다. `gateway/gateway` 제품 코드를 바꾸지 않아서 변이 검사(`handoff/hr/mutlock2.sh`)는 필요 없다. M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값은 바뀌지 않았다.

## 커밋

- `b2464f4` 보고서 초안.
- `29e3741` `handoff/rerecord-readiness-recheck.md` 추가.
- 이 보고서의 커밋 SHA는 `git log -1 q628-rerecord-recheck`로 확인한다.
