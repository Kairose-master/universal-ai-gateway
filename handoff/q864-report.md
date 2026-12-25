보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `web/harness/api.py` | 실제 AI의 `GET /plaza/api/audit`에서 개인 노드의 빈 체인 표식은 `비공개`로 내려보낸다. 제안 감사 루트가 있으면 `summary.harness_root`에 둔다. |
| `web/harness/static/harness.js` | 노드 칩은 공개 요약의 `nodes`로 그리며 정해진 `비공개` 문자열과 검증된 16진수만 루트 자리에서 처리한다. |
| `web/harness/tests/test_live_audit_roots.py` | 시드 42에서 실제 RunStore, HTTP 전송 어댑터와 루프백 가짜 서버를 사용한다. 네 경우 모두 칩 수, 루트 표기와 기밀 값 누출 여부를 확인한다. |
| `security/properties.md` | LIVE-P710의 공개 감사 루트 계약과 시험을 정의한다. |
| `handoff/q864-report.md` | 원인, 실행 결과, 커밋을 기록한다. |

작업 기준은 시작 당시 `integration/r21`의 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `537e900ecc1e2add28909d10978b3a15981716c0`이었다. q855·q854와 하네스 제안 체인은 후자에 들어 있었다. 해당 커밋의 임시 스냅샷에 q864의 변경 위치만 적용해 함께 검증했다. 작업 브랜치의 기준은 `integration/r21`로 유지했다.

## 원인

`wt-r21`에서 실제 AI 제안이 단계와 맞지 않으면 코어는 게이트웨이 작업 전에 거부하고 제안 감사 체인에 행을 남긴다. `mesh.harness_audit.verify`는 `work/proposal-audit.jsonl`을 검증해 `harness` 루트를 내고, `summary`는 이 루트를 광장 노드와 함께 반환한다. 기존 RunStore는 요약을 그대로 공개했고 화면은 `summary.nodes`의 유효한 키마다 칩을 그려 여섯 개가 됐다.

게이트웨이 작업이 실행되지 않은 개인 노드는 체인이 비어 있다. `verify_chain`의 `GENESIS_PREV`를 `summary`가 앞 16자로 자르면 `sha256:000000000`이 된다. 기존 화면은 0으로만 이루어진 접두부 뒤 값을 `기록 없음`으로 표시했다. 완료된 허용 단계가 있는 개인 노드는 기존 공개 루트를 그대로 전달한다. 빈 체인에 해시를 새로 만들지 않는다.

q864는 감사 조회에 표시용 요약을 적용한다. 기존 검증 결과와 감사 행을 그대로 전달하고, 내보내기는 기존 해시 형식 요약을 사용한다. 재현 모드는 감사 조회에서도 기존 요약을 사용한다. 실제 AI 화면에 `실제 AI: 재현 보장 없음`을 표시한다.

## 시드 42 비교

표의 16진수는 실제 API 값에서 공통 접두사 `sha256:`을 생략해 적었다. 칩 수는 화면이 사용하는 노드 목록 기준이다. 마지막 행의 칩과 개인 루트는 Chromium으로도 확인했다.

| 기준과 실행 | gateway | shared | private-A | private-B | private-C | 하네스 루트 위치와 값 | 칩 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 작업 기준 재현 | f96a81c38 | a7541534e | 59f50bcb1 | dff166413 | f33bd93fc | 없음 | 5 |
| 작업 기준 실제 AI, 제안 일치 | f96a81c38 | a7541534e | 59f50bcb1 | dff166413 | f33bd93fc | 없음 | 5 |
| 작업 기준 실제 AI, 전체 제안 불일치 | 000000000 | 000000000 | 000000000 | 000000000 | 000000000 | 없음 | 5 |
| `wt-r21` 실제 AI, 전체 제안 불일치 | 000000000 | 000000000 | 000000000 | 000000000 | 000000000 | `nodes.harness` c216d9993 | 6 |
| `wt-r21` 제안 체인 원본 요약, B 프로필 제안만 일치 | 5bacf3fb0 | f64ab6fd8 | 000000000 | 0c08ea4ba | 000000000 | `nodes.harness` 938b574af | 6 |
| `wt-r21`에 q864 적용, 재현 | f96a81c38 | a7541534e | 59f50bcb1 | dff166413 | f33bd93fc | 없음 | 5 |
| `wt-r21`에 q864 적용, 실제 AI 제안 일치 | f96a81c38 | a7541534e | 59f50bcb1 | dff166413 | f33bd93fc | 없음 | 5 |
| `wt-r21`에 q864 적용, 실제 AI 전체 제안 불일치 | 000000000 | 000000000 | 비공개 | 비공개 | 비공개 | `harness_root` c216d9993 | 5 |
| `wt-r21`에 q864 적용, 실제 AI B 프로필 제안만 일치 | 5bacf3fb0 | f64ab6fd8 | 비공개 | 0c08ea4ba | 비공개 | `harness_root` 938b574af | 5 |

재현과 제안 일치 실행은 교차 연결 17개와 감사 행 55개였다. `wt-r21`에서 전체 제안이 불일치하면 교차 연결 0개와 감사 행 19개였고, B의 프로필 제안만 일치하면 교차 연결 4개와 감사 행 26개였다. 실제 AI 열은 루프백 가짜 서버를 통한 실전 전송 경로의 관찰값이다.

## 검증

| 대상 | 결과 |
| --- | --- |
| 작업 브랜치 LIVE-P710 | `-q -n 2`로 4건 통과 |
| `wt-r21` 임시 스냅샷 | LIVE-P710 네 경우, q855의 LIVE-P701 단계 열, q854의 LIVE-P700 한글 설명 우선 배치까지 6건 통과 |
| Chromium, 하네스 HTTP 서버 | B 프로필만 일치하는 실제 AI 실행에서 칩 정확히 5개, A·C는 `비공개`, B는 `0c08ea4ba`, 실제 AI 안내 배너 표시 |
| API·감사·UI 회귀와 속성 문서 | `test_api.py`, `test_plaza_api_contract.py`, `test_audit_view.py`, `test_ui_style.py`, `test_harness_audit.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py` 통과. 아래의 기존 strict xfail 2건을 재확인했다. |
| 하네스 재현 바이트와 핀 | `scripts/harness_plaza_repro.sh`의 두 실행 바이트 일치, `scripts/harness_plaza_pin_check.py`의 3주인·2주인 핀 모두 일치 |
| M1·S1~S3 | `test_live_p325_m1_twice_matches_pin`, `test_live_p339_m1_and_s_pins_unchanged` 통과. `gateway/`에서 `../scripts/ci_audit_roots.py`로 S1~S3을 실행해 q94 루트 3개 일치. |

재현 명령

```sh
q864_py=/home/box/gate-venv-t/bin/python
"$q864_py" -m pytest web/harness/tests/test_live_audit_roots.py -q -n 2
"$q864_py" -m pytest web/harness/tests/test_live_audit_roots.py -k only-b-profile -q -n 2
"$q864_py" -m pytest -q -n 2 -rx \
  web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys \
  web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16
```

`test_live_p657_step_text_excludes_profile_keys`는 2·5·8단계 안내에 공용 프로필 키가 포함되는 기존 결함을 재현한다. `test_live_p598_node_roots_hex16`은 기존 접두사 포함 요약이 시험의 16진수 16자 기대를 충족하지 않는 줄에서 xfail이다. 두 시험의 기대와 strict 표시를 유지했다.

변경은 공개 감사 조회와 화면에 한정된다. 변이 검사는 필요하지 않다. 공용 자원 규칙에 따라 전체 게이트는 통합 담당 범위다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `6a5a4f42` | 첫 커밋. 보고서 초안 |
| `23c129f7` | 공개 감사 요약과 칩 |
| `292c28d9` | LIVE-P710과 모드별 시험 |
| `5a544957` | 공개 응답·화면 기밀 값 검사 |
| `192fb042` | 감사 조회에만 공개 표시 적용 |
| `1a69b93b` | 주인 B만 루트가 있는 실행 시험 |
| `19fd74d6` | 원인과 실행 결과 보고서 |
