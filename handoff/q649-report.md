보안 감사 대상

- `gateway/tests/test_freeze_dates_weekdays.py`에서 날짜·요일 추출 범위와 결정 시각 검증을 확인한다.
- `security/properties.md`에서 LIVE-P508 정의와 시험 연결을 확인한다.
- `handoff/q649-report.md`에서 수정 줄, 시험 결과, 커밋을 확인한다.

기준 `wt-r21` HEAD와 작업 시작 시 `integration/r21`은 `f10a87364a1d8675483d64fc48c9004e0a211f36`이다.

작업 브랜치는 `q649-freeze-dates-weekdays-test`이며 동결일은 2026-12-09 수요일이다.

## 문서 확인

| 파일 | 날짜·요일 쌍 | 날짜와 자정 표기 | 수정 줄 |
| --- | ---: | ---: | --- |
| `handoff/freeze-timeline-1204-1209.md` | 8 | 20 | 없음 |
| `handoff/decision-packet-1206-1207.md` | 0 | 4 | 없음 |
| `handoff/freeze-checklist-1209.md` | 0 | 3 | 없음 |

`handoff/memory-split/freeze-checklist-1209*.md`에 해당하는 파일은 없었다. 시험은 기본 문서 세 곳에 일치하는 메모리 분할 점검표가 생기면 포함한다. 요일 쌍의 합계 하한은 8개다. 결정 시각의 날짜와 시각은 12/7 24:00으로 고정한다. 시간대가 명시되면 KST와 Asia/Seoul을 허용하고, 시간대가 생략된 기존 표기도 검사한다.

## 실행 결과

| 검사 | 종료 코드 | 결과 |
| --- | ---: | --- |
| 새 일정 시험, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_nodes_exist.py`를 지정된 Python으로 `-q -n 4` 실행 | 0 | 120개 통과 |
| 대표 표기 세 종류의 정규식·달력 대조 | 0 | `12/6(일)`, `2026-12-09(수)`, `12월 7일 월요일` 모두 일치 |
| 일정표 117행의 요일 선택 한 건을 `12/6(일)`에서 `12/6(월)`로 임시 변경 후 요일 시험 실행 | 1 | 117행에 일요일이 필요하다는 진단을 출력했다. |
| 결정 입력 87행을 `12/7 24:00`에서 `12/7 00:00`으로 임시 변경 후 시각 시험 실행 | 1 | 87행에 12/7 24:00 KST가 필요하다는 진단을 출력했다. |
| 임시 변경 복원 후 `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` 실행 | 0 | 1526개 통과, 실패 0개, 건너뜀 1개, 예상 실패 29개, 오류 0개 |
| 기준 커밋 대비 `git diff --check f10a873` | 0 | 공백 오류 없음 |

첫 실행에서는 시각 뒤의 M9를 시간대로 읽었다. 시간대 추출식을 좁힌 뒤 대상 시험과 전체 pytest 게이트가 통과했다. 제품 코드 변경이 없어 `mutlock2.sh` 변이 검사는 필요하지 않았다.

## 커밋

- 보고서 초안은 `318a4d89db3ad18c477b2ba08e97119b5ec51e1c`이다.
- 시험과 LIVE-P508 정의는 `873d55019a4ce471fd8dbb37c44df8235c288a21`에 있다.
- 시간대 추출식 수정은 `79248f639d956b7504f258fed51b6da54b83a2e3`에 있다.
- 실행 결과를 기록한 보고서 커밋은 `5160749b8f7a135a9242da607c7673fd32185f24`이다.
