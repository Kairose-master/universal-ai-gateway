보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/static/audit_view.js` | 공개 연출의 제공자 오류 코드를 기존 `live_ai_unavailable` 행의 사유 칸에 붙인다. 행의 아홉 필드 밖 값은 읽지 않는다. |
| `web/harness/static/audit_view.css` | 사유 칸의 한글 설명을 앞에, 영문 코드를 뒤에 둔다. |
| `web/harness/tests/test_provider_error_audit.py` | LIVE-P714. 시드 42 세 주인 재현을 두 번 실행해 노드별 감사 루트를 비교한다. |
| `security/properties.md` | LIVE-P714 정의와 시험 노드. |
| `handoff/ux-refs/after/q868-audit-1440-dark.png` | 1440 다크. 왼쪽은 `omp-tui-run.png`, 오른쪽은 거부 행. |
| `handoff/ux-refs/after/q868-audit-1440-light.png` | 1440 라이트. 왼쪽은 `assistant-ui-chatgpt-clone-light.png`. |
| `handoff/ux-refs/after/q868-audit-390-dark.png` | 390 다크. 사유 칸의 timeout, http_503. |
| `handoff/ux-refs/after/q868-audit-390-light.png` | 390 라이트. 같은 사유 칸. |
| `handoff/q868-report.md` | 재현 대조, 해시 미생성 이유, 시험 결과, 커밋. |

감사자가 볼 지점: 제안 감사 체인의 `reason_code`는 `live_ai_unavailable`로 유지된다. `http_503`과 `timeout`은 체인 필드에 넣을 칸이 없어 새 해시 행을 만들지 않았다. 두 코드는 공개 연출 `decisions[단계].live_ai_attempts.errors`에 이미 있고, 화면은 그 값을 같은 단계의 기존 행 사유 칸에 보인다. 코드 모양은 등록된 제공자 코드와 `http_` 뒤 세 자리 숫자만 받는다. 인증 값, 제공자 본문, 모델 프롬프트는 칸에 복사하지 않는다. 같은 코드가 시도 목록에 여러 번 있으면 칸에는 한 번 보이고, 반복 목록은 공개 연출에 남는다. 재현 모드의 감사 루트, 행 55, 교차 연결 17, LIVE-P696의 체인 길이 3은 유지된다. `gateway/gateway`는 바꾸지 않았다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `48f3a22db9308a6dbf6cadb717ef77269519c489`이다. 이 커밋은 `feat/r21-multihost` 팁이었고 `f10a87364a1d8675483d64fc48c9004e0a211f36`의 후손이다. 작업 사본은 이 커밋에서 분기했다. 보고서 작성 시점의 `wt-r21`은 `cbbe750abdcf8476b8284aa25976df4ba6a558a3`이고, 이 브랜치와의 공통 조상은 `48f3a22d`이다. 로컬 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 q854 사유 배치, q855 단계 열, q861 거부 필터, q864 노드 칩이 없다. 동결일은 2026-12-09이다. 브랜치는 `q868-audit-provider-error-rows`이다. 속성 ID는 (속성 ID 없음)이다. 정의는 `security/properties.md`의 LIVE-P714이다.

## 재현 대조

시드 42, 주인 세 명, 어댑터 openai·anthropic·mcp, `assistant_mode=live`이다. 루프백 가짜 서버는 첫 POST를 응답 없이 붙잡아 전송 시간 초과를 만들고, 이후 POST는 HTTP 503과 본문 `provider failure response`를 반환했다. 전송 시간 제한은 이 재현에서만 0.2초로 줄였고 재시도 대기는 0이다. `POST /plaza/api/advance` 한 번이 19단계를 모두 거부했다. 제공자 요청은 57건이다. 1단계는 timeout 1회 뒤 http_503 2회이고, 2단계부터 19단계는 http_503 3회이다.

1단계 공개 상태와 `GET /plaza/api/presentation`의 decisions 1번은 decision deny, reason `live_ai_unavailable`, `live_ai_attempts.errors`가 `timeout`, `http_503`, `http_503`이다.

`GET /plaza/api/audit`는 harness 거부 행 19개다. reason 집합은 `live_ai_unavailable`뿐이다. 1단계 행의 hash8은 `698b4ea5`이고 19단계 행의 hash8은 `7b453e2d`이다. summary는 ok true, rows 19, links 0, harness_root `sha256:7b453e2d3`이다. gateway와 shared는 `sha256:000000000`이고 private-A, private-B, private-C는 `비공개`다. 감사 JSON의 reason 필드에 `http_503`과 `timeout`은 없다.

말풍선으로 만든 사건 요약은 동작 문장이다. `liveProposal`은 `실제 AI · 3회`와 `제안 응답 없음`이다. 사건 reason은 `live_ai_unavailable`이다. 말풍선 글자에 `http_503`과 `timeout`은 없고, 두 코드는 공개 상태와 연출의 `live_ai_attempts.errors`에 있다.

`record_proposal_denial`은 단계 사유 `live_ai_unavailable`만 제안 감사 체인에 한 번 기록한다. `rows()`의 reason은 그 `reason_code`다. 제공자 코드는 단계 결과의 `live_ai_attempts`에 있고 아홉 필드 행으로 투영되지 않는다. 거부 행은 단계마다 이미 있고 해시는 체인이 계산한 값이다. 코드마다 행을 추가하거나 `reason_code`를 바꾸면 해시가 바뀌고 LIVE-P696의 체인 길이 3과 사유 일치가 깨진다. `AuditChain.append`의 필드 집합은 `AUDIT_FIELDS`로 고정이라 제공자 코드를 넣을 칸이 없다. 새 해시는 만들지 않았다.

감사 JSON 바이트에 루프백 인증 값, 제공자 본문 `provider failure response`, 모델 프롬프트의 `도구를 한 번 제안한다`는 없다.

## 화면

`audit_view.js`는 감사 응답을 그린 뒤 같은 `fetch` 함수로 연출을 읽는다. `fetch(` 호출은 1개다. `live_ai_unavailable` 행은 `audit_steps`의 단계 번호로 `decisions`를 찾고, `live_ai_attempts.errors`의 공개 코드를 사유 칸에 붙인다. 한글 문장이 있는 코드는 `reason-ko`가 앞이고 `reason-code`가 뒤다. 문장은 채팅 화면의 제공자 오류 문장과 같다. `http_401`처럼 문장이 없는 상태 코드는 영문 코드만 보인다. 재현 응답에는 `decisions`가 없으므로 기존 사유 칸 마크업은 그대로다.

`audit_view.js`에 있던 한 줄 주석은 블록 주석으로 바꿨다. `test_live_p598_no_raw_or_signature`는 파일에 `//`가 없기를 요구한다.

1440 비교 화면의 오른쪽 1행은 ✕ 거부, `live_ai_unavailable`, `AI 응답 시간이 초과됐다.`와 `timeout`, `AI 서비스를 일시적으로 사용할 수 없다.`와 `http_503`, hash8 `698b4ea5`이다. 390 화면은 같은 사유 칸이 가로 뷰포트에 들어오도록 옮긴 것이다.

## 확인

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
PY=/home/box/gate-venv-t/bin/python
"$PY" scripts/ui_spec_check.py --screen harness
"$PY" scripts/ui_xss_lint.py
"$PY" -m pytest gateway/tests/test_docs_property_ids_defined.py \
  gateway/tests/test_design_docs_property_refs.py \
  gateway/tests/test_properties_table_format.py \
  gateway/tests/test_properties_nodes_exist.py -q -n 2
"$PY" -m pytest web/harness/tests/test_provider_error_audit.py -q -n 1
"$PY" -m pytest web/harness/tests/test_audit_view.py -q -n 1
"$PY" -m pytest web/harness/tests/test_audit_states.py -q -n 1
"$PY" -m pytest web/harness/tests/test_reason_korean_first.py -q -n 1
"$PY" -m pytest mesh/tests/test_harness_plaza_live.py::test_live_p696_denials_have_deterministic_audit -q -n 1
```

- 하네스 화면 규격은 PASS다. 다크·라이트 글자 대비는 4.5 이상이다.
- XSS 린트 종료 코드는 0이고 항목은 ALLOW이다.
- 속성 문서 시험 네 파일은 종료 코드 0이다.
- `test_provider_error_audit.py` 1건이 13.76초에 통과했다. 두 실행의 노드 루트는 gateway `sha256:f96a81c38`, shared `sha256:a7541534e`, private-A `sha256:59f50bcb1`, private-B `sha256:dff166413`, private-C `sha256:f33bd93fc`이다. 감사 행은 55, 교차 연결은 17, 핀 일치는 true다.
- `test_audit_view.py`는 13건 통과, 1건 strict xfail이다. xfail은 기존 `test_live_p598_node_roots_hex16`이다.
- `test_audit_states.py` 3건, `test_reason_korean_first.py` 2건, LIVE-P696 1건이 통과했다.
- `gateway/gateway` 변경이 없다. 변이 검사는 필요하지 않다. 실행은 통합 담당의 `handoff/hr/mutlock2.sh --shards 3` 대상이 아니다. 전체 게이트와 `scripts/final4.sh`는 실행하지 않았다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `9a334bced0de5d3c994bea69668413e1522be5a2` | 보고서 초안 |
| `a6b96da412bf2761fbde35ddc8c843a6a02a9dad` | 재현 대조 |
| `baef985304a3c50448415b857b0c0fc384c0460a` | 사유 칸에 공개 제공자 오류 표시 |
| `5f0c2385e6fd12044900da77b105d53915bd2054` | LIVE-P714와 시드 42 시험 |
| `c85779413fb0cd3da77902e571824708d0211215` | 1440·390 화면 |
| `0d43dbc80c31bfcf71560ae8f298f2e1d3bec0d1` | 보고서 본문 |

보고서 본문 커밋은 `0d43dbc80c31bfcf71560ae8f298f2e1d3bec0d1`이다.
