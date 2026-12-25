보안 감사 대상

- `deploy/endpoint_check.py`의 HTTP 오류 응답 판정과 실패 안내를 확인한다.
- `deploy/tests/test_endpoint_check_error_rows.py`의 종료 코드와 JSON 재현성 검증을 확인한다.
- `security/properties.md`의 LIVE-P537 정의와 시험 노드 연결을 확인한다.

작업 시작 시 `integration/r21`은 `a3620f2b4853bf1e0577512307dc5e5597335ebc`이며 `f10a873`을 포함한다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `c81927ba7988d412880feb91f3fd87dd69fa599f`다.

변이 검사는 필요 없다. 변경 대상은 배포 점검 도구, 시험, 문서다.

## 중단 사유

기준 코드에는 반대 표면과 `/admin`, `/docs`의 404 JSON 검사 및 허용 목록 밖 Host의 400 JSON 검사가 있다. 데모 표면에서 `GET /demo/run`은 405, `Allow: POST`, `{"error":"method_not_allowed"}`가 계약이다. LIVE-P522의 MCP 표면에서는 메서드에 따라 404 또는 401을 기대한다.

- `deploy/tests/test_endpoint_check_surfaces.py::test_surface_checks_and_exit_codes`는 CLI 기본 출력에서 양쪽 표면의 기존 11개 행과 순서를 정확히 비교한다. 새 행을 추가하면 이 기대 목록을 갱신해야 한다.
- `deploy/tests/test_runbook_matches_checks.py::test_live_p494_runbook_matches_checks`는 `check_endpoints`의 전체 행을 `docs/builder-endpoint-runbook.md`의 표와 정확히 비교한다. 새 행을 함께 반환하면 허용 범위 밖인 절차서 표도 갱신해야 한다.
- LIVE-P470 시험의 MCP 대역 서버는 기존 요청에 맞춰 구성돼 있다. MCP 표면에 새로운 검사 요청을 더할 경우 대역 서버가 응답 계약을 충족하는지도 확인해야 한다.

기존 시험의 기대값 변경 시 중단하라는 지시에 따라 구현과 LIVE-P537 추가를 중단했다. 19000번대 루프백의 통과 및 의도적 실패 출력은 구현에 의존한다.

## 실행 결과

`/home/box/gate-venv-t/bin/python -m pytest deploy -q -n 4`의 기준 결과는 `60 passed in 8.14s`다.

보고서 초안 커밋은 `c5a0a83`이다. 동결일은 2026-12-09다.
