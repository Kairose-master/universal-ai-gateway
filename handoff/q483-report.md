# q483 문서와 기획서의 확장 기능 반영

2026-12-04 KST 기준은 integration/r21 `836d72a`다. `70d0f1e`가 조상이며 q470 공용 기록 보호와 q471 MCP 어댑터가 들어 있다. 작업 사본은 `/workspace/kakao-gateway/wt-q483`, 브랜치는 `q483-docs-sync`다.

## 반영 결과

- README, mesh 실행 안내와 설계, 기획서, plan.md 구현 현황에 공용·개인 메모리 분리, 공용 항목 저자·버전·철회, Claude Code·Codex의 어댑터 등록, M3~M8·B3와 x402 결속을 반영했다. x402는 테스트넷 명칭과 모의 네트워크를 허용하고, B3 x402 실행은 루프백 모의 결제다.
- q476~q482의 보고서를 확인했다. q477·q478·q480·q481은 초기 중단 근거로 기록했고, 현재 트리의 M3·M5·M7·M8 동작에는 q489~q492를 사용했다. M6의 할당량 보존은 q494를 따랐다. 실비서 연결 근거는 q474의 격리된 CLI 등록과 q471의 MCP SDK 호출이다.
- 구현 한계는 [기획서 구현 상태 7절](../proposal/02_impl_status.md#7-구현-한계)에 모았다.
- q489에서 양쪽 주인이 서명한 수락 게시를 M3 성사 조건으로 확인했다. 대본과 자막 텍스트를 수정했다. M1 17단계 화면 설명은 대본에 보존했다.

## 검증

| 확인 | 결과 |
| --- | --- |
| `test_design_docs_property_refs.py`, `test_env_vars_doc_complete.py`, `test_docs_property_ids_defined.py`, `mesh/tests/test_conductor.py` | `PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -m pytest … -q -n 4 -o addopts=`로 150건 통과. 전도기 시험에서 M1의 노드별 감사 루트 핀이 일치했다. |
| `scripts/ci_gate.sh --only pytest` | 1471건 통과, 1건 건너뜀, 예상 실패 29건. 게이트 PASS. 로그는 `/tmp/q483-ci/pytest.log`다. |
| `scripts/ci_gate.sh --only roots` | 공식 S1~S3 q94 핀 3건 일치. 로그는 `/tmp/q483-roots`에 있다. |
| 변경한 로컬 문서 링크와 앵커 및 `git diff --check` | 문서의 대상 55개를 확인했고 공백 오류 검사를 통과했다. |

코드·시험·픽스처·영상 파일 변경은 없으며, 속성 ID와 시나리오 시험을 추가하지 않았다. `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.

## 커밋

문서와 최초 보고서의 커밋은 `9d3e258ab0bc27aeba09be4cbf66d454114026eb`다. push하지 않았다.
