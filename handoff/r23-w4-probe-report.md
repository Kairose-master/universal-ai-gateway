# r23-w4 인증된 빌더 도구 점검

## 변경 파일과 커밋

| 커밋 | 변경 파일과 내용 |
| --- | --- |
| `71a9bbb5` | `handoff/r23-w4-probe-report.md` 초안을 먼저 기록했다. |
| `64d1208a` | `deploy/tool_probe.py`를 추가하고 `deploy/endpoint_check.py`의 LIVE-P768 주소 검사를 공유했다. |
| `b83b676f` | `deploy/tests/test_tool_probe.py`와 `security/properties.md`에 LIVE-P771을 추가했다. |
| `903a19d3` | `Dockerfile`, `deploy/Dockerfile`, `.dockerignore`, `deploy/Dockerfile.dockerignore`에 점검 파일을 포함했다. `deploy/tests/test_builder_dockerfile.py`와 `deploy/tests/test_dockerfile_copy_imports.py`에서 여러 줄 COPY와 복사 트리의 점검 명령을 확인했다. |
| `0bd2bea6` | `docs/builder-endpoint-runbook.md`에 재배포 뒤 실행 절차를 추가하고 `security/properties.md`의 표 머리글을 맞췄다. |
| `89f03e90` | `deploy/tool_probe.py`에서 구조화된 메시징 상태를 확인하고 `deploy/tests/test_tool_probe.py`에서 오너 A와 B를 검증했다. `deploy/tests/test_builder_dockerfile.py`의 기존 시험 이름을 유지했다. |
| `3aa4b48f` | `deploy/tests/test_mesh_tools.py`의 LIVE-P762~P765가 사용하는 공유 모드를 시험 설정에 명시했다. `deploy/tool_probe.py`가 출력하는 메시징 거부 코드를 보완했다. |

점검은 일정, 수신·확인, 발신에 세션을 하나씩 연다. 일정 읽기 뒤 같은 세션의 발신 거부를 확인한다. 새 세션의 수신 확인과 반복 호출, 발신을 확인하고 연 세션을 모두 삭제한다. 출력은 단계 판정만 담는다. 정식 이름과 별칭 시험은 각각 합성 오너 토큰을 썼다.

## 시험 결과

- `/tmp/r23-gatevenv/bin/python -m pytest -q -p no:cacheprovider deploy/tests` 최종 실행은 163개 통과, 0개 실패다. 94.21초가 걸렸다.
- 첫 전체 실행은 159개 통과, 4개 실패였다. LIVE-P762~P765는 세션 간 메시지와 감사를 공유하는 상태를 검증한다. 해당 시험에 공유 모드를 명시했다. LIVE-P771은 세션 격리를 켜고 정식 이름과 별칭에서 각 16단계 통과와 동일한 JSON, 토큰과 메시지 본문의 미출력을 확인했다.
- CLI 사전 검사 3건이 통과했다. 토큰 누락, 공개 HTTP, 사용자 정보를 포함한 URL을 종료 코드 2로 거부하고 토큰을 출력하지 않았다.
- 모의 전송에서 JSON과 SSE 응답 파싱 2건이 통과했다.
- 두 Dockerfile과 두 ignore 파일은 각각 바이트 단위로 일치한다. `git diff --stat origin/main -- gateway/` 출력은 비어 있고 `gateway/` 트리 핀은 `2ede608b`다.

## 남은 확인

Docker 이미지 빌드와 재배포된 HTTPS 엔드포인트의 실측은 남아 있다. 이번 검증은 이미지 COPY 트리 시험과 로컬 빌더를 사용했다.
