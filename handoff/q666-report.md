보안 감사 대상

- `gateway/tests/test_media_refs_exist.py`에서 녹화 문서의 참조 수 하한과 기존 누락 예외를 확인한다.
- `security/properties.md`에서 `LIVE-P517` 정의와 시험 노드를 확인한다.
- `handoff/q666-report.md`에 기준과 실행 결과를 기록한다.

작업 시작 시 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`다. 이 커밋은 `f10a873`의 후속이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `dca18b1b47f6fb3371cf4b1e44eff404504c8265`다. 동결일은 2026-12-09다.

## 참조 범위

`handoff/memory-split`의 마크다운 22개와 `handoff/recording-order-check.md`에서 백틱으로 표시된 파일 참조 178건을 추출했다. 장면의 짧은 파일 이름과 `scenes-v2/` 상대 경로는 `media/explainer/scenes-v2/`를 기준으로 해석한다. 자막의 짧은 파일 이름은 `media/explainer/`를 기준으로 해석한다. 줄 번호 표기는 경로에서 뺀다. 파일명을 하나로 특정하지 않는 글로브와 `web/x402view/index.html`처럼 다른 디렉터리를 가리키는 참조는 검사 범위에서 제외했다.

기존 누락을 제외하고 서로 다른 Git 추적 파일 13개를 확인했다. 장면 PNG 5개, 장면 HTML 5개, SRT 1개, 명시적 `media/` 경로로 인용한 대본과 인트로 영상 각 1개다. 현재 참조에 VTT는 없다. 검사 하한은 13개다.

## 기준 커밋의 누락

| 파일 | 참조 위치 | 사유 |
| --- | --- | --- |
| `media/explainer/scenes-v2/term-replay-1.png` | 최종 녹화 순서표 29행 | 기존 영상의 장면 07 자료로 언급되며 기준 커밋에 없다. |
| `media/explainer/scenes-v2/term-replay-2.png` | 최종 녹화 순서표 29행 | 기존 영상의 장면 07 자료로 언급되며 기준 커밋에 없다. |
| `media/explainer/scenes-v2/d08-audit.png` | 최종 녹화 순서표 29행 | 기존 영상의 장면 07 자료로 언급되며 기준 커밋에 없다. |
| `media/explainer/scenes-v2/d10-mesh.png` | 최종 녹화 순서표 29행 | 기존 영상의 장면 08 자료로 언급되며 기준 커밋에 없다. |
| `media/explainer/tools/scenes_v2.py` | 최종 녹화 순서표 11행, 재녹화 숏리스트 21행 | 숏리스트가 저장소 밖 촬영용 조립 스크립트로 설명한다. |

`KNOWN_MISSING`에는 위 경로 5개와 참조 문서의 조합 6개를 기록했다. 같은 경로가 다른 문서에 새로 등장하면 검사하며, 예외 경로가 Git에 추가되면 해당 문서에서도 검사한다.

## 저장소 밖 절대 경로 목록

- `/workspace/kakao-gateway/media/explainer/gateway-explainer-v2.mp4`
- `/workspace/kakao-gateway/media/explainer/scenes-v2/`

위 목록은 문서에서 읽었다. 존재 여부 검사는 생략했다.

## 실행 결과

| 검사 | 결과 |
| --- | --- |
| `test_media_refs_exist.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py` | 지정 Python과 `-q -n 4`로 119개 통과. |
| 참조 오타 검출 | `scene-png-pairs.md` 13행의 `mesh-compare.html`을 `mesh-compare-q666-typo.html`로 임시 변경했을 때 종료 코드 1로 실패했다. 출력에 문서 경로, 13행, 누락 경로가 표시됐다. 원문 복원 후 같은 시험이 통과했다. |
| M1 재현성 | 기존 `mesh/tests/test_demo.py::test_live_p116_two_demo_runs_have_same_roots_and_steps` 통과. 두 실행의 노드 감사 루트와 18단계 판정이 일치했다. |
| 공식 S1~S3 핀 | `gateway/`에서 지정 Python으로 `../scripts/ci_audit_roots.py`를 실행해 q94 루트 3개가 모두 일치했다. |
| 전체 pytest 게이트 | 지정 Python을 `GATE_PYTHON`에 설정하고 `scripts/ci_gate.sh --only pytest` 실행. 1601개 통과, 1개 건너뜀, 실패·오류 0개. |
| 변이 검사 필요 여부 | 제품 코드 변경이 없어 불필요하다. |

시험과 속성 정의 커밋은 `3aa3d767b9ceba0848445c7fb46330ee30d62b85`다.
