보안 감사 대상

- `web/harness/static/audit_view.js`에서 공개 `audit_steps`의 노드·seq와 감사 행을 연결한다. 감사자는 단계 열과 기존 판정 문구, DOM id, q844의 빈 화면·오류·로딩 문구를 확인한다.
- `web/harness/tests/test_audit_view.py`에서 실제 19단계 실행의 허용·거부 행과 공개 단계 번호를 비교한다. 감사자는 표의 세 번째 칸과 공개 응답을 직접 비교하는 단언을 확인한다.
- `security/properties.md`에서 LIVE-P701을 정의하고 시험 노드를 연결한다.
- `handoff/q855-report.md`에 기준, 재현 결과, 시험 명령과 커밋을 기록한다.

## 기준

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 값은 `2657e52fbdff1677c1ba40657837095be26069cf`이다. 동결일은 2026-12-09다.

지정 기준에는 q851 시험과 q844 로딩·오류 표시가 아직 들어오지 않았다. q851 작업 사본에서 기존 실패를 재현한 뒤 시험을 LIVE-P701에 연결했다. q844의 로딩·오류 문구와 다시 시도 버튼을 감사 뷰에 반영했다. 빈 표 문구는 기준에 이미 있었다. 감사 뷰는 같은 갱신에서 감사 응답과 공개 연출 응답을 읽고, 각 행의 `node:seq`에 해당하는 양의 정수를 표시한다. 공개 번호가 없으면 ‘기록 없음’을 표시한다.

## 실행 결과

q851의 공개 단계 검사는 통과했고, 예상 실패 표시를 무시하고 실행한 단계 열 검사는 실패했다. 허용 42행과 거부 1행에 ‘기록 없음’이 나왔다. q855에서는 실제 하네스 서버와 Chromium으로 세 주인의 어댑터 연결부터 완료까지 시드 42의 19단계를 진행했다. 공개 응답과 감사 표의 55행을 읽었고 체인 검증은 통과했다. 교차 연결은 17건이었다.

| 판정 | 감사 행 | 공개 단계 번호 있음 | 단계 열 일치 | 기록 없음 |
| --- | ---: | ---: | ---: | ---: |
| 허용 | 44 | 44 | 44 | 0 |
| 거부 | 4 | 4 | 4 | 0 |
| 대기 | 7 | 7 | 7 | 0 |
| 합계 | 55 | 55 | 55 | 0 |

| 노드 | seq | 거부 사유 | 공개 단계 | 단계 열 |
| --- | ---: | --- | ---: | ---: |
| gateway | 22 | `missing_owner_signature` | 15 | 15 |
| gateway | 26 | `no_write_down` | 17 | 17 |
| gateway | 28 | `no_write_down` | 18 | 18 |
| shared | 8 | `not_owner` | 19 | 19 |

LIVE-P701은 허용·거부 행을 단언한다. 대기 행은 실행 결과를 집계했다. 실제 `RunStore`와 `handle`로 키 환경변수가 없는 계약도 확인했다. 기본 모드는 `replay`이고 `live_ai` 필드는 `enabled`와 `model`이다. `live` 요청은 HTTP 409와 `{"error":"live ai unavailable"}`로 응답했고 실행 상태는 그대로였다. 이 브리프의 시연 검증 범위는 단계 열과 키 없는 모드 계약이다. OmniRoute 원격 실행과 UI 목록의 다른 항목은 검증 범위 밖이다.

## 재현과 검증

q851 실패는 `wt-q851`에서, 나머지는 `wt-q855`에서 실행한다.

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
PY=/home/box/gate-venv-t/bin/python
# wt-q851
"$PY" -m pytest web/harness/tests/test_audit_view.py -k p697 -q -n 2 --runxfail
# wt-q855
"$PY" -m pytest web/harness/tests/test_audit_view.py \
  gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  mesh/tests/test_m9_owner_c.py::test_live_p325_m1_twice_matches_pin \
  gateway/tests/test_demo_c16_scenario.py::test_s1_p19_q94_roots_unchanged_by_c16 -q -n 2
"$PY" scripts/harness_plaza_pin_check.py
```

- LIVE-P701과 속성 문서 검사 두 파일은 워커 두 개로 통과했다. 기존 시드 42 감사 응답 바이트·노드 루트 비교, M1 18단계 핀과 공식 S1~S3 q94 루트 검사도 통과했다. 재현 모드의 2주인·3주인 핀이 일치했다.
- 기존 q750 루트 표시 결함은 strict xfail로 남아 있다. `mesh.harness_audit.summary`의 루트 앞 16자에 `sha256:` 접두사가 포함된다. 재현 명령은 `"$PY" -m pytest web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16 -q -n 2 --runxfail`이다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요 없다. 대상 시험만 실행했다. 임시 디렉터리를 정리했고 이 작업의 `mesh.node` 프로세스가 남아 있지 않음을 확인했다.

## 커밋

- 보고서 초안 `ab060e2aa0c0ea22198e78906cb9e241908fe431`
- 단계 열 구현 `80453299e811f11e388125b49920d170a3a7bd77`
- 허용·거부 회귀 시험 `f049d6860184fd832d54018bbf94370957f9fbb2`
- LIVE-P701 정의 `5968dc43871eab1bea50486af76d163dbf9e2bce`
