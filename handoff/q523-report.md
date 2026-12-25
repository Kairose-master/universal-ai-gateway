보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `media/explainer/scenes-v2/mesh-term-0.png` | 새로 추적하는 1920×1080 PNG다. 감사 루트 문자가 없고 시작 명령이 `mesh-term-0.html`과 같다. |
| `media/explainer/scenes-v2/mesh-term-1.png` | 현재 M1 루트 4개의 전체 문자와 레코드 30 / 7 / 9 / 7이 HTML과 같다. |
| `media/explainer/scenes-v2/mesh-term-2.png` | `mesh-term-1.html`과 HTML이 같아 PNG 바이트도 같다. |
| `media/explainer/scenes-v2/mesh-term-3.png` | 같은 루트 4개 한 벌과, 시드 42·run_id m1의 두 번째 실행, `cmp` 결과 `same`이 HTML과 같다. |
| `media/explainer/scenes-v2/mesh-compare.png` | HTML의 축약 루트와 비교 칸이다. private-A만 같음이고 gateway·shared·private-B는 다름이다. |
| `handoff/q523-report.md` | 렌더 절차와 연 화면의 확인 결과다. |

기준은 작업 시작 때 `integration/r21`의 `38fd1df87376bacf248d8d2c7f5c3234bb2b428a`다. 이 커밋은 `2b49f76`의 자손이다. 작업 브랜치는 `q523-explainer-scene-png`다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험을 추가하지 않아 `security/properties.md`는 기준 커밋 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값도 기준 커밋 그대로다.

## 렌더

`media/explainer/README.md`는 v2 터미널·비교표 PNG의 도구로 `tools/term_v2.py`를 적는다. 그 파일은 저장소 밖 `/workspace/kakao-gateway/media/explainer/tools/term_v2.py`에 있다. 스크립트는 `rec21/meshterm.json`과 VM `conductor-result.json`으로 HTML을 쓴 뒤 Playwright Chromium 뷰포트 1920×1080, 대기 250ms, `screenshot`으로 PNG를 만든다. HTML을 다시 쓰면 q488이 맞춘 현재 M1 루트가 이전 VM 루트로 바뀐다. HTML 다섯 파일의 바이트를 유지하고, 같은 `venv21` Playwright와 같은 뷰포트·대기·screenshot 호출만 현재 HTML에 적용했다. Chromium은 `/home/box/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`이다.

파일 이름은 기존 PNG와 같다. 해상도는 기존 PNG와 같은 1920×1080, 8비트 RGB다. `gateway-explainer-v2.mp4`는 열지 않았다. 저장소 밖 `/workspace/kakao-gateway/media/explainer/scenes-v2/`의 기존 PNG 시각은 2026-12-03 19:49~19:50 그대로다.

## 확인

PNG를 열어 루트 줄을 읽었다. DejaVu Sans Mono로 같은 문자열을 그려 화면과 정규화 상관을 계산했다. 터미널은 CSS와 같은 23px, 비교표 숫자는 CSS와 같은 24px다.

HTML과 PNG에 있는 현재 루트는 다음 네 개다.

| 노드 | 레코드 | 감사 루트 |
| --- | --- | --- |
| gateway | 30 | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | 7 | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | 9 | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | 7 | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

| 파일 | 바이트 | 해상도 | 확인 |
| --- | --- | --- | --- |
| `mesh-term-0.png` | 43480 | 1920×1080 | 감사 루트 문자가 없다. 제목은 `터미널 · integration/r21 (716bcf8) · 박스 루프백 재실행`이고, 명령은 `python -m mesh.run_demo --dir "$D" --seed 42 --run-id m1 --json`이다. 현재 루트 4개와 이전 VM 루트 3개의 23px 상관은 0.24~0.29다. |
| `mesh-term-1.png` | 136051 | 1920×1080 | 위 네 루트의 전체 64자리가 화면에 있다. 상관은 gateway 0.887, shared 0.912, private-A 0.911, private-B 0.913이다. 레코드는 30 / 7 / 9 / 7이다. |
| `mesh-term-2.png` | 136051 | 1920×1080 | HTML이 `mesh-term-1.html`과 같다. PNG SHA-256 `643806f4a546f6a848a33c48db4f9c44d1ead130ceaf07a0c3e59472f8d75212`도 같다. |
| `mesh-term-3.png` | 167114 | 1920×1080 | 위 네 루트가 한 번 있고 상관은 `mesh-term-1.png`와 같다. 이어서 시드 42, run_id m1의 두 번째 실행과 `cmp` 결과 `same`이 있다. |
| `mesh-compare.png` | 88138 | 1920×1080 | private-A 9 `sha256:084e23a8…eff088` 같음, gateway 30 `sha256:38b467e1…24d849` 다름, shared 7 `sha256:b9f0cec9…c5bdd3` 다름, private-B 7 `sha256:2e6bdeba…209ffa` 다름. 축약 문자열 상관은 0.832, 0.874, 0.845, 0.830이다. |

`mesh-term-1.png`에서 이전 VM 전체 루트의 23px 상관은 gateway `91cb169e…` 0.407, shared `8ac8b937…` 0.400, private-B `0c749ace…` 0.384다. `mesh-compare.png`에서 이전 축약의 24px 상관은 0.524, 0.558, 0.499다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 115건 통과다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q523-ci scripts/ci_gate.sh --only pytest`는 1476건 통과, 1건 건너뜀, 29건 기대 실패, 31.24초, OVERALL PASS다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

변경 커밋은 `3c147044eae6f7994771c190e09d25127de89a64`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
