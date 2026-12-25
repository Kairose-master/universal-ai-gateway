# 범용 적재 경로 P0 회귀 테스트

- 작성: 2026-12-01 23:30 KST, Kakao_보안검증
- 대상: 제출 저장소 기능 브랜치의 범용 경로(`prepare_unbound_gateway` + `gw.plan.load`)
- 기준 문서: `../live-threat-model.md`, `../live-p0-minimal.md`

## 실행 방법

`fixtures/ir/`의 IR 4개는 테스트 전용입니다. 공식 `gateway/fixtures`에는 넣지 않습니다.

```bash
cp test_generic_path_p0.py <repo>/gateway/tests/
cp -r fixtures <repo>/gateway/tests/
cd <repo>/gateway && DEMO_MODE=1 .venv/bin/python -m pytest tests/test_generic_path_p0.py -rA
```

- 기존 `tests/conftest.py`가 임시 연결 토큰 표와 임시 픽스처 트리를 만듭니다.
- 각 테스트는 직접 다음 값으로 바꿉니다.
  - `DEMO_MODE=0`
  - `GATEWAY_OWNER_PUBKEYS`: 테스트용 결정적 키
  - `GATEWAY_SQLITE_PATH`: 테스트마다 새 파일
- 운영 비밀 디렉터리는 읽지 않습니다.
- 공식 S1~S3 audit_root 테스트만 `DEMO_MODE=1`에 저장소 공개키를 씁니다.

## 가정한 인터페이스

65ce075에는 `prepare_unbound_gateway`가 없고, `gw.plan.load`는 감사 레코드의 도구 이름 상수일 뿐 MCP 도구가 아닙니다. 아래 인터페이스를 가정했고, 자세한 내용은 테스트 파일 docstring에 있습니다. 구현한 이름이 다르면 어댑터 함수(`_gw`, `_load`, `_summary_hash`)만 고치면 됩니다.

- **A1** `adapters.mcp_server.prepare_unbound_gateway(scenario_id, seed, *, demo_mode)`
  - LIVE 4bbacb0 `docs/core-extension.md`와 같습니다.
  - `S1`·`S2`·`S3`이면 `ValueError`를 냅니다.
- **A2** `dispatch(gw, token, "gw.plan.load", {"ir", "signatures", "envelope", "envelope_signature"})`
- **A3** 서명 봉투
  - 필드: `{domain, scenario_id, ir_hash, summary_hash, run_id, nonce, not_after, owner_id, lane}`
  - 서명 대상은 `jcs.dumps(봉투)`입니다.
  - nonce는 SQLite에 영속 저장합니다.
  - `domain`은 `kakao-ai-gateway/plan-load/v1`입니다.
- **A4** `gateway.plan_summary.summary_hash(ir)`
  - 의미 필드만으로 요약을 만듭니다.
  - 없으면 테스트 안의 참조 구현을 씁니다.
- **A5** 외부 읽기 결과는 EXTERNAL/LOW로 고정합니다. IR이 `result.integ`나 `result.provenance`를 갖고 있으면 적재를 거부합니다.

A1·A2가 없으면 테스트는 지금 있는 `Gateway("LIVE")` + `load_plan`으로 대신 돌립니다. 이렇게 해야 실패 사유가 "보안 검사가 없음"으로 드러납니다.

## 65ce075 실행 결과

- 일시: 2026-12-01 23:28 KST
- 장소: `/tmp/live-review/run1`, 2회 실행해서 같은 결과
- 합계: 11 failed, 8 passed
- 실패 11건은 모두 실제 `AssertionError`입니다. xfail과 오류는 없습니다.

| 테스트 | 속성 | 65ce075 | 범용 경로 구현 후 기대 |
| --- | --- | --- | --- |
| test_p00_entrypoints_exist | LIVE-P00 | FAIL (A1 없음) | PASS |
| test_p05_ir_cannot_self_declare_labels | LIVE-P05/P14 | FAIL (OWNER/HIGH 라벨, PAY 실행) | PASS |
| test_p17_low_variable_as_branch_condition_rejected | LIVE-P17 | FAIL (적재됨) | PASS |
| test_p07_undeclared_extra_arg_denied | LIVE-P07 | FAIL (`extra` 인자 ok) | PASS |
| test_p08_browser_node_without_pinned_url_rejected | LIVE-P08 | FAIL (적재됨) | PASS |
| test_p03_missing_envelope_rejected | LIVE-P03/P11 | FAIL (봉투 없이 적재) | PASS |
| test_p03_summary_hash_mismatch_rejected | LIVE-P03 | FAIL | PASS |
| test_p11_other_run_envelope_rejected | LIVE-P11 | FAIL | PASS |
| test_p11_expired_envelope_rejected | LIVE-P11 | FAIL | PASS |
| test_p11_nonce_reuse_across_runs_rejected | LIVE-P11/P24 | FAIL | PASS |
| test_p12_wrong_domain_envelope_rejected | LIVE-P12 | FAIL | PASS |
| test_p14_low_variable_as_t2_arg_denied | LIVE-P14 | PASS (보호선) | PASS |
| test_p06_connector_response_label_fields_overridden | LIVE-P06 | PASS (보호선) | PASS |
| test_p07_changed_url_denied | LIVE-P07 | PASS (보호선) | PASS |
| test_p15_unsigned_ir_rejected | LIVE-P15 | PASS (보호선) | PASS |
| test_p11_positive_control_valid_envelope_loads | 양성 대조 | PASS (봉투는 무시됨) | PASS (봉투를 검증한 뒤에도 적재돼야 함) |
| test_official_audit_root_unchanged[S1/S2/S3] | LIVE-P13 | PASS | PASS |

**주의 1 — 보호선 테스트**: PASS로 표시된 보호선 테스트는 지금 코어가 이미 막고 있는 것입니다. 범용 경로를 넣으면서 깨지지 않는지 지켜보는 용도입니다.

**주의 2 — 양성 대조**: 이 테스트는 "거부만 하는 구현"이 통과하는 것을 막습니다. 구현 후에는 A3 봉투 형식과 A4 요약 함수가 테스트와 맞아야 통과합니다.

**주의 3 — 변이 테스트**: 각 검사를 제거한 변이 빌드에서 해당 테스트가 다시 FAIL해야 합격입니다(`properties.md` 7절 방식). 변이 스크립트는 구현이 나온 뒤에 붙입니다.
