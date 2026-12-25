보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `handoff/q513-report.md` | 지정 문서의 감사 루트와 노드 레코드 수를 현재 핀과 대조한 결과다. 루트 문자는 이미 핀과 같아 다른 텍스트는 고치지 않았다. 재녹화 대상은 아래 표다. |

기준은 작업 시작 때 `integration/r21`의 `ad92f5a80781da73b04e2deac4e961f146a32e7e`다. 작업 브랜치는 `q513-video-doc-roots-final`이다. push하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험을 추가하지 않아 `security/properties.md`는 기준 커밋 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값도 기준 커밋 그대로다.

## 대조 범위와 결과

기준 값은 `mesh/fixtures/m1-state.sample.json`의 노드 `audit_root`·`records`, `web/mesh/fixtures/m*-state.json`의 같은 필드, `scripts/scenario_roots.json`, `scripts/ci_audit_roots.py`의 `EXPECTED`다.

지정 파일에서 `sha256:` 64자리, `sha256:` 뒤 8자리 이상과 끝자리를 적은 축약, 감사 문맥의 8자리 이상 루트 표기 59곳을 핀과 맞췄다. 모두 현재 핀이다.

| 위치 | 적힌 값 | 판정 |
| --- | --- | --- |
| `media/explainer/script-v2.md` M1 | gateway `38b467e1`, private-A `084e23a8`, private-B `2e6bdeba`, shared `b9f0cec9`. 레코드 9 / 30 / 7 / 7 | `m1-state.sample.json`과 같다 |
| `media/explainer/script-v2.md` S1~S3 | `27183bff`, `5a57d162`, `3f48bae7` | `EXPECTED`와 같다 |
| `media/explainer/scenes-v2/mesh-term-{1,2,3}.html`, `mesh-compare.html` | M1 전체 루트와 레코드 9 / 30 / 7 / 7. private-A만 이전 VM과 같다 | 샘플 픽스처와 같다 |
| `mesh/DESIGN.md` private-A 예시 | `sha256:084e23a8e2c75c2e9a8ad8211b8f7a1bb3df3de17e63bd5e2a7cc18a8aeff088`, records 9 | 샘플 픽스처와 같다 |
| `handoff/memory-split/rehearsal-m3-m8.md` | M3 `d3f2c495` `11658266` `f4a036ab` `dd0b5f89` `aa9305a1` `d951ffe0` `9495e882` `48fe08db`. M5 `51e6853b` `ac1279b9` `ffc3749c` `9b524dd0`. M7 `c6609199` `079ad407` `00000000` `26ef323b`. M8 `86360f57` `36e02b94` `392f4a90` `00000000` `a9397fff` | `scenario_roots.json`과 같다 |
| `handoff/memory-split/recording-order-r22.md` B3 | `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0` | B3와 B3-x402 핀과 같다 |
| `proposal/02_impl_status.md`, `proposal/03_scenario_matrix.md` | S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` (7/1), S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` (2/0), S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` (1/2) | `EXPECTED`와 같다 |
| `media/explainer/subtitles-v2.srt`, `media/explainer/README.md`, `media/explainer/scenes-v2/mesh-term-0.html`, `handoff/memory-split/demo-runbook.md`, `proposal/00_toc.md`, `proposal/01_problem.md`, `README.md`, `mesh/README.md` | 루트 리터럴 없음 | 대조할 루트 문자 없음 |

18단계 문서가 가리키는 기준 파일은 `mesh/fixtures/m1-state.sample.json`이다.

## 재녹화 대상

영상과 PNG는 수정하지 않았다. 화면은 저장소 밖 `/workspace/kakao-gateway/media/explainer/`의 `gateway-explainer-v2.mp4`와 `scenes-v2/*.png`다. 시각은 대본의 장면 경계다.

| 위치 | 화면에 남은 값 | 지금 값 | 조치 |
| --- | --- | --- | --- |
| 09 메모리 지도, 02:15.18–02:49.67 | 02:25 단계 4와 02:38 단계 11의 노드 카드가 gateway `91cb169e`, shared `8ac8b937`, private-B `0c749ace`다. private-A `084e23a8`과 레코드 9 / 30 / 7 / 7은 현재와 같다. 배너는 VM 기록 재생이다. | gateway `38b467e1`, shared `b9f0cec9`, private-B `2e6bdeba`, private-A `084e23a8` | 재녹화. 현재 `mesh-run.json`을 지도에 띄운다. |
| 10 나란히 보기, 02:49.67–03:06.58 | 02:51 단계 18과 02:59 단계 13에 같은 옛 접두 세 개가 있다. | 현재 M1 루트 4개 | 재녹화. 같은 현재 상태 파일을 쓴다. |
| 11 루프백 비교, 03:06.58–03:24.79 | 03:18 터미널에 옛 gateway·shared·private-B 전체 루트가 있고, 번인 자막은 네 노드가 VM 기록과 같다고 말한다. | 현재 M1 루트. 이전 VM과는 private-A만 같다 | 재녹화. 터미널, 비교표, 음성과 자막을 현재 HTML·대본으로 다시 만든다. |
| `scenes-v2/mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`, `mesh-compare.png` | 위와 같은 옛 루트. 비교표는 네 노드가 모두 VM과 같다고 표시한다. | 저장소의 HTML은 현재 M1 루트와 레코드 수다. private-A만 같음으로 표시한다. | 재녹화용으로 PNG를 다시 만든다. 이번 커밋은 PNG를 바꾸지 않는다. |

장면 07(01:50)의 S1~S3 전체 루트와 `scenes-v2/term-replay-1.png`, `term-replay-2.png`, `d08-audit.png`의 S3 접두 `3f48bae7…579cc0`은 공식 핀과 같다. 장면 08의 `d10-mesh.png`는 감사 루트 문자가 없고 레코드 수는 9 / 30 / 7 / 7이다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_doc_roots_are_pinned.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 115건 통과다. LIVE-P270 1건이 문서 핀과 시드 42 M1 재실행 두 건을 확인한다. 속성 ID 정의 91건, 설계 문서 참조 23건이 포함된다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q513-ci scripts/ci_gate.sh --only pytest`는 1476건 통과, 1건 건너뜀, 29건 기대 실패, 31.96초, OVERALL PASS다.
- 변이 검사는 필요 없다. `gateway/gateway` 제품 코드 변경이 없어 `handoff/hr/mutlock2.sh`를 실행하지 않았다.

변경 커밋은 `1793a9fe32014500d4d0a303e0a45f60a4588bd9`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
