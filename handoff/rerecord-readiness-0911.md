# 재녹화 장면 09~11 준비 상태

기준은 작업 시작 때 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 `18bf70bc26e07624a5915b2942e4fc91f40e3593`이다. 동결은 2026-12-09다. 작업 사본은 `/workspace/kakao-gateway/wt-q610`이다. 경로는 이 작업 사본 루트에서 `test -e`로 확인했다. 저장소 밖 경로는 `/workspace/kakao-gateway/`로 시작하는 절대 경로로 적었다. 명령은 `PYTHONPATH=gateway:.`와 `/home/box/gate-venv-t/bin/python`으로 `--help`를 실행했고, 셸 블록은 `rerecord-shotlist.md`의 bash 블록 세 개를 파일로 뽑아 `bash -n`을 실행했다.

과제가 근거 표로 적은 `handoff/proposal-marks-priority.md`(q600)는 이 기준에 없다. 그 파일은 브랜치 `q600-proposal-marks-report`의 커밋 `6b62689`에만 있고, 기획서 근거 표시 정리 순서를 다룬다. 장면 09~11 항목은 그 파일에 없다.

출처 문서는 모두 `handoff/memory-split/` 아래의 `rerecord-shotlist.md`(촬영 지시서), `recording-order-r22-final.md`(순서표), `rerecord-subtitle-draft.md`(자막 초안), `scene-png-pairs.md`(PNG 쌍), `m9-plaza-scene.md`다. `m9-plaza-scene.md`는 M9 광장 장면만 다루고 장면 09~11 항목이 없다. 이 시트에서는 포트 9100·9101·9111~9113이 장면 09~11의 8766과 겹치지 않는다는 점만 확인했다.

## 장면 표

| 장면 | 보여 줄 명령(원문) | 포트 | 입력 파일 → 출력 경로 | 자막 초안 줄 | 장면 PNG 쌍 | 확인 결과 | 막힘 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 09 메모리 지도 (02:15.18–02:49.67) | `"$PY" -m mesh.run_demo --dir "$TAKES/m1" --seed 42 --run-id m1`<br>`GATEWAY_MESH_STATE="$TAKES/m1/mesh-run.json" "$PY" web/chat/server.py`<br>브라우저 `http://127.0.0.1:8766/mesh/?step=1` → 18단계까지 (`rerecord-shotlist.md:35-36`, `:13`) | 8766. `web/chat/server.py:531`의 `CHAT_PORT` 기본값이다. | 입력: 시드 42, run_id m1. 대조 기준 `mesh/fixtures/m1-state.sample.json`. 출력: `$TAKES/m1/mesh-run.json`(`mktemp -d` 아래). 화면 녹화 클립은 `scenes_v2.py:38`의 `("clip", "mesh", 0, 73)`이고, 기존 프레임은 `/workspace/kakao-gateway/media/explainer/rec21/mesh/`에 있다. | `rerecord-subtitle-draft.md:13-22`, 10줄 | 없음. 지도 화면 녹화 클립이다. `scenes-v2`에 09 전용 HTML·PNG가 없다. 순서표 `recording-order-r22-final.md:11`은 `mesh-term-0.png`, `mesh-term-1.png`, `mesh-term-3.png`를 장면 11에 둔다고 적는다. | `test -e` 통과: `mesh/run_demo.py`, `mesh/fixtures/m1-state.sample.json`, `web/chat/server.py`, `web/mesh/static/memory_map.js`, `web/mesh/static/index.html`, `/workspace/kakao-gateway/media/explainer/rec21/mesh`(파일 109개, PNG 107개, `.json` 1개, `.txt` 1개, 수정 시각 2026-12-03 19:26).<br>`mesh.run_demo --help` 종료 코드 0. 인자는 `--dir`, `--json`, `--seed`, `--run-id`이다.<br>shotlist 09 블록 `bash -n` 통과. | 1. `web/chat/server.py --help`는 인자를 읽지 않고 서버를 띄운다. `timeout 20`이 종료 코드 124로 끝냈다. 이후 8766 listen과 `web/chat/server.py` 프로세스가 없음을 확인했다. 도움말로는 확인할 수 없다. 대체: `bash -n`과 `web/chat/server.py:516-535`의 포트·기동 코드로 확인한다.<br>2. 기존 녹화 `rec21/rec-result-mesh.json`의 `url_after_click`은 `http://127.0.0.1:18861/mesh/`다. 지시서는 8766을 쓴다. 대체: 촬영 때 `CHAT_PORT`를 비워 8766으로 맞추고, 18861로 맞추려면 `CHAT_PORT=18861`을 지정한다(제안). |
| 10 나란히 보기 (02:49.67–03:06.58) | 09와 같은 서버에서 `http://127.0.0.1:8766/mesh/?view=split&step=8`, `step=13`, `step=16`, `step=18` (`rerecord-shotlist.md:14`) | 8766. 09 서버를 그대로 쓴다. | 입력: 09와 같은 `$TAKES/m1/mesh-run.json`. 새 출력 파일은 없다. 클립은 `scenes_v2.py:45`의 `("clip", "mesh", 73, 106)`이다. | `rerecord-subtitle-draft.md:23-28`, 6줄 | 없음. 09와 같은 녹화 클립이다. | `web/mesh/static/memory_map.js:39`가 `view=split`을 읽는다. 09 행의 경로 확인과 같다. | 09 행 1, 2와 같다. 순서표 `:11` 명령 칸은 `?view=split&step=8`, `step=13`, `step=16`, `step=18`을 적고, 자막이 이름을 적은 단계는 8과 16이라고 덧붙인다. 자막 초안 `:25`·`:26`과 지시서 `:14`도 그 단계다. 이 명령 칸은 `0967cf2`에 있다. |
| 11 루프백 비교 (03:06.58–03:24.79) | `"$PY" -m mesh.run_demo --dir "$D" --seed 42 --run-id m1 --json > /dev/null`<br>`"$PY" -m mesh.verify_audit "$D" --expect mesh/fixtures/m1-state.sample.json`<br>`"$PY" -m mesh.run_demo --dir "$D2" --seed 42 --run-id m1 --json > /dev/null`<br>`cmp "$D/mesh-run.json" "$D2/mesh-run.json" && echo same` (`rerecord-shotlist.md:45-49`) | 없음. 터미널과 정적 HTML이다. | 입력: 시드 42, run_id m1 두 번. 대조 기준 `mesh/fixtures/m1-state.sample.json`, VM 대조 `runs/kmesh-vm-20261203/mesh-run.json`. 출력: `$D/mesh-run.json`, `$D2/mesh-run.json`, stdout JSON. 화면: `media/explainer/scenes-v2/mesh-term-0.html`, `mesh-term-1.html`, `mesh-term-3.html`, `mesh-compare.html`. 조립은 `scenes_v2.py:49`. | `rerecord-subtitle-draft.md:29-36` 8줄, mesh-compare `:37-42` 6줄 | 있음. `mesh-term-0`, `mesh-term-1`, `mesh-term-2`, `mesh-term-3`, `mesh-compare`의 `.html`과 `.png`가 작업 사본과 `/workspace/kakao-gateway/media/explainer/scenes-v2/` 양쪽에 모두 있다. `mesh-term-2`는 조립 목록에 없다(`rerecord-shotlist.md:17`). | `test -e` 통과: `mesh/verify_audit.py`, `mesh/fixtures/m1-state.sample.json`, `runs/kmesh-vm-20261203/mesh-run.json`, 위 HTML·PNG 10개, `media/explainer/subtitles-v2.srt`, `media/explainer/script-v2.md`, `/workspace/kakao-gateway/media/explainer/tools/scenes_v2.py`.<br>`mesh.verify_audit --help` 종료 코드 0. 인자는 `dir`, `--expect`이다. `mesh.run_demo --help` 종료 코드 0.<br>shotlist 11 블록과 term-1 블록 `bash -n` 통과. | 1. `media/explainer/tools/scenes_v2.py`는 작업 사본에 없다(`test -e` 실패). 대체: 저장소 밖 `/workspace/kakao-gateway/media/explainer/tools/scenes_v2.py`. 지시서 `:21`도 이 파일을 저장소 밖에 둔다.<br>2. 순서표의 감사 행 `:27`은 M1 검증 뒤 `jq -r '.audit_root' "$TAKES/b3-mock.json" "$TAKES/b3-x402.json"`도 보여 준다. 그 입력은 B3 리허설(`:90-92`) 출력이다. 장면 11만 따로 촬영하면 이 두 파일이 없다. 대체: 지시서 `:23`처럼 장면 11 화면을 M1 터미널과 비교표로 한정하거나, B3 명령을 먼저 실행한다(제안). |

## 순서표와 자막 초안의 장면 순서 대조

자막 초안 `rerecord-subtitle-draft.md:13-42`의 순서는 09 → 10 → 11 → mesh-compare이고 네 묶음이 연달아 있다.

순서표 `recording-order-r22-final.md:9-27`에서 09와 10은 첫 행 M1(`:11`)에 있고, 11은 마지막 행 `감사 루트 대조`(`:27`)에 있다. 그 사이에 A1, A2, A4, B4, M9-0~M9-8, B3 터미널, B3 x402 화면 행 15개가 있다.

| 항목 | 순서표 | 자막 초안 | 차이 |
| --- | --- | --- | --- |
| 09·10·11 상대 순서 | 09, 10 (M1 행) → … → 11 (감사 행) | 09 → 10 → 11 | 상대 순서는 같다. 순서표에서는 10과 11 사이에 15개 행이 있다. |
| 장면 10 단계 | 명령 칸은 `?view=split&step=8`, `step=13`, `step=16`, `step=18`이다. 재녹화 칸은 기존 영상의 02:51 단계 18, 02:59 단계 13을 적는다. | 단계 8(`:25`), 단계 16(`:26`). 근거 칸에 `?view=split&step=8`, `step=16`이 있다. | 명령 칸, 초안, 지시서 `:14`의 네 단계가 같다. `0967cf2`가 명령 칸을 고쳤다. |
| mesh-term PNG 배정 | M1 행(`:11`) 재녹화 칸은 `mesh-term-0.png`, `mesh-term-1.png`, `mesh-term-3.png`를 장면 11에 둔다고 적고 `scenes_v2.py:49`를 가리킨다. 감사 행(`:27`)은 `mesh-compare.png`를 적는다. | mesh-term-1·3 문장은 장면 11(`:29-36`)에 있고 mesh-compare는 `:37-42`다. | 순서표 문장, 초안, 지시서 `:16-18`, `scenes_v2.py:49`가 장면 11로 같다. `mesh-term-2.png`는 조립 목록과 순서표 문장에 없다. |
| 장면 11 화면 범위 | M1 검증과 두 B3 `audit_root`를 차례로 보여 준다. | 초안 `:35`에 두 B3 루트 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이 있다. | 초안 `:35`와 순서표 `:27`의 B3 루트가 같다. 화면에 넣으려면 순서표 `:89-99`의 B3 리허설을 먼저 실행한다. |
| 시각 | 재녹화 칸: 09 02:15.18–02:49.67, 10 02:49.67–03:06.58, 11 03:06.58–03:24.79 | 같은 구간. 11은 03:06.58–03:18.19와 mesh-compare 03:18.19–03:24.79로 나뉜다. | 구간 경계는 같다. |

## 시험

이번 변경은 handoff 문서 하나다. 새 시험과 속성 ID 정의는 넣지 않았다. 문서 속성 참조 시험 두 개의 결과는 보고서 `handoff/q610-report.md`에 적는다.
