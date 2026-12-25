보안 감사 대상

- `web/tests/test_host_reject_contract.py`는 빌더 배포 진입점이 uvicorn에 넘기는 ASGI 앱에 `Host: builder-endpoint-check.invalid`로 GET 요청을 보낸다. 상태, 본문 원본 바이트, Content-Type 헤더 전체를 확인한다.
- `security/properties.md`의 Host 거절 응답 표에 LIVE-P492를 추가했다.
- `handoff/q575-report.md`에 네 서버의 실측 결과와 시험 결과를 남겼다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `feat/r21-multihost`는 모두 `21aae95c871ecd5ff35a94022037639d52c773bd`였다. 이 커밋은 `96d01be` 이후이며 q560~q563 병합을 포함한다.

| 서버 | 상태 | 본문 바이트 | Content-Type |
| --- | --- | --- | --- |
| 빌더 배포 | 400 | `b'{"error":"invalid_host"}'` | `application/json` |
| web/chat | 400 | `b'{"error":"invalid_host"}'` | `application/json; charset=utf-8` |
| web/mesh | 400 | `b'{"error":"invalid_host"}'` | `application/json; charset=utf-8` |
| web/x402view | 400 | `b'{"error":"invalid_host"}'` | `application/json; charset=utf-8` |

채팅·지도·x402view는 루프백 임시 포트에서 실제 HTTP 핸들러로 확인했다. 요청 뒤 각 리스너를 닫고 서버 스레드를 종료했다. 세 서버의 헤더에 charset 매개변수가 붙어 전체 값이 계약과 어긋난다. 회귀 시험의 단언 대상은 빌더 배포 서버 한 곳이다.

제품 코드 변경이 없어 변이 검사는 필요하지 않다.

`pytest --collect-only -q web/tests`에서 새 시험 1건을 수집했다. 지정된 가상환경에서 `-q -n 4`로 실행해 통과했다. 문서 속성 ID와 참조, 속성 표의 시험 경로와 행 형식 검사도 통과했다.

`scripts/ci_gate.sh --only pytest`는 1501건 통과, 1건 건너뜀, 기존 예상 실패 29건으로 통과했다. 이 게이트는 `gateway`에서 실행하므로 새 웹 시험은 위의 별도 실행으로 확인했다. M1 픽스처, 공식 S1~S3 핀, 기존 시험 기대값은 기준 커밋과 동일하다.

시험과 속성 정의를 담은 커밋은 `9dee587d762b668ec8376fb90053163951a013cb`이다.
