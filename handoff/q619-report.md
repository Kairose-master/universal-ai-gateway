보안 감사 대상

# q619 보고서

변경 파일:
- `handoff/memory-split/rerecord-subtitle-draft.md`: 장면 11에 B3 감사 루트 줄 1개를 더했다(`:35`). 장면 10의 단계 8·16 줄(`:25`, `:26`) 근거 칸에 나란히 보기 주소와 `mesh.run_demo` 출력 행을 붙였다. 실행 출력 절에 B3 실행 명령과 출력 4줄을 더했다(`:68-75`).
- `handoff/q619-report.md`: 이 보고서.

감사자가 봐야 할 지점:
- `rerecord-subtitle-draft.md:35`의 루트 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이 `scripts/scenario_roots.json:43-48`의 `B3`, `B3-x402` 핀과 같은지 본다.
- 같은 줄의 시각 03:08.58–03:18.19는 장면 11 터미널 구간이다. B3 줄의 시작 초는 순서표와 지시서에 없어서 정하지 않았다. 순서표 `:105`의 명령 순서에 맞춰 M1 검증 줄 뒤에 두었다.
- 지시서 `rerecord-shotlist.md:23`은 q513이 장면 11 재녹화 화면으로 적은 것이 M1 터미널과 비교표라고 적는다. B3 줄을 화면에 넣으려면 촬영 때 B3 리허설(순서표 `:90-92`)을 먼저 돌려 `$TAKES/b3-mock.json`, `$TAKES/b3-x402.json`이 있어야 한다.
- 제품 코드, 핀, 시험 기대값은 바꾸지 않았다.

## 기준

`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `787101640f838e22980512fb78e5495552ef1650`이다. 작업 시작 때 `integration/r21`과 같고, `7871016`을 조상으로 둔다. 작업 사본은 `/workspace/kakao-gateway/wt-q619`, 브랜치는 `q619-subtitle-draft-fix`다. push하지 않았다.

## 코드에서 확인한 값

명령은 저장소 루트에서 `/home/box/gate-venv-t/bin/python`으로 실행했다.

1. 단계 수. `PYTHONPATH=gateway:. python -m mesh.run_demo --dir "$D/m1" --seed 42 --run-id m1`은 18행을 출력하고, `mesh-run.json`의 `steps` 길이는 18이다. `web/mesh/static/memory_map.js:40-41`은 `total = state.steps.length`로 두고 `?step=N`을 1~total로 자른다. `:306`은 `step`을 1부터 센다. 따라서 `?view=split&step=N`은 `mesh-run.json`의 N번째 단계(`step: N`)를 그린다.
2. 네 단계의 내용(run_demo 출력 한 줄과 `steps[N-1]`).
   - 8: ` 8 private.read         deny     not_owner`. actor `assistant-B`, to `private-A`, `summary_ko` "비서 B가 개인 A 읽기 시도".
   - 13: `13 private.read         allow    ok`. actor `assistant-B`, to `private-B`, "개인 일정 읽기, owner-B taint L3".
   - 16: `16 declassify.commit    allow    ok`. actor `owner-B`, "주인 B 승인 → 공용에 '화요일 오후 3시 수락'".
   - 18: `18 private.read         deny     not_owner`. actor `assistant-A`, to `private-B`, "비서 A가 개인 B 읽기 시도".
3. B3 루트. `scripts/ci_scenario_roots.py:29-34`의 `PAYMENT_RUNS`에서 `B3`는 `--payment mock`, `B3-x402`는 `--payment x402`이고, 루트는 `gateway` 키 하나다. `python scripts/ci_scenario_roots.py B3 B3-x402`의 출력은 `B3 감사 루트 일치`, `B3-x402 감사 루트 일치`이고 종료 코드는 0이다. `gateway/`에서 `python -m scripts.scenario_b3_copurchase --seed 42 --payment mock --json`의 `audit_root` 출력은 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. x402도 같은 값이다. 이 두 명령은 `PYTHONPATH` 없이 실행한다. `PYTHONPATH=gateway:.`를 두면 `gateway/`에서 `gateway/gateway/types.py`가 표준 `types`를 가려 실행이 실패한다.
4. PNG 배정. `/workspace/kakao-gateway/media/explainer/tools/scenes_v2.py:49`의 장면 `id="11"` 부품은 `mesh-term-0.png`, `mesh-term-1.png`, `mesh-term-3.png`, `mesh-compare.png`다. 장면 10(`:45`)은 `("clip", "mesh", 73, 106, None)` 하나다. 같은 파일 `:46-48`의 장면 10 자막 문장은 8단계와 16단계를 말한다.

## q610 어긋남 3건 처리

| 항목 | 처리 | 근거 |
| --- | --- | --- |
| 장면 10 단계 번호 (순서표 13·18, 초안 8·16) | 순서표 쪽 오류(`recording-order-r22-final.md:11`). 초안의 번호 8·16은 코드와 맞아 고치지 않았다. 대신 근거 칸에 `?view=split&step=8`, `?view=split&step=16`과 run_demo 출력 행을 붙였다(`rerecord-subtitle-draft.md:25-26`). | 초안 문장(8단계 비서 B의 개인 A 읽기 not_owner, 16단계 주인 B 기밀 해제 커밋)이 위 2의 8행·16행과 같다. 13단계와 18단계는 다른 사건이다. 순서표 `:11` 명령 칸의 올바른 값은 `?view=split&step=8`, `step=13`, `step=16`, `step=18`이고 지시서 `rerecord-shotlist.md:14`와 같다. 같은 행 재녹화 칸의 "02:51 단계 18과 02:59 단계 13"은 q513이 기존 영상에서 읽은 화면 위치이므로 그대로 둔다. |
| mesh-term PNG 배정 | 순서표 쪽 오류(`recording-order-r22-final.md:11`). 초안은 바꾸지 않았다. | `scenes_v2.py:49`가 `mesh-term-0/1/3.png`를 장면 11에 둔다. 초안과 지시서 `:16-18`도 장면 11이다. `:11` 재녹화 칸의 "PNG `scenes-v2/mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`도 같은 대상이다." 문장은 `:27`(감사 루트 대조 행, 장면 11)로 옮겨야 맞다. `mesh-term-2.png`는 조립 목록에 없다. |
| 장면 11의 B3 감사 루트 줄 | 고침. `rerecord-subtitle-draft.md:35`에 순서표 `:27`의 문장 "두 B3 루트는 `sha256:ef43…e7d0`으로 같다."를 그대로 옮겼다. | 순서표 `:27`과 `:105`의 감사 명령이 M1 검증 뒤 두 B3 `audit_root`를 출력한다. 값은 위 3에서 확인했다. |

## 확인

- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only rerecord`: `rerecord | PASS`, `OVERALL: PASS`. `scripts/ci_rerecord.sh`는 이 기준에 없어서 gate 단계로 확인했다.
- `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`: 117개 통과.
- `git diff --check`: 출력 없음.
- 참고: `scripts/rerecord_scan.py --scan-dir handoff/memory-split`는 종료 코드 1이다. 초안의 S1~S3 핀(`:7`, `:62-64`)과 q470 이전 VM 루트(`:39-41`)는 `scenario_roots.json`에 없는 값이라 표시된다. 두 값 모두 이번 변경 전부터 있었다. 새로 넣은 `ef43…` 줄은 표시되지 않는다. gate의 rerecord 단계는 `media/explainer`만 본다.

## 시험과 변이 검사

새 시험과 속성 ID 정의는 넣지 않았다. 변경이 handoff 문서 하나이고, 속성이나 시나리오 재현성을 새로 주장하지 않는다. `gateway/gateway` 제품 코드를 바꾸지 않아서 변이 검사(`handoff/hr/mutlock2.sh`)는 필요 없다. M1 18단계 감사 루트, S1~S3 핀, 기존 시험 기대값은 바뀌지 않았다.

## 커밋

- `a6b65a5` 보고서 초안.
- `507d12e` 자막 초안 수정.
- 이 보고서의 커밋 SHA는 `git log -1 q619-subtitle-draft-fix`로 확인한다.
