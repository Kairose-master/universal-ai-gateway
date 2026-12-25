보안 감사 대상

- `gateway/tests/test_properties_table_format.py`의 LIVE-P474 시험은 LIVE 표 행의 세 열, 숫자형 ID, ID 중복, 시험 열의 백틱 경로, 줄 끝 공백을 검사한다. 형식이 어긋난 행은 문서 줄 번호와 함께 표시한다.
- `security/properties.md`에 LIVE-P474를 등록했다. 기존 LIVE-P01b, LIVE-P02b, LIVE-P04-lite, LIVE-P11c는 문서 참조를 유지하기 위해 같은 절의 본문 정의로 옮겼다. 기존 주장과 시험 경로를 보존했다. 네 정의의 경로는 표를 읽는 LIVE-P460 시험의 검사 범위에서 빠진다.
- `handoff/q557-report.md`에 기준 SHA와 검증 결과를 기록했다.

작업 시작 시점의 `wt-r21` HEAD와 작업 사본의 기준 커밋은 모두 `c14071c36472516f55444cd0cb4721004f4c8114`다. 작업 브랜치는 `q557-properties-table-format-test`다.

- 새 형식 시험, 시험 경로 확인, 운영·설계 문서의 속성 ID 참조 시험 119건이 통과했다.
- 임시 문서로 여분 열, 접미사가 붙은 ID, 백틱 누락, 끝 공백, 중복 ID, 양끝 구분자 누락을 각각 확인했다. 일곱 사례가 모두 검출됐다.
- `scripts/ci_gate.sh --only pytest`는 1488건 통과, 1건 건너뜀으로 완료됐다.
- 제품 코드 변경이 없어 변이 검사 대상이 없다. 작업 변경은 문서와 표 형식 시험에 한정했다.

작업 커밋 SHA는 `26084c105f957872b2c8ccf886437154e769198e`다.
