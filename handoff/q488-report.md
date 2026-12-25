보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `media/explainer/script-v2.md`, `media/explainer/subtitles-v2.srt`, `media/explainer/README.md` | 12/10 녹화에서 현재 M1을 재생한다. 이전 VM과 현재 루프백의 비교 결과를 바로잡았다. |
| `media/explainer/scenes-v2/mesh-term-0.html`, `mesh-term-1.html`, `mesh-term-2.html`, `mesh-term-3.html`, `mesh-compare.html` | 시드 42, run_id m1로 실행한 출력과 노드별 비교를 표시한다. |
| `media/explainer/src21/runs/kmesh-vm-20261203/README-pre-q470.md`, `handoff/memory-split/README-pre-q470.md` | 두 실행 기록의 기준을 표시한다. 작업 트리 밖의 원본 JSON 옆에도 같은 안내문을 배치했다. |
| `handoff/memory-split/demo-runbook.md` | 현재 실행을 검증한 뒤 녹화 서버에 넘기는 명령을 추가했다. |
| `docs/demo-api.md`, `mesh/DESIGN.md` | LIVE와 X1 예시의 전체 루트를 생략하고 M1 스키마 예시의 private-A 레코드 수를 9건으로 맞췄다. |
| `gateway/tests/test_doc_roots_are_pinned.py`, `security/properties.md` | LIVE-P270 한 건으로 문서 핀과 M1 재현성을 검증한다. 미등록 해시를 파일·줄 번호와 함께 보고한다. 공식·메시 핀은 기존 기준 파일에서 읽는다. |
| `handoff/q488-report.md` | 감사 값과 녹화 구간을 대조한 결과를 기록한다. |

기준은 r22 묶음 2 병합 이후 `integration/r21`의 `716bcf87af874d5d11192bd011215510dfc3f6b6`이다. q476, q479, q486, q487 병합을 확인했다. 작업 브랜치는 `q488-stale-audit-roots-sync`다.

`media/explainer/`와 `m1-run-real.json`은 기준 커밋의 추적 파일에 없었다. 대조에는 `/workspace/kakao-gateway`의 원본을 사용했고, 수정한 영상 텍스트는 새 작업 트리에 넣었다. 기존 영상·PNG·실행 출력은 원본 위치에 보존했다. 녹화에는 이 브랜치의 대본·자막·HTML과 새 M1 출력을 사용한다. 기존 v2 생성 도구와 캡처 입력은 이전 실행을 참조하므로 그대로 다시 조립하면 옛 화면이 들어간다.

## 감사 루트와 레코드 수

표의 M1 묶음은 노드별 루트 접두사와 레코드 수를 뜻한다. M1 네 값은 `mesh/fixtures/m1-state.sample.json`과 현재 실행 두 건에서 확인했다.

| 위치 | 옛 값 | 지금 값 | 조치 |
| --- | --- | --- | --- |
| 18단계 VM·루프백 기록, gateway | `91cb169e…` / 30 | `38b467e1…` / 30 | 옛 값 |
| 18단계 VM·루프백 기록, shared | `8ac8b937…` / 7 | `b9f0cec9…` / 7 | 옛 값 |
| 18단계 VM·루프백 기록, private-B | `0c749ace…` / 7 | `2e6bdeba…` / 7 | 옛 값 |
| 18단계 VM·루프백 기록, private-A | `084e23a8…` / 9 | `084e23a8…` / 9 | 유효 |
| `media/explainer/script-v2.md`의 M1 근거 및 `subtitles-v2.srt` 34~36 | 18단계 VM 값과 루프백 값이 모두 같다고 설명 | 현재 루트로 두 번 실행한 결과가 일치한다. 옛 VM과는 private-A만 일치한다. | 옛 값과 설명을 수정했다. |
| `media/explainer/scenes-v2/mesh-term-{1,2,3}.html`, `mesh-compare.html` | 위의 18단계 VM·루프백 값 | 위의 현재 M1 값 | 옛 값과 실행 명령을 교체했다. `mesh-term-0.html`의 시작 명령도 맞췄다. |
| `media/explainer/scenes-v2/d10-mesh.html` 및 `script-v2.md` 노드 건수 | private-A 9, gateway 30, shared 7, private-B 7 | 9, 30, 7, 7 | 유효 |
| `media/explainer/work/mesh-demo.stdout`, `mesh-verify.out` | 위의 18단계 루프백 값 | 위의 현재 M1 값 | 옛 실행 출력으로 보존했다. |
| `media/explainer/work/mesh-demo/mesh-run.json`, `mesh-demo-rec/mesh-run.json` | 위의 18단계 루프백 값 | 위의 현재 M1 값 | 옛 실행 출력으로 보존했다. |
| `media/explainer/src21/runs/kmesh-vm-20261203/mesh-run.json` 및 `conductor-result.json` | 위의 18단계 VM 값 | 위의 현재 M1 값 | 옛 VM 기록에 안내문을 붙였다. |
| `handoff/memory-split/m1-run-real.json`, gateway | `43a953d3…` / 19 | `38b467e1…` / 30 | 옛 11단계 기록에 안내문을 붙였다. |
| 같은 파일, shared | `e15b21da…` / 5 | `b9f0cec9…` / 7 | 옛 값 |
| 같은 파일, private-B | `00000000…` / 0 | `2e6bdeba…` / 7 | 옛 값 |
| 같은 파일, private-A | `084e23a8…` / 9 | `084e23a8…` / 9 | 유효 |
| `handoff/memory-split/a1-recording-script.md` 및 `demo-runbook.md`의 참조 픽스처 | 현재 M1 네 루트와 9, 30, 7, 7 | 동일 | 유효. 런북에 최신 실행 절차를 추가했다. |
| `mesh/DESIGN.md` 상태 JSON의 private-A | 루트 생략 / 5 | `084e23a8…` / 9 | 레코드 수와 완전한 루트를 현재 픽스처에 맞췄다. |
| `media/explainer/script.md`, `script-v2.md` 07, `scenes/term-{1,2,3}.html`, `scenes*/d08-audit.html`, `scenes-v2/term-replay-{1,2}.html` | S1 `27183bff…`, S2 `5a57d162…`, S3 `3f48bae7…` | 동일 | 유효. `subtitles.srt`에는 루트 문자열이 없다. |
| `README.md`, `docs/README.md`, `docs/demo-api.md`의 공식 시나리오, `proposal/02_impl_status.md`, `proposal/03_scenario_matrix.md` | 공식 v3 핀 참조 또는 `27183bff…`, `5a57d162…`, `3f48bae7…` | 동일 | 유효 |
| `docs/demo-api.md` S3 LIVE 결제 견적 | `d233a245…` | 실행별로 달라지는 값 | 예시의 전체 값을 생략했다. 공식 S3 루트는 v3 핀을 유지한다. |
| `docs/demo-api.md` X1의 `audit_root`, `flow_audit_root` | `2e4e238e…` | `2e4e238e…` | X1 재실행으로 확인했다. 지정 핀 집합 밖의 값이므로 예시에는 전체 값을 생략했다. |
| `qa/repro-report-2026-12-01-v3.md`, `qa/video-storyboard.md` | `27183bff…`, `5a57d162…`, `3f48bae7…` | 동일 | 유효. 자동·보류 단계 수는 7·1, 2·0, 1·2다. |
| `qa/repro-report-2026-12-01.md`의 초기 기록 | S1 `fb64cc66…`, S2 `c976a498…`, S3 `879f9c40…` | `27183bff…`, `5a57d162…`, `3f48bae7…` | 옛 값. 당시 QA 기록을 보존했다. |
| `qa/repro-report-2026-12-01-v2.md` | S1 `b46a6c4b…`, S2 `35ee89fb…`, S3 `d34bd4f0…` | `27183bff…`, `5a57d162…`, `3f48bae7…` | 옛 값. 당시 QA 기록을 보존했다. |
| `media/explainer/README.md`, `mesh/README.md`, 그 밖의 조사 대상 | 참고 경로와 루트 계산 설명 | 해당 없음 | 대조할 리터럴 루트나 노드별 레코드 수가 없다. |

지도용 `web/mesh/fixtures/m*-state.json`은 각 파일의 `nodes[].audit_root`를 해당 상태의 핀으로 사용했다. 12/10의 18단계 실행 기준은 `mesh/fixtures/m1-state.sample.json`이다.

## 재녹화 대상

시각은 기존 `gateway-explainer-v2.mp4` 기준이다. 조립 목록에서 장면 경계를 확인하고 영상 프레임에서 루트를 읽었다.

| 위치 | 옛 값 | 지금 값 | 조치 |
| --- | --- | --- | --- |
| 09 메모리 지도 18단계, 02:15.18–02:49.67 | 노드 카드의 `91cb169e…`, `8ac8b937…`, `0c749ace…`를 02:25와 02:38에서 확인했다. | 현재 M1 루트 4개 | 재녹화. 새 `mesh-run.json`과 현재 실행 출처를 사용한다. |
| 10 두 컴퓨터 나란히 보기, 02:49.67–03:06.58 | 같은 옛 노드 카드와 VM 기록 라벨을 02:51, 02:59, 03:05에서 확인했다. | 현재 M1 루트 4개 | 재녹화. 나란히 보기에서도 같은 상태 파일을 사용한다. |
| 11 루프백 재실행과 VM 감사 루트 비교, 03:06.58–03:24.79 | 03:08.58 이후 터미널 `mesh-term-1`·`mesh-term-3`과 03:18.19 이후 `mesh-compare`에 옛 루트 3개가 나온다. 음성·번인 자막도 VM과 일치한다고 말한다. | 현재 M1 루트, 현재 실행 두 건의 일치, 이전 VM과는 private-A만 일치 | 재녹화. 터미널 시작 화면과 결과, 비교표, 음성과 자막을 함께 교체한다. |

`mesh-term-2.html`은 옛 값이 있었으나 기존 v2 조립 목록에는 들어 있지 않다. 08번 구성도에 나온 노드 수는 현재와 같다. 장면 08의 마지막 연결 문장은 새 재생 출처에 맞춰 대본과 자막을 수정했다.

## 검증

- M1을 시드 42와 run_id m1로 서로 다른 임시 디렉터리에서 두 번 실행했다. 두 `mesh-run.json`은 서로 및 18단계 기준 픽스처와 바이트까지 일치했다. `mesh.verify_audit`는 연결 14개와 오류 0건을 반환했다.
- `scripts/ci_audit_roots.py`는 공식 핀 3/3 일치를 반환했다.
- 지정 가상환경의 `pytest -q -n 4`로 새 시험과 문서 속성 ID 시험, M1 시험, 규칙 레지스트리 시험을 실행해 122건이 통과했다.
- `scripts/ci_gate.sh --only pytest`에서 1465건 통과, 1건 건너뜀, 29건 기대 실패를 확인했다.
- 변이 검사는 필요 없다. 변경은 문서·장면 텍스트·시험에 한정되고 `gateway/gateway` 제품 코드는 그대로다.

변경 커밋은 `df684e05893de095742e55bc0075ad828f023ac7`이다. 이 SHA를 보고서에 남기는 후속 커밋에는 보고서 한 줄만 들어간다.
