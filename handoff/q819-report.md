보안 감사 대상

| 변경 파일 | 감사 범위 |
| --- | --- |
| `scripts/ui_theme_check.py` | CSS 판정과 로컬 브라우저 측정 |
| `gateway/tests/test_ui_theme_check.py`, `security/properties.md` | LIVE-P666 검출과 재현성 |
| `handoff/ui-theme-report.md`, `handoff/ux-refs/after/q819-*.png` | 화면별 재현과 측정 증거 |
| `handoff/q819-report.md` | 기준과 검증 기록 |

`integration/r21` 시작 SHA는 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. 착수 시 `wt-r21` HEAD는 `9077bc51bd90f1e4e8e4d474680650bb76637d33`이다.

## 검토 기록

- `~/.claude/skills/ui-ux-pro-max/SKILL.md`, 공통 규격, 통합 설계 메모, 레퍼런스 이미지와 대본의 13개 문제를 검토했다. `ui_a11y_check.py`는 시작 기준에 없어서 `wt-r21`의 사본을 읽었다.
- 새 시험 3건, 속성 ID 문서 시험 2종, 실제 빌더 광장 통합 시험, 데모 번들 시험을 통과했다. `gateway/tests/test_demo_bundle.py::test_m1_recording_roots_repeat`는 기존 M1 기록과 노드별 루트를 비교했다. `scripts/ci_audit_roots.py`는 q94의 S1~S3 루트 3개와 모두 일치했다.
- 하네스 감사의 실제 실행은 노드 5개, 교차 연결 17개, 55행을 보였다. 기존 공용 게시 연출 결함은 `gateway/tests/test_recording_script_v3.py::test_live_p649_syncplaza_publish_input`에서 재현됐다. `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_recording_script_v3.py::test_live_p649_syncplaza_publish_input -q -n 4`는 기존 `xfail(strict=True)` 한 건을 보고했다. 이 시험의 사유는 `syncPlaza`가 `PlazaGame.update`에 `decision`과 `op`가 들어 있는 단계를 넘기지 않아 공용 게시 연출이 비는 것이다.
- 제품 코드 `gateway/gateway` 변경이 없어 변이 검사가 필요하지 않다.
- 첫 전체 pytest는 1793 통과, 1 실패, 1 건너뜀, 35 예상 실패였다. 실패 노드 `gateway/tests/test_builder_mcp_smoke.py::test_live_p620_smoke_repeat[True]`는 별도 실행에서 통과했다. 최초 실행에서 스모크 명령은 `{"ok": false, "checks": []}`와 종료 코드 1을 반환했다.

- 전체 pytest 재실행 로그는 `OVERALL: PASS`였다. 1794 통과, 1 건너뜀, 35 예상 실패를 기록했다.
- 최종 `python -m pytest gateway/tests/test_ui_theme_check.py -q`는 3건을 통과했다. 정적 점검 두 실행은 종료 코드 1과 동일한 출력 바이트를 냈다. 잘못된 옵션은 2였다. Chromium 159.0.8154.6에서 두 폭과 두 테마의 28장 및 대표 7장의 PNG 형식과 크기를 확인했다.

## 산출물 커밋

- `20f550227e0ac0a989a99eef4756000d137f995b` q819 점검 보고서 초안을 기록한다
- `3836f8e366a9eb05ee147a626dd2245a0e8b6860` q819 정적 CSS 색과 테마 변수 점검을 추가한다
- `9a218d12fe9827b0a1743acca77c9a1a3423e8fe` q819 Chromium 화면 밝기와 대비를 측정한다
- `fc82230ad15aaccb3a11ff77bee508a37af5372e` q819 LIVE-P666과 검출 및 재현 시험을 연결한다
- `8a6fb7d9214df4f9519f6adacc91d79cfe403b71` q819 SVG와 변수 기반 rgb의 오탐을 줄인다
- `7f16b200870beffd81fe45a846ebe912305644ab` q819 감사 표가 준비된 뒤 앵커에 화면을 맞춘다
- `e0774614680f70b0208c8dce8771562eeca428e9` q819 일곱 화면의 다크와 라이트 캡처를 기록한다
- `0fde7bf0e376a7f539a422532d29d34eef69c8cb` q819 화면별 위반과 재현 결과를 기록한다
- `e332a9d65fd0e263bc6235b5f5289e6a5c3b2a3d` q819 모바일 감사 캡처에서 메뉴 아래에 검증 결과를 놓는다
- `aaf1b94a0be4288af0d27f7f9a56560754cbb4c6` q819 기준과 통합 검증 기록을 남긴다
- `7bf2f8d3a400589b0757884043e77b9033b93f96` q819 모바일 감사 측정과 비교용 대표 캡처를 기록한다
