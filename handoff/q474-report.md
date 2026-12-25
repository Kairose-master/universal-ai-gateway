# q474 A1 작업 보고서

작업 사본은 `/workspace/kakao-gateway/wt-q474`, 브랜치는 `q474-a1-register-scripts-recording`이다. 기준 `integration/r21`의 `70d0f1e`는 `e4629bf`를 포함한다.

- Claude Code는 `claude mcp add`로 `mesh-memory`를 등록한다. Codex는 `~/.codex/config.toml`에 `mcp_servers.mesh_memory`를 추가한다. Codex 설정이 있으면 백업을 남기고 같은 이름이 이미 있으면 중단한다.
- 등록 스크립트는 묶음의 공개 토폴로지를 읽는다. 비서 자격 증명은 운영자가 준비한 파일의 경로로 전달한다. 미리보기는 환경 변수 값을 자리표시자로 출력한다.
- 12월 10일 대본은 [a1-recording-script.md](memory-split/a1-recording-script.md)에 있다. 지도는 별도 M1 재현에서 만든 상태 파일을 재생한다. 터미널 장면에는 그중 회의 흐름을 담았다.
- P200 정의를 두 문서 검사에서 사용하는 `security/properties.md`에 추가했다. 시나리오 재현성은 기존 LIVE-P116 시험으로 확인했다.

## 검증 결과

| 검증 | 결과 |
|---|---|
| `pytest mesh/tests gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 150건 통과 |
| 최종 등록 시험과 문서 참조 검사 두 개 재실행 | 115건 통과 |
| `scripts/ci_gate.sh --only pytest` | 1,434건 통과 |
| `scripts/ci_gate.sh --only roots` | 공식 S1~S3 핀 3개 일치 |
| M1 `run_demo`, `verify_audit` | seed 42, 실행 ID `m1`, 18단계, 교차 연결 14건, 시크릿 노출 0건. 노드 감사 루트 4개가 기존 M1 샘플과 일치했다. |
| 격리된 설정에서 실제 CLI 등록 | Claude Code와 Codex 등록 및 중복 거부를 확인했다. Codex 백업 바이트는 원본과 일치했고 중복 시도 뒤 설정 바이트는 같았다. |

변이 검사는 필요하지 않았다. 변경 대상은 등록 스크립트, 시험, 문서이며 `gateway/gateway` 제품 코드 변경은 없다.

현재 기준 어댑터에는 MCP 도구 4개가 있다. 기밀 해제 MCP 장면은 q473 적용과 도구 입력 스키마 확인이 필요하다. 대본에 현 기준에서 사용할 CLI 리허설 명령을 넣었다. 컴퓨터 A·B에서의 전체 촬영 흐름은 실행 전이다.

작업 및 초판 보고서 커밋은 `76ed9afde1ee80f07723437f5fa6cd459b7684ce`이다.
