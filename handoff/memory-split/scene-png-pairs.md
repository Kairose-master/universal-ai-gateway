# scenes-v2 HTML과 PNG 쌍

기준은 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 `a4ff42c906a9e6bad19b13581df8ade57e5b05e3`이다. 그 커밋 제목은 `Repin the P23 tree after merging q560 to q572`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q578`이고 브랜치는 `q578-scene-png-pairs`이다. 동결은 2026-12-09이다. HTML과 PNG 바이트는 그대로 두었다.

`media/explainer/scenes-v2`의 작업 트리 파일과 `git ls-files` 결과는 아래 10개다. 추적되지 않은 파일은 없다.

## 쌍과 마지막 커밋

`git log -1 --format='%H %aI %s'`로 읽었다. HTML 다섯 파일의 마지막 커밋은 같다. PNG 다섯 파일의 마지막 커밋은 같다. HTML 커밋 `df684e05893de095742e55bc0075ad828f023ac7`은 PNG 커밋 `3c147044eae6f7994771c190e09d25127de89a64`의 조상이다. PNG 커밋 뒤로 이 디렉터리를 바꾼 커밋은 없다. HEAD blob은 각 파일의 마지막 커밋 blob과 같다.

| 파일 | 짝 | 마지막 커밋 | 시각 | 제목 |
| --- | --- | --- | --- | --- |
| `media/explainer/scenes-v2/mesh-compare.html` | `mesh-compare.png` | `df684e05893de095742e55bc0075ad828f023ac7` | 2026-12-04T00:06:02+09:00 | q488 녹화 문서의 감사 루트를 현재 핀에 맞춘다 |
| `media/explainer/scenes-v2/mesh-compare.png` | `mesh-compare.html` | `3c147044eae6f7994771c190e09d25127de89a64` | 2026-12-04T02:37:49+09:00 | q523 바뀐 설명 장면 HTML을 1920x1080 PNG로 다시 만든다. |
| `media/explainer/scenes-v2/mesh-term-0.html` | `mesh-term-0.png` | `df684e05893de095742e55bc0075ad828f023ac7` | 2026-12-04T00:06:02+09:00 | q488 녹화 문서의 감사 루트를 현재 핀에 맞춘다 |
| `media/explainer/scenes-v2/mesh-term-0.png` | `mesh-term-0.html` | `3c147044eae6f7994771c190e09d25127de89a64` | 2026-12-04T02:37:49+09:00 | q523 바뀐 설명 장면 HTML을 1920x1080 PNG로 다시 만든다. |
| `media/explainer/scenes-v2/mesh-term-1.html` | `mesh-term-1.png` | `df684e05893de095742e55bc0075ad828f023ac7` | 2026-12-04T00:06:02+09:00 | q488 녹화 문서의 감사 루트를 현재 핀에 맞춘다 |
| `media/explainer/scenes-v2/mesh-term-1.png` | `mesh-term-1.html` | `3c147044eae6f7994771c190e09d25127de89a64` | 2026-12-04T02:37:49+09:00 | q523 바뀐 설명 장면 HTML을 1920x1080 PNG로 다시 만든다. |
| `media/explainer/scenes-v2/mesh-term-2.html` | `mesh-term-2.png` | `df684e05893de095742e55bc0075ad828f023ac7` | 2026-12-04T00:06:02+09:00 | q488 녹화 문서의 감사 루트를 현재 핀에 맞춘다 |
| `media/explainer/scenes-v2/mesh-term-2.png` | `mesh-term-2.html` | `3c147044eae6f7994771c190e09d25127de89a64` | 2026-12-04T02:37:49+09:00 | q523 바뀐 설명 장면 HTML을 1920x1080 PNG로 다시 만든다. |
| `media/explainer/scenes-v2/mesh-term-3.html` | `mesh-term-3.png` | `df684e05893de095742e55bc0075ad828f023ac7` | 2026-12-04T00:06:02+09:00 | q488 녹화 문서의 감사 루트를 현재 핀에 맞춘다 |
| `media/explainer/scenes-v2/mesh-term-3.png` | `mesh-term-3.html` | `3c147044eae6f7994771c190e09d25127de89a64` | 2026-12-04T02:37:49+09:00 | q523 바뀐 설명 장면 HTML을 1920x1080 PNG로 다시 만든다. |

HTML만 있는 파일: 없음. PNG만 있는 파일: 없음.

`mesh-term-1.html`과 `mesh-term-2.html`의 SHA-256은 `51d4f2c48e753370f7468f38b0d2ee4a0fd501c29c29b6fb1a595223ce710aa9`로 같다. `mesh-term-1.png`와 `mesh-term-2.png`의 SHA-256은 `643806f4a546f6a848a33c48db4f9c44d1ead130ceaf07a0c3e59472f8d75212`로 같다. PNG는 1920×1080, 8비트 RGB다. 바이트 크기는 `mesh-compare.png` 88138, `mesh-term-0.png` 43480, `mesh-term-1.png` 136051, `mesh-term-2.png` 136051, `mesh-term-3.png` 167114이다.

## HTML에서 뽑은 값

루트 접두사는 `sha256:` 뒤 16진 8자다. 터미널 HTML의 단계 수는 본문에 없다. 비교표의 단계 수는 `18/18`이다.

| 파일 | 루트 접두사 | 단계 수 | 레코드 수 |
| --- | --- | --- | --- |
| `mesh-term-0.html` | 없음 | 없음 | 없음 |
| `mesh-term-1.html` | gateway `38b467e1`, shared `b9f0cec9`, private-A `084e23a8`, private-B `2e6bdeba` | 없음 | gateway 30, shared 7, private-A 9, private-B 7 |
| `mesh-term-2.html` | `mesh-term-1.html`과 같은 네 접두사 | 없음 | gateway 30, shared 7, private-A 9, private-B 7 |
| `mesh-term-3.html` | `mesh-term-1.html`과 같은 네 접두사 | 없음 | gateway 30, shared 7, private-A 9, private-B 7 |
| `mesh-compare.html` | private-A `084e23a8`, gateway `38b467e1`, shared `b9f0cec9`, private-B `2e6bdeba` | 18/18 | private-A 9, gateway 30, shared 7, private-B 7 |

터미널 전체 루트는 네 장면이 같은 한 벌이다.

| 노드 | 레코드 | 감사 루트 |
| --- | --- | --- |
| gateway | 30 | `sha256:38b467e19b1de0261821acc5fadb46f7ceca68d6f6a1f3dc7f821b170324d849` |
| shared | 7 | `sha256:b9f0cec95a7c95487370148f57d21263d715684edbe0c07db7daaa0351c5bdd3` |
| private-A | 9 | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088` |
| private-B | 7 | `sha256:2e6bdebad9537a3e005a033f8e4375a3b1679fe2979766bee263d7482c209ffa` |

`mesh-term-1.html`과 `mesh-term-2.html`은 이 네 줄과 `"links": 14, "errors": []`에서 끝난다. `mesh-term-3.html`은 그 다음에 시드 42, `run_id m1`의 두 번째 실행과 `cmp "$D/mesh-run.json" "$D2/mesh-run.json" && echo same`, 출력 `same`이 있다.

`mesh-compare.html`의 축약 루트와 비교 칸은 다음이다. 축약 기호는 `…`(U+2026)이다.

| 노드 | 레코드 | 현재 감사 루트 | q470 이전 VM 기록과 비교 |
| --- | --- | --- | --- |
| private-A | 9 | `sha256:084e23a8…eff088` | 같음 |
| gateway | 30 | `sha256:38b467e1…24d849` | 다름 |
| shared | 7 | `sha256:b9f0cec9…c5bdd3` | 다름 |
| private-B | 7 | `sha256:2e6bdeba…209ffa` | 다름 |

하단 문장은 `현재 루프백 두 실행의 mesh-run.json 일치 · 단계 판정 18/18 · 교차 연결 14개 · 감사 검증 오류 0건`이다.

`mesh-term-0.html`에 보이는 명령은 세 줄이다. `export PYTHONPATH=gateway:.`, `D=$(mktemp -d)`, `python -m mesh.run_demo --dir "$D" --seed 42 --run-id m1 --json > /dev/null`. 막대 문구는 `터미널 · integration/r21 (716bcf8) · 박스 루프백 재실행`이다.

## PNG에서 읽은 문자

PNG 다섯 장을 Read로 열었다. 23px 터미널 글자는 같은 PNG에서 줄을 잘라 확대한 뒤 다시 읽었다.

| PNG | 보이는 루트 접두사 | 보이는 단계 수 | 보이는 레코드 수 | HTML과 비교 |
| --- | --- | --- | --- | --- |
| `mesh-term-0.png` | 없음. `sha256` 문자가 없다. | 없음 | 없음 | 막대 문구와 위 세 명령이 HTML과 같다. |
| `mesh-term-1.png` | `38b467e1`, `b9f0cec9`, `084e23a8`, `2e6bdeba` | 없음 | 30, 7, 9, 7 | 네 루트 64자리와 `"links": 14`가 HTML과 같다. |
| `mesh-term-2.png` | `mesh-term-1.png`와 같다 | 없음 | 30, 7, 9, 7 | PNG 바이트가 `mesh-term-1.png`와 같다. |
| `mesh-term-3.png` | `38b467e1`, `b9f0cec9`, `084e23a8`, `2e6bdeba` | 없음 | 30, 7, 9, 7 | 위쪽 480행 픽셀이 `mesh-term-1.png`와 같다. 이어서 시드 42, `--run-id m1`, `echo same`, 출력 `same`이 HTML과 같다. |
| `mesh-compare.png` | `084e23a8`, `38b467e1`, `b9f0cec9`, `2e6bdeba` | 18/18 | 9, 30, 7, 7 | 축약 루트, 같음 1칸, 다름 3칸, 하단 18/18, 교차 연결 14개, 오류 0건이 HTML과 같다. |

`mesh-term-1.png`에서 읽은 전체 루트는 HTML 표의 64자리와 같다. gateway는 `…0324d849`와 레코드 30, shared는 `…51c5bdd3`와 레코드 7, private-A는 `…aeff088`와 레코드 9, private-B는 `…2c209ffa`와 레코드 7, 닫는 중괄호 두 개다.

비교표 해시 칸의 잉크 폭은 private-A 314px, gateway 313px, shared 313px, private-B 313px이다. DejaVu Sans Mono 24px에서 `sha256:084e23a8…eff088`의 폭은 318px이다. 화면에 보이는 축약 기호는 HTML의 `…`이다.

## 다른 곳

값이 다른 파일은 없다.
