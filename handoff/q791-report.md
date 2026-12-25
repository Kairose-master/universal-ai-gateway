보안 감사 대상

- `scripts/ui_compare.py`의 입력 경로 검증, 예정 항목 처리, 종료 코드, PNG 재현성을 검토한다.
- `media/ui-compare/pairs.json`, `media/ui-compare/README.md`, 합성 PNG의 좌우 순서와 출처를 검토한다.
- `gateway/tests/test_ui_compare.py`와 `security/properties.md`의 LIVE-P638 연결을 검토한다.
- `handoff/q791-report.md`에 기준과 검증 결과를 기록한다.

동결일은 2026-12-09다. 기준 `integration/r21`은 `344f705a07cebe9f242cffe7235921fc64ec7d4f`이며 `f10a873`을 포함한다. 작업 시작 시 `wt-r21`의 HEAD는 `0f62ad153d306029c4f8a5cb92949ba8cf0677ca`다. 기존 `wt-q791`을 기준까지 빠른 병합으로 갱신했다.

흰 배경과 어두운 글자로 제목과 파일 이름을 표시했다. 두 캡처 중 작은 높이에 맞추고 각 캡처의 가로세로 비율을 유지했다. 이 환경에서는 Pillow 13.0.0과 시스템 Noto Sans CJK KR 글꼴을 사용했다. 기본 입력은 작업 사본에서 경로를 먼저 찾고, 공유 `handoff/ux-refs`에만 있는 캡처는 작업 사본의 상위 폴더에서 찾는다.

| 번호 | 입력 화면 | 실행 결과 |
| --- | --- | --- |
| 01 | `omp-tui-run.png` ↔ `q741-waiting-1440.png` | PNG 2362×781 생성 |
| 02 | `readme-advisor-poster.png` ↔ `q741-complete-dark-1440.png` | PNG 2541×1036 생성 |
| 03 | `assistant-ui-chatgpt-clone-light.png` ↔ `chat-W2-1440.png` | PNG 2952×1036 생성 |
| 04 | `openai-canvas-hero.png` ↔ `chat-W2-1440.png` | PNG 3112×1036 생성 |
| 05 | q785 채팅 캡처 | `--list`에 예정으로 표시, `--check`와 합성에서 건너뜀 |
| 06 | q786 채팅 캡처 | `--list`에 예정으로 표시, `--check`와 합성에서 건너뜀 |
| 07 | q787 채팅 캡처 | `--list`에 예정으로 표시, `--check`와 합성에서 건너뜀 |

| 검증 | 실행 결과 |
| --- | --- |
| `scripts/ui_compare.py --list --check` | 7쌍을 순서대로 표시했다. 4쌍 경로 확인, 3쌍 예정, 종료 코드 0 |
| `scripts/ui_compare.py --out <임시 폴더>` 재실행 | `diff -qr --exclude=pairs.json`으로 PNG 4장과 목차의 바이트 일치를 확인했다. 네 장의 좌우 배치와 라벨도 확인했다. |
| `python -m pytest gateway/tests/test_ui_compare.py -q` | 3건 통과 |
| 새 시험, 속성 문서 시험 2개, M1 루트 재실행, 공식 S1~S3 루트, 규칙 레지스트리 시험 | 지정 가상환경에서 `-q -n 4`로 128건 통과 |
| `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged` | 지정 가상환경에서 1건 통과. M1 18단계와 공식 S1~S3 핀을 대조했다. |
| `scripts/ci_gate.sh --only pytest` 1차 | 1715건 통과, 1건 실패, 1건 건너뜀, 34건 예상 실패. 기존 `test_live_p554_json_repeat`의 두 번째 실행에서 루프백 포트 판정이 달라졌다. |
| `scripts/ci_gate.sh --only pytest` 2차 | 1715건 통과, 1건 실패, 1건 건너뜀, 34건 예상 실패. 기존 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`에서 주소 사용 중 오류와 30초 시간 초과가 발생했다. |
| 시작 기준 커밋의 `scripts/ci_gate.sh --only pytest` | 1689건 통과, 3건 실패, 22건 건너뜀, 34건 예상 실패. 같은 두 시험과 `test_live_p554_json_items`가 실패했다. |
| 작업 사본에서 전체 게이트의 두 실패 시험만 재실행 | 지정 가상환경에서 `-q -n 4`로 2건 통과 |
| 변이 검사 | 제품 코드 `gateway/gateway` 변경이 없어 필요하지 않다. |

전체 게이트에서 실패한 기존 시험과 해당 구현은 시작 기준 커밋과 동일하다. M1과 공식 S1~S3 핀, 기존 시험 기대값은 시작 기준과 동일하다.

| 커밋 | SHA |
| --- | --- |
| 보고서 초안 | `0c9f4d8f4ecd8d71ead60d64d142d6f7a2371974` |
| 합성 도구 | `a81554d952db69a3645228ab3d8267fc2a701e26` |
| 기본 비교 쌍, 목차, PNG | `7fe433bd4776e4188d83f046d452f1222eb519c4` |
| 시험과 LIVE-P638 | `046d03997d0517bc1dc22e647fcb747291dae0e9` |
