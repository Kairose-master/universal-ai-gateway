보안 감사 대상

- `.github/workflows/deploy-smoke.yml`에서 기존 MCP 점검 뒤에 데모 점검을 추가했다. 같은 빌더 이미지에 `DEMO_MODE=1`, `BUILDER_SURFACE=demo`, `--network none`을 적용한다. 포트 공개와 비밀 값 전달 없이 컨테이너 루프백을 쓴다. 준비를 확인한 뒤 `docker exec`의 종료 코드를 단계 결과에 반영하고 EXIT 트랩으로 컨테이너를 제거한다.
- `gateway/tests/test_deploy_smoke_workflow.py`에서 YAML을 읽고 데모 점검 단계의 컨테이너 내부 명령과 인자를 확인한다.
- `security/properties.md`에 LIVE-P490을 정의하고 시험 함수를 연결했다.

작업 시작 시 `integration/r21` HEAD와 작업 브랜치의 기준은 모두 `4fd436b698fed5f049c034497a77e7f49537c9ca`였다.

- 새 시험, 속성 ID 정의 검사, 설계 문서 참조 검사, 속성 시험 경로 검사 및 표 형식 검사가 통과했다. 로컬 가상환경에 PyYAML을 설치했다. PyYAML이 없는 환경에서는 새 시험을 건너뛴다. 현재 Gate CI의 설치 목록에는 PyYAML이 없다.
- Python YAML 파싱, 기존 단계 순서와 내용 비교, 새 단계의 `bash -n` 검사가 통과했다. Docker 명령을 대체한 셸 검사에서 점검 성공과 실패 시 각각 종료 코드와 정리 호출을 확인했다.
- 이미지 안 실행은 로컬 미검증, CI Builder container smoke로 확인.
- 제품 코드 변경이 없어 변이 검사가 필요 없다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1502개 통과, 1개 건너뜀으로 완료했다.

변경 커밋은 `07fe9b1e236b7bca27f5eab7ad56e6719782c8cf`다.
