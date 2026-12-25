보안 감사 대상

- `deploy/smoke_local.py`는 데모 빌더의 준비를 확인한 직후 스모크의 루프백 HTTP 클라이언트로 `check_endpoints(client, surface="demo")`를 호출한다. 실패 항목의 메서드, 경로, 예상·실제 상태, 응답 길이를 보고하고 스모크를 실패시킨다. 빌더 종료는 기존 `finally`에서 처리한다.
- `deploy/tests/test_smoke_local.py`는 실제 로컬 빌더와 데모 점검을 사용한다. 점검 결과 한 건에 실패를 주입한 경우와 점검이 통과해 스모크를 끝까지 실행한 경우를 검증한다. 요청은 루프백으로 보낸다.
- `security/properties.md`에 LIVE-P472와 대응 시험 경로를 정의한다.
- `handoff/q553-report.md`에 작업 기준과 검증 결과를 기록한다.

## 작업 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `ef4a43ba79f8875323cd45d385abee67abf27aa8`이다. 이 시점의 `feat/r21-multihost`도 같은 커밋이며 `45f2ddf`를 포함한다.
- 작업 트리는 `/workspace/kakao-gateway/wt-q553`이고 브랜치는 `q553-smoke-local-endpoint-check`다.
- 변경은 배포 스모크, 시험, 문서에 한정되어 변이 검사 대상이 없다.

## 검증

- 지정 가상환경에서 `python -m pytest deploy -q`로 48개가 통과했다.
- `deploy`와 속성 정의, 설계 문서의 속성 참조, 속성 표의 시험 경로를 확인하는 세 시험 파일을 `-q -n 4`로 실행해 166개가 통과했다.
- `python deploy/smoke_local.py`를 직접 실행해 데모 표면과 공식 S1~S3 감사 루트 검증을 통과했다.
- `scripts/ci_gate.sh --only pytest`는 1,487개 통과, 건너뜀 1개, 예상 실패 29개로 완료했다. 이 실행에 포함된 M1 재실행 두 건의 노드별 감사 루트와 레코드 수는 핀과 일치했다. 로그는 `/tmp/q553-gate.T897q8/pytest.log`에 있다.

## 커밋

스모크 변경, 시험, 속성 정의를 담은 커밋은 `4a4a2bdd48ba43666d4a8c6b2278702594b2d671`이다.
