# 빌더 도구 목록 스키마 점검

기준 커밋은 `8609b2a90ebee341b8877c6f78043b03daa6f761`이다.
로컬 빌더의 `mcp`와 `plaza` 표면을 각각 임시 포트로 기동했다. 합성 Bearer 토큰으로 초기화한 뒤 `tools/list`를 읽었다.

```bash
python scripts/builder_tool_lint.py
python scripts/builder_tool_lint.py --surface plaza
```

각 명령에 `--json`을 붙여 기계 판독용 결과를 얻을 수 있다.
기동 중인 루프백 서버는 `--url http://127.0.0.1:<포트>/mcp`로 선택한다. 해당 서버의 Bearer 토큰은 `BUILDER_TOOL_LINT_TOKEN`에서 읽는다.

| 규칙 | 검사 항목 | 공식 MCP 13개 | 광장 MCP 6개 |
| --- | --- | --- | --- |
| a | 도구 이름 | PASS (0건) | PASS (0건) |
| b | 한국어 설명 | FAIL (1건) | PASS (0건) |
| c | 입력 스키마 | FAIL (101건) | PASS (0건) |
| d | 키·토큰 형태 | PASS (0건) | PASS (0건) |
| e | 사람 확인 안내 | WARN (2건) | WARN (1건) |

공식 MCP의 종료 코드는 1이고 광장 MCP의 종료 코드는 0이다.
각 표면의 JSON을 두 번 수집해 바이트가 같은지 확인했다. 기동 중인 같은 표면을 `--url`로 읽어 두 결과와 일치함을 확인했다.

## FAIL과 WARN의 원인

- b FAIL · `gw.payment.quote` 설명은 17자로 최소 길이 20자를 밑돈다.
- c FAIL · 공식 도구 13개의 입력 스키마에 속한 `actor`에 type이 없다. (13건)
- c FAIL · 공식 도구 13개의 입력 스키마에 속한 `integrity`에 type이 없다. (13건)
- c FAIL · 공식 도구 13개의 입력 스키마에 속한 `label`에 type이 없다. (13건)
- c FAIL · 공식 도구 13개의 입력 스키마에 속한 `lane`에 type이 없다. (13건)
- c FAIL · 공식 도구 13개의 입력 스키마에 속한 `owner`에 type이 없다. (13건)
- c FAIL · 공식 호출 도구 12개의 공통 스키마에 속한 `idempotency_key`에 한국어 description이 없다. (12건)
- c FAIL · 공식 호출 도구 12개의 공통 스키마에 속한 `intent_id`에 한국어 description이 없다. (12건)
- c FAIL · 공식 호출 도구 12개의 공통 스키마에 속한 `ir_hash`에 한국어 description이 없다. (12건)
- e WARN · `gw.memory.write` 설명에 사람 확인이 필요하다는 안내가 없다.
- e WARN · `gw.doc.merge_section` 설명에 사람 확인이 필요하다는 안내가 없다.
- e WARN · `plaza_reset` 설명에 사람 확인이 필요하다는 안내가 없다.

규칙 d는 설명과 스키마의 키 및 문자열 값을 순회하며 24자 이상의 연속 토큰 후보와 알려진 키 형태를 검사한다. 규칙 e는 현재 결제·발신·공유 변경 도구 이름과 밑줄 별칭을 대조한다.
