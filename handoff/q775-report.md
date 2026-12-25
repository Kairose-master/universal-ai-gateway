보안 감사 대상

- `handoff/builder-hosting-runbook.md`의 토큰 신원 경계, 허용 호스트, HTTPS 프록시 설정을 확인한다.
- `scripts/builder_hosting_runbook_check.py`와 `gateway/tests/test_builder_hosting_runbook.py`의 환경 변수 검증, 키 형태 탐지, 실패 출력을 확인한다.
- `security/properties.md`의 LIVE-P622 정의와 시험 노드를 확인한다.
- `handoff/q775-report.md`에 작업 기준과 검증 결과를 기록한다.

작업 기준 `integration/r21`은 `b7098ac5b148c7ab1e6ebecb3792e2c4c13c5398`이다.
작업 시작 시 `wt-r21` HEAD는 `3ed28fa8bf4267492ec17bff4f5707869090e26d`이다.
이미 생성된 전용 작업 사본이 기준 커밋과 일치하고 깨끗한 상태여서 이어서 사용했다.

## 커밋

- 보고서 초안 `035ef1bbd582c846dc089398e0dd525ac4a88009`
- 런북 초안 `6fef1c0dd78f32fda115cff473b4c02459c112c1`
- 점검기 `e5cc5e0522f82c448735554f835504c2fee88257`
- 시험과 LIVE-P622 `e1d96e05cfae6a17bcca318f8653e9908d149cab`
- 인라인 키 탐지 `4ebb9aec9bd3379c791c71732fcb11699722a7d1`
- 장애 재현과 최종 런북 `5f65a8cb80b241c468cebca294a9d7b05fb286d6`

## 로컬 검증

- 런북의 환경 변수 23개가 기준 커밋의 `deploy/env_template.py`와 일치한다. 런북의 배포 전 명령은 로컬에서 실행한 블록과 일치한다.
- 환경 템플릿 검사, 엄격 환경·기동 점검, 8765 루프백 헬스와 엔드포인트 14개가 통과했다. 허용 Host는 200, 목록 밖 Host는 400이었다. 프로세스를 내리면 헬스체크가 연결을 거절했고 같은 SQLite 경로로 재기동하면 통과했다.
- 임시 루프백 TLS에서 만료 인증서의 검증 코드 10과 교체 인증서의 연결 성공을 확인했다. 기존 빌더 시험에서 POST 시간 초과와 GET 스트림, 인증된 MCP 세션 반복을 확인했다.
- MCP 스모크와 S1~S3 공식 감사 루트 확인을 통과했다. M1 반복 감사 루트와 공식 V3 핀 시험도 통과했다. 기준 커밋 대비 변경 파일은 위 다섯 개다.
- 후보 순서는 기존 운영 담당자·DNS·TLS 체계를 사용할 수 있다는 전제에서 정했다. 외부 접속 제한으로 네 후보의 가격, 운영 정책과 공인 HTTPS는 실측 범위 밖이다. 가격은 `확인 필요`로 적었다. 로컬에 Docker와 nginx 실행 파일이 없어 컨테이너 및 프록시 예시는 소스와 설정을 기준으로 작성했다.
- 로컬 점검에는 임시 합성 자격 증명만 사용했다. 변이 검사 필요 여부는 없음이다. 제품 코드 수정이 없다.

## 시험 결과

- `cd gateway && python -m pytest tests/test_builder_hosting_runbook.py tests/test_scripts_help.py -q` 통과. 지정 가상환경의 Python을 사용했다.
- 수용 시험과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 함께 실행한 결과 126개가 통과했다.
- `scripts/ci_gate.sh --only pytest` 통과. 1664개 통과, 실패 0개, 건너뜀 1개, 오류 0개다. 로그는 `/tmp/q775-ci.4wY5HS/pytest.log`에 있다.
- 검증 근거 보고서 커밋은 `923c07dd20fdeb0142ed645079262d3d4d0ec795`다.
