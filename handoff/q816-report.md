보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| handoff/ui-overhaul-summary.md | 비교 자산, 실행 명령, 이전 문제 13건의 확인 근거 |
| gateway/tests/test_ui_overhaul_summary.py | 경로, 비교 쌍, 키 형태, 감사 루트 재현성 |
| security/properties.md | LIVE-P663 정의와 시험 노드 |
| handoff/q816-report.md | 기준 SHA와 재현 결과 |

시작 기준 integration/r21은 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. 시작 시 wt-r21 HEAD는 `9077bc51bd90f1e4e8e4d474680650bb76637d33`이다. 변이 검사는 제품 코드 변경이 없어 필요하지 않다.

동결일은 2026-12-09다. 기준 커밋에 `f10a873`이 포함된다. 작업 브랜치는 `q816-ui-overhaul-summary-doc`이다. 추가 속성 ID는 (속성 ID 없음)이다. 명시 과제의 LIVE-P663을 정의했다.

## 자료와 확인 방법

- `wt-r21`의 통합 설계 메모와 접근성 보고서, 공용 핸드오프의 `/workspace/kakao-gateway/handoff/ui-overhaul-spec.md`, 작업 사본의 비교 목록·명세와 q785~q803의 보고서 요약을 읽었다. q787 보고서는 시작 트리와 `wt-r21`, 공용 핸드오프에서 찾지 못했다. 문제 13건의 순서는 시연 대본 v3의 목록을 사용했다.
- Chromium에서 실제 하네스 서버를 열고 비서를 연결한 뒤 실행과 확인으로 완료했다. 문제 1~8은 초기·완료 화면의 단계 목록 크기, 판정 배지, 사유, 노드 루트, 공용 카드, 안내 띠, 감사 표를 읽어 확인했다. 3단계 대기에서 주인 A의 서명 안내를 확인했다. 다른 주인의 확인 시도는 `not_your_confirmation`으로 거부됐고 현재 행은 3단계에 머물렀다. 16단계에는 서버 라벨의 주인 식별자가 남는다. 감사 표는 55행 중 5행에 단계 번호를 표시한다. 나머지 행에 단계 대응과 교차 연결 순서를 표시하는 일이 남았다.
- 문제 9~11은 `web/mesh/tests/test_mesh_overhaul.py`로 실제 지도 렌더러에 M9·M4 상태를 입력해서 확인했다. Chromium에서 실제 지도 서버의 `?view=trio&step=18`, M4의 `?step=4`와 `?step=5`를 열어 승인 이름, 0 해시 자리표시자 부재, 철회 설명, 공용 항목 표시와 제거를 함께 확인했다.
- 문제 12~13은 Chromium과 루프백 채팅 서버에서 확인했다. 실제 사유 모듈이 로드된 카드에는 금액과 받는 곳이 상세 영역 밖에 떴다. 상태 경로는 404 한 번을 반환했다. 이후 요청은 멈췄고 상태 안내가 표시됐다. 독립 채팅 서버의 광장 탐색은 비활성으로 표시됐다.
- 실제 빌더의 데모·MCP 표면은 `deploy/tests/test_plaza_e2e.py`로 확인했다. 데모에서 광장 화면·정적 파일·실행 API가 응답했다. MCP 표면의 광장 경로는 404였다. 시험이 기존 S1~S3 핀과도 대조했다.
- 시드 42 API 재현은 실제 `handle`과 `RunStore`의 연결·실행·확인·내보내기 경로를 두 번 실행했다. 내보내기 바이트와 5개 노드의 전체 감사 루트가 일치했다. CLI와 Chromium에서 19단계, 55행, 교차 연결 17개, 체인 검증 `ok`를 확인했다. 단계 15·17·18·19의 판정은 순서대로 `missing_owner_signature`, `no_write_down`, `no_write_down`, `not_owner`다.
- `python scripts/ui_compare.py --check`에서 원본 9쌍을 찾았다. 새 시험은 PNG의 이름·순서·제목·좌우 원본 표기를 명세와 대조한다. 광장 영상은 18.7초이며 `ffmpeg -v error -i media/ui-compare/plaza-game-demo/plaza-game-polish.mp4 -f null -`로 디코딩했다.
- 실제 모델 요청은 실행하지 않았다. `env -u OMNIROUTE_API_KEY -u GATEWAY_LLM_BASE_URL -u GATEWAY_LLM_MODEL bash scripts/plaza_live_rehearsal.sh --real`은 설정이 없는 경우의 건너뜀 안내를 표시했다.

## 결함 재현

| 현상 | 재현 명령과 결과 |
| --- | --- |
| 세 주인을 연결한 뒤 탭 이동으로 실행 버튼에 도달하지 못한다. | `/home/box/gate-venv-t/bin/python scripts/harness_browser_smoke.py --keyboard`는 `실행: 탭 탐색에서 조작 대상을 찾지 못했다`와 코드 1을 반환했다. 새 시험에서 이 메시지만 발생 예외 유형으로 좁혀 `xfail(strict=True)`를 표시했다. 같은 명령에서 `--keyboard`를 빼면 감사까지 완료된다. |
| 아바타 광장에서 19단계의 철회 요청자 소속을 공개 감사 행으로 표시할 수 없다. | `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_polish.py -q -n 4 -rx`에서 기존 요청자 시험이 예상 실패를 보고했다. 공개 행의 주체는 게이트웨이다. 실제 하네스를 `/plaza/?freeze=9999`로 열고 완료하면 게시 4건과 19단계의 게시판 거부 문구를 확인할 수 있다. |

q802에서 기록한 게시 건수 결함은 현재 고정 틱 완료 화면에서 재현되지 않았다. 위젯이 기존 공개 자료와 감사 경로를 조회해 4건을 표시했다. 접근성 보고서의 제목 계층, 세션 버튼 오타, 목록 접근성 이름은 이전 측정의 한계로 요약에 적었다.

## 검증과 커밋

- 새 시험의 단독 명령 `python -m pytest gateway/tests/test_ui_overhaul_summary.py -q`는 종료 코드 0, 9건 통과와 엄격한 예상 실패 1건이다.
- 문서·설계 속성 참조, 속성 표 형식, 시험 노드, 보고서 형식 검사를 새 시험과 함께 실행해 통과했다.
- M1 18단계 루트 재현과 감사 요청 핀 시험이 통과했다. `scripts/ci_gate.sh --only roots`는 S1 `27183bff058e6df3`, S2 `5a57d162134cb289`, S3 `3f48bae765900949`와 M9의 핀 일치를 확인했다. 기존 기대값 파일의 변경은 없다.
- 첫 전체 pytest 게이트는 초안의 속성 언급을 읽었을 때 정의 커밋이 아직 없어 보고서 검사 1건이 실패했다. 두 번째 실행은 게이트가 `gateway`에서 수집할 때 새 시험의 최상위 `mesh` 모듈을 찾지 못했다. 시험 단위로 저장소 루트를 모듈 경로에 추가했고, `gateway`에서 새 시험과 문서 검사를 다시 통과했다.
- 수정 뒤 `GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest`가 통과했다. 1800건 통과, 1건 건너뜀, 36건 예상 실패다. 게이트 시작 뒤에 적용한 키 검출 진단 문구 변경은 새 시험과 문서 검사를 다시 실행해 확인했다. 임시 문서의 합성 문자열로 검출 값이 진단에 표시되지 않는 점도 확인했다.
- 초안은 `78e78830d736db1549f1c5af1b13a75c4772cc00`이다. 시험의 최종 변경은 `0d1952cbef4c733491fd970b1594ce81ba3c90b4`에, 속성 정의는 `a26a943566437eb2f8bed6df688b0cb5ce111dea`에, 요약의 최종 변경은 `b4458a34ceb61fc471fec6377c92ce4eddf4d3c0`에 있다.
- 통합 검증 보고서 본문은 `a81c465bef09407221997539851910f7f38e7efd`, 지도·감사 핀 기록은 `72ae6daec5e822537a1822c5277c869cff039311`에 있다.
- 전체 검증 결과를 포함한 보고서 커밋은 `5f33a0abf8f39a191ec0a821a7f270eaec6a164f`이다.
