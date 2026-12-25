보안 감사 대상

- `deploy/builder_app.py`의 리스너 준비 시점과 표준 출력 필드를 확인한다.
- `deploy/tests/test_builder_ready_log.py`의 프로세스 출력 검증과 종료 범위를 확인한다.
- `deploy/BUILDER.md`의 운영 설명과 `security/properties.md`의 LIVE-P536 시험 연결을 확인한다.

작업 시작 시 `integration/r21`은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `c81927ba7988d412880feb91f3fd87dd69fa599f`이다.

동결일은 2026-12-09다. 구현 커밋은 `4c8d07173e68c0dcda7c987261f011643c7e3f0b`이다.

두 표면은 기존 기동 검증을 통과하면 고정 데모로 실행되므로 로그의 모드는 `demo`다. 경로 수는 `/healthz`를 포함해 MCP 표면에서 3, 데모 표면에서 5다. 포트는 검증을 마친 정수로 출력한다.

| 확인 항목 | 실행 방법 | 결과 |
| --- | --- | --- |
| 로컬 기동 경로 | `bash -n deploy/run_local.sh`를 실행하고 기동 줄과 출력 연결을 읽었다. | 구문 검사 통과. 스크립트는 `python -B -m deploy.builder_app`을 실행하며 자식의 표준 출력을 상속시킨다. |
| 컨테이너 기동 경로 | `rg`로 Dockerfile의 `COPY`, `CMD`, `PYTHONUNBUFFERED`를 확인했다. 하위 프로세스 시험에서 같은 모듈 명령의 표준 출력을 수집했다. | 이미지는 `CMD ["python", "-m", "deploy.builder_app"]`로 같은 모듈을 실행하며 표준 출력을 컨테이너 로그 수집에 연결한다. Dockerfile은 그대로 뒀다. 이 환경에 Docker·Podman·nerdctl이 없어 실제 컨테이너 로그 조회는 수행하지 못했다. |
| 루프백 실제 기동 | 임시 토큰 표를 만드는 `deploy/run_local.sh`를 `BUILDER_PORT=19690`으로 실행하고 `http://127.0.0.1:19690/healthz`를 GET으로 요청했다. | 표준 출력에 `builder-ready mode=demo port=19690 endpoints=3` 한 줄을 확인했다. `/healthz`는 HTTP 200과 `{"ok":true,"mode":"demo-fixed"}`를 반환했다. 실행한 스크립트 PID 3501287에 TERM을 보냈다. 스크립트가 자식 서버 PID 3501292를 종료하고 회수했으며 스크립트는 143으로 끝났다. |
| 기동 실패 | 점유 중인 루프백 포트와 `WEB_CONCURRENCY=2` 설정을 각각 적용해 기준 구현과 변경 구현을 하위 프로세스로 실행했다. | 두 경우 모두 기준과 변경 구현의 종료 코드는 3이었다. 기존 오류 안내가 유지됐고 준비 로그는 0줄이었다. |
| 배포 시험 | `/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4` | 62개 통과. LIVE-P536은 두 표면에서 표준 출력 한 줄의 정확한 형식, 연결 직후 HTTP 200, 합성 토큰·파일 경로·환경 변수 표식의 미노출을 검증했다. |
| 속성 문서 시험 | 같은 Python으로 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4`로 실행했다. | 117개 통과. |
| 전체 pytest 게이트 | `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest` | 게이트 PASS. 1609개 통과, 1개 건너뜀, 실패와 오류 0개. |
| 변경 범위와 감사 기준 | `git diff --check a3620f2`와 `git diff --name-only a3620f2`를 실행했다. | 공백 검사 통과. 위 구현·시험·문서와 이 보고서만 바뀌었다. M1 18단계 감사 루트, 공식 S1~S3 핀과 기존 시험 기대값은 그대로다. |
| 변이 검사 | 기준 대비 변경 경로와 pytest 게이트 단계 표를 확인했다. | `gateway/gateway` 제품 코드 변경이 없어 변이 검사는 필요 없다. 게이트에서 변이 단계는 건너뛰었다. |
