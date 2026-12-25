보안 감사 대상

- `sdk/examples/*.py`의 도움말 진입점과 서버·키 오류 출력
- `sdk/tests/test_examples_help.py`의 예제 실행 검증
- `sdk/README.md`의 예제 실행 순서
- `security/properties.md`의 LIVE-P539 정의와 시험 연결

시작 시점 `integration/r21`은 `2fc72c85cc2cbc436a8fd7877a129c41ecf1c38e`이다. `f10a873`을 포함한다.
`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `80f10e647a1397b111598bdbd3335bd6ab253bb1`이다.
동결일은 2026-12-09이다.

실행마다 새 임시 디렉터리를 현재 디렉터리와 HOME으로 사용했다. 환경 변수는 HOME과 LANG만 전달했고 표준 입력은 `/dev/null`로 연결했다. Python은 `-B`로 실행했다. Linux seccomp으로 `socket`, `connect`, `io_uring_setup`을 차단했다. 모든 행은 개별 프로세스에서 얻은 결과이며, 작업 디렉터리에는 파일이 생기지 않았다. 출력 열에서 줄바꿈은 줄 단위로 표시했다.

## 변경 전

| 예제 | 인자 | 종료 코드 | stdout | stderr |
| --- | --- | --- | --- | --- |
| `anthropic_fake.py` | `--help` | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `anthropic_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `gemini_fake.py` | `--help` | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `gemini_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `mcp_fake.py` | `--help` | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `mcp_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `mcp_stdio_server.py` | `--help` | 0 | 없음 | 없음 |
| `mcp_stdio_server.py` | 없음 | 0 | 없음 | 없음 |
| `openai_fake.py` | `--help` | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `openai_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |

## 변경 후

| 예제 | 인자 | 종료 코드 | stdout | stderr |
| --- | --- | --- | --- | --- |
| `anthropic_fake.py` | `--help` | 0 | `Usage: python anthropic_fake.py`<br>`Anthropic 도구 사용 예제. FakeTransport와 대기 판정 대역만 사용한다.`<br>`서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.` | 없음 |
| `anthropic_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `gemini_fake.py` | `--help` | 0 | `Usage: python gemini_fake.py`<br>`Gemini 함수 호출 예제. FakeTransport와 대기 판정 대역만 사용한다.`<br>`서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.` | 없음 |
| `gemini_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `mcp_fake.py` | `--help` | 0 | `Usage: python mcp_fake.py`<br>`MCP 클라이언트 예제. FakeTransport와 대기 판정 대역만 사용한다.`<br>`서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.` | 없음 |
| `mcp_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |
| `mcp_stdio_server.py` | `--help` | 0 | `Usage: python mcp_stdio_server.py`<br>`FakeTransport로 동작하는 로컬 MCP stdio 예제.`<br>`MCP 클라이언트에서 이 명령을 시작하고 표준 입력으로 줄 단위 JSON-RPC를 보낸다.` | 없음 |
| `mcp_stdio_server.py` | 없음 | 1 | 없음 | `표준 입력이 닫힐 때까지 MCP 요청을 받지 못했다.`<br>`조치로 MCP 클라이언트에 이 서버 명령을 등록한 뒤 연결한다.` |
| `openai_fake.py` | `--help` | 0 | `Usage: python openai_fake.py`<br>`OpenAI 함수 호출 예제. FakeTransport와 대기 판정 대역만 사용한다.`<br>`서버와 API 키 없이 실행하며 Intent 해시와 대기 판정을 출력한다.` | 없음 |
| `openai_fake.py` | 없음 | 0 | `sha256:8676832dfa649d5e1b0cf098a8d648f9b0ccc8ea3a898a60d57cbc3e8dce23be`<br>`{"decision":"pending","reason_code":"pending_owner_approval"}` | 없음 |

네 대역 예제는 서버와 API 키를 요구하지 않는다. 인자 없는 실행의 stdout, stderr, 종료 코드는 변경 전과 일치한다. 서버·키 부재에 따른 비정상 종료는 라이브 연결을 추가해야 관찰할 수 있으므로 이 작업의 시험은 네 대역 예제에서 기존 성공을 확인한다. MCP stdio는 서버 프로세스 자체이며, 클라이언트 입력 없이 EOF를 받으면 종료 코드 1과 두 줄의 stderr를 반환한다. 새 시험은 이 실패 경로를 검사한다.

제품 코드인 `gateway/gateway`를 수정하지 않아 변이 검사는 필요하지 않다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값을 담은 파일 변경은 0건이다. 새 시나리오를 추가하지 않았다.

## 커밋

- `4958ee6c1c3033070bac3e575a2f36605f2f3ddf` 보안 감사 보고서 초안
- `5bb43ca0cc8483d50fc49eca8562b67802a11f12` SDK 예제 도움말과 MCP 입력 안내
- `a115dd1c57a96c1009672b42bb45ac40639794df` SDK 시험, README, LIVE-P539
- `64c91203e2e2427b1b068631a5fa210014bc3838` 실행 전후 표 기록
- `afa8d4952b10bcd74534a12b2f398e2554117a5c` LIVE-P539 본문과 시험 노드 연결

- `e75335741d7be3967921707c0df8e4934c46c310` SDK 시험과 속성 검사 결과 기록

## 시험 결과

- 저장소 루트를 `PYTHONPATH`에 넣고 SDK 디렉터리에서 `python -m pytest tests -q`를 실행해 78건이 통과했다. `/home/box/gate-venv-t/bin/python -m pytest tests conformance -q -n 4`에서 97건이 통과했다.
- `PYTHONPATH`를 설정하지 않고 SDK 디렉터리에서 실행하면 기존 `test_gemini_example.py`가 `sdk`를 가져오지 못해 수집 단계에서 종료 코드 2를 반환한다. 시작 기준 커밋의 별도 복사본에서도 이 오류를 재현했다.
- `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`를 함께 실행해 통과했다.
- 네트워크를 차단한 상태에서 기준과 변경 후 MCP stdio 서버에 `initialize`와 `tools/list`를 보냈다. stdout과 stderr 및 종료 코드가 일치했다.
- 첫 `scripts/ci_gate.sh --only pytest` 실행에서 1,608건이 통과했고 1건이 실패했다. 속성 표의 경로 검사에서 `sdk/tests/`가 허용 접두사에 없었다. LIVE-P526에서 쓰는 본문 형식을 적용해 LIVE-P539를 두 SDK 시험 노드에 연결했다.
- 두 번째 `scripts/ci_gate.sh --only pytest` 실행은 종료 코드 0이다. 1,609건이 통과했고 1건이 건너뛰어졌으며 실패와 오류는 0건이다.
