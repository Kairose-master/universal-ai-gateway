# 주인 CLI 활동 기록 조회

노드 데이터가 있는 실행 디렉터리의 주인 묶음을 지정한다. 예시의 주인 묶음은 `run/owner-A`이고 개인 노드의 감사 파일은 `run/machine-A/private-A/audit.jsonl`이다. CLI는 주인 묶음의 소유자와 토폴로지를 사용해 파일을 찾는다. 조회를 실행하는 계정에 해당 디렉터리와 파일의 읽기 권한이 필요하다.

```sh
python -m mesh.owner_cli history --bundle run/owner-A
python -m mesh.owner_cli history --bundle run/owner-A --limit 5
python -m mesh.owner_cli history --bundle run/owner-A --kind private.read --limit 0 --json
```

기본 한도는 20건이다. `--limit 0`은 전체를 출력한다. `--kind`를 지정하면 해당 종류를 고른 뒤 한도를 적용한다. 종류는 `audit.read`, `declassify.commit`, `declassify.request`, `private.read`, `private.write`, `unknown`이다. `unknown`은 노드의 미등록 라우트 요청에 붙는 감사 기록 종류다.

표는 탭으로 구분한 번호·종류·요약 세 열을 쓴다. `--json`은 같은 행을 `seq`, `kind`, `summary` 키가 있는 객체 배열로 쓴다. 번호는 0부터 시작하는 원래 기록 순번이며 오래된 행부터 출력한다. 요약에는 처리 결과를 표시한다. 저장된 `timestamp`가 ISO 8601 날짜와 시각 형식이면 원문을 요약 앞에 붙인다. 현재 노드가 기본으로 쓰는 감사 기록에는 시각 필드가 없다. 토큰, 요청 본문, 기록 키는 출력에서 제외한다.

| 상황 | 종료 코드 | 출력 |
| --- | --- | --- |
| 조회 성공 | 0 | 표준 출력에 표 또는 JSON 배열을 쓴다. 필터에 맞는 기록이 없으면 표 머리글 또는 빈 배열을 쓴다. |
| 기록이 비었거나 파일이 없다 | 1 | 표준 오류에 원인과 조치를 한 문장씩 쓴다. |
| 지정한 종류가 알려진 목록에 없다 | 2 | 표준 오류에 알려진 종류를 쓴다. |
| 한도가 음수이거나 정수가 아니다 | 2 | 표준 오류에 한도 입력 방법을 쓴다. |
