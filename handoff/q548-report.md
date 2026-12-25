보안 감사 대상

- `deploy/Dockerfile`, `deploy/Dockerfile.dockerignore`에서 점검 도구 한 파일의 복사 경로와 빌드 컨텍스트 허용 항목을 확인한다.
- `deploy/endpoint_check.py`에서 목록 밖 Host 점검이 HTTP 400, `{"error":"invalid_host"}` 본문 바이트, `application/json` 미디어 타입을 함께 요구하는지 확인한다. 두 표면의 검사 목록과 출력 JSON 구조를 유지한다.
- `deploy/tests/test_endpoint_check_surfaces.py`에서 상태 400과 함께 본문이 어긋나는 경우와 미디어 타입이 어긋나는 경우를 각각 확인한다. 두 경우 모두 Host 항목만 실패하고 종료 코드는 1이다.
- `deploy/tests/test_builder_dockerfile.py`에서 Dockerfile의 `deploy/` 대상 COPY와 Dockerfile 전용 ignore 파일의 허용 항목을 검사한다 (속성 ID 없음).
- `docs/builder-endpoint-runbook.md`의 점검표와 진단표가 Host 거절 응답 계약을 명시한다.
- `security/properties.md`에 `LIVE-P470`을 정의한다.

## 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `45f2ddf63d0795aac709c1e7bd68d2612aa4a70e`다. `integration/r21`과 `feat/r21-multihost`가 같은 커밋을 가리켰다.
- 작업 브랜치는 `q548-builder-image-endpoint-check`다. 동결일은 2026-12-09다.

## 검증

- Docker CLI가 없다. 이미지 빌드와 컨테이너 안의 도움말 실행은 미검증이다. COPY와 ignore 허용 항목의 정적 시험이 통과했고, 작업 사본에서 `python deploy/endpoint_check.py --help`도 성공했다.
- 지정 가상환경에서 `python -m pytest deploy -q`가 49개 통과했다.
- `deploy`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_properties_test_paths.py`를 `-q -n 4`로 함께 실행해 통과했다.
- M1 18단계 감사 루트, 공식 S1~S3 핀과 기존 시험 기대값을 유지했다. 기존 S1 재현 시험이 통과했다.
- `gateway/gateway` 제품 코드 변경이 없어 변이 검사 대상은 없다.
- `scripts/ci_gate.sh --only pytest` 첫 실행은 P19 서명기 소켓 복구 시험 한 건이 20초 제한을 넘겨 실패했다. 같은 명령을 재실행해 1487개 통과, 1개 건너뜀, 실패 0건을 확인했다.

- 구현 및 검증 커밋은 `808b448be043dd985b1086bc47b84d01fd58bfec`다.
