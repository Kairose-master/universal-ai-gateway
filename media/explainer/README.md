# media/explainer

범용 AI 게이트웨이 내부 설명 영상(공식 제출 영상과 별개). 저장소 비공개 — 업로드·외부 게시 금지.

- `gateway-explainer.mp4` 결과 영상, `subtitles.srt` 자막(영상에 번인), `script.md` 장면·내레이션·수치 근거, `thumbnail.png`
- `scenes/` 도식·터미널·제목 PNG(+HTML 원본), `rec/` 실제 화면 캡처 프레임과 실행 기록
- `tools/rec.py` 캡처(실제 AI 장면은 `omni-coder` 래퍼 안에서 `python tools/rec.py live`), `tools/diagrams.py`, `tools/term_title.py`, `tools/build.py` 조립
- `src/` integration/r20 14c6ffd 읽기용 클론, `venv/` 도구용 가상환경(다시 만들 수 있음), `work/` 중간 산출물

## v2 (integration/r21 840a38f)

- `gateway-explainer-v2.mp4`(4:54), `subtitles-v2.srt`, `script-v2.md`(장면·내레이션·근거·점검 결과), `thumbnail-v2.png`
- `scenes-v2/` 도식·터미널·비교표 PNG, `rec21/` r21 화면 캡처 프레임과 실행 기록(`live-attempt1`은 버린 첫 시도)
- `tools/rec21.py`(live는 `omni-coder` 래퍼 안에서), `tools/diagrams_v2.py`, `tools/term_v2.py`, `tools/scenes_v2.py`, `tools/build_v2.py`
- `src21/` r21 읽기용 클론, `venv21/` 도구용 가상환경. 메모리 지도 장면은 VM 실행 기록을 그린 화면이며 영상 안에 ‘실행 기록’ 라벨이 붙어 있음.

## 12/10 녹화

장면 09~11에는 현재 M1 실행 결과를 사용한다. [실행 기록 안내](src21/runs/kmesh-vm-20261203/README-pre-q470.md)에 이전 VM 기록의 기준을 적었다. 기존 영상의 재녹화 구간은 [q488 보고서](../../handoff/q488-report.md)에 있다.
