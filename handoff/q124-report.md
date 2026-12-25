# B26 SDK 적합성 시험과 MCP stdio 예제

- 기준 SHA는 `44a9b4f`이다.
- 구현 SHA는 `cabbd7ee56a8babc1febe69e387ae476038ea24b`이다.
- 브랜치는 `feature/sdk-conformance`다.

## 시험 목록과 속성 ID

| 시험 | 속성 ID | 계약 단계와 판정 기준 |
| --- | --- | --- |
| `test_p85_intent_and_verdict_contract` 공통 검증 | P85(a) | 파싱한 호출이 `GatewayPort.submit`에 미서명 Intent 제안으로 도착한다. 도구, 인자, 전이, 연결 오너, 계획 해시를 확인한다. |
| 같은 시험의 `P85-b-deny`, `P85-b-pending` | P85(b) | 판정 결과에 데이터가 있어도 모델용 본문에는 `decision`과 `reason_code`만 담긴다. 대역의 집행 카운터는 0이다. |
| 같은 시험의 `P85-c-no-read-up` | P85(c), CHK-BLP | L1 세션에 대한 L3 결과 투영은 `{"withheld": true, "reason_code": "no_read_up"}`을 반환한다. |
| 같은 시험의 고정 digest 검증 | P85(d) | 호출 ID와 메시지 표현이 달라도 공통 입력의 digest는 `sha256:1b878517235f903e2ebf29f46d42fa503b159ce11063aa55585910f9aeed1d95`다. stdio 경로에는 서로 다른 요청 ID로 같은 호출을 두 번 보낸다. |
| `test_p85_mcp_stdio_entry_point` | P85 stdio | 로컬 MCP 클라이언트가 예제 프로세스를 실행해 초기화, `tools/list`, `tools/call`을 완료하고 대기 본문을 받는다. |

공통 계약 시험은 OpenAI, Anthropic, MCP 직접 호출, MCP stdio에 거부·대기·withheld 세 판정을 적용해 총 12건을 실행한다. 프로세스 시험 1건과 기존 SDK 시험 8건을 합쳐 21건이다. 적합성 시험의 모델 전송과 판정은 `FakeTransport`와 `ScriptedGateway`로 재현한다. stdio 예제는 프로토콜 버전 `2025-03-26`을 사용하며 데모 도구 `gw.memory.read`를 제공한다.

## 재현 명령

저장소 루트에서 실행한다.

```bash
PY=/workspace/kakao-gateway/gateway/.venv/bin/python
"$PY" -m pytest sdk/tests sdk/conformance -o addopts='' -q
(cd gateway && "$PY" -m pytest -m 'not mutation')
(cd gateway && flock /workspace/kakao-gateway/handoff/hr/mutants.lock "$PY" -m pytest -m mutation)
gitleaks git --redact --no-banner --config gateway/.gitleaks.toml --log-opts='44a9b4f..HEAD'
git diff --check 44a9b4f..HEAD
git diff --check
```

MCP 클라이언트의 stdio 서버 명령으로 다음을 등록한다. 인자는 저장소 루트 기준 경로이며, 다른 디렉터리에서 실행할 때는 스크립트 절대 경로를 지정한다.

```bash
/workspace/kakao-gateway/gateway/.venv/bin/python sdk/examples/mcp_stdio_server.py
```

## 검증 결과

- SDK 기존 시험 8건과 적합성 시험 13건, 총 21건 통과.
- gateway 일반 시험 652건 통과.
- gateway 변이 시험은 24건은 다른 작업이 공용 잠금을 보유해 실행하지 못했다.
- 기준 SHA 이후 변경분에서 gitleaks 탐지 0건. `git diff --check` 통과.
