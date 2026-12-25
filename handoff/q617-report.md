보안 감사 대상

- `security/live-regression/attacks/test_attacks_extmcp.py`의 자식 프로세스 종료 관측과 시험용 동기화 상한을 검토한다.
- `handoff/q617-report.md`에 기준, 부하 실행, 전체 회귀 결과를 기록한다.

기준 `integration/r21` 및 `wt-r21` HEAD는 모두 `787101640f838e22980512fb78e5495552ef1650`이다. 속성 ID 없음. 기존 속성 정의와 시나리오를 유지한다.

변경 전 의존 지점

| 지점 | 기존 시간과 역할 |
| --- | --- |
| `test_h2_orphan_child_killed` | 가짜 서버가 fork한 자식은 2초 뒤 마커를 쓴다. 시험은 호출 완료 후 3초를 기다린 뒤 마커 부재를 검사한다. |
| `PEER`의 느린 응답 | 호출 응답을 12초 미뤄 제품의 10초 예산을 소진한다. 개행 누락과 응답 ID 불일치 모드는 30초 동안 정상 응답을 보류한다. |
| `test_h2_size_and_time_bounds`, `test_h2_detector_linear_under_budget` | 각각 제품 예산에 2초를 더한 상한과 3초 미만의 실행 시간 주장을 검사한다. |
| `test_inflight_upstream_commits_attempt_and_releases_gateway_lock` | 이벤트 시작 2초와 해제 5초, SQLite 잠금 1초, 스레드 결과 2초 또는 3초를 기다린다. |
| `test_external_dispatch_limits_process_to_two_calls` | 이벤트 해제 5초와 시작 2초, 두 활성 호출의 시한 5초와 결과 2초, 세 번째 호출의 슬롯 거부 시한 0.2초를 사용한다. |
| `test_network_guard_positive_control` | 차단 스텁에 연결 상한 1초를 넘긴다. 실제 연결과 포트 준비 대기는 없다. 가짜 서버는 stdio 하위 프로세스로 실행된다. |

부하 재현은 `scripts/ci_attacks.py`의 복사 및 환경 설정을 사용한다. 복사된 `gateway/tests/conftest.py`가 합성 연결 토큰을 생성한다. 대상 파일과 별도 `gateway/tests` 프로세스에 각각 xdist 작업자 4개를 사용한다.

제품 코드 변경이 없어 변이 검사는 필요 없다.

시험은 가짜 서버가 기록한 자식 PID의 `/proc/<pid>/stat`을 최대 30초 동안 0.05초 간격으로 확인한다. 프로세스가 사라졌거나 좀비 상태이면 기존 마커 부재를 단언한다. 시작·해제 이벤트, SQLite 잠금, 활성 호출 시한, 스레드 결과와 차단 스텁의 상한은 30초다.

자식의 마커 쓰기 지연과 가짜 서버의 응답 보류는 시험 입력으로 유지한다. 0.2초 슬롯 거부 시한은 포화 상태에서 제품에 주는 입력이다. 실행 시간 비교와 성공·실패 기대값을 유지한다.

변경 전 부하 실행

| 회차 | 대상 파일 | 실패 시험 | 별도 gateway 시험 종료 코드 |
| --- | --- | --- | --- |
| 1 | 82건 통과, 33.40초 | 없음 | 0 |
| 2 | 82건 통과, 33.14초 | 없음 | 0 |
| 3 | 82건 통과, 33.10초 | 없음 | 0 |

1회차 pytest는 82건 통과를 출력했다. 그 직후 임시 실행 래퍼가 `keep` 인자 누락으로 종료 코드 1을 반환했다. 2·3회차에는 인자를 추가했다. 최초에 보고된 간헐 실패는 재현되지 않았다.

변경 후 확인

- 시험 파일 변경 커밋은 `bb066e484051145b9962c1fa8ae1b9502c3b3b0f`다.
- `TMPDIR=/tmp`에서 `scripts/ci_attacks.py --jobs 1 --no-netns --out /tmp/q617.json`을 실행했다. 1362건 통과, strict xfail 12건, 실패·오류·건너뜀·xpass 0건이다. 대상 파일은 82건 통과했고 파일별 집계도 기존 기록과 일치한다.
- `scripts/ci_gate.sh --only pytest`는 1507건 통과, 1건 실패, 1건 건너뜀, 29건 xfail이다. `test_c11_metrics.py::test_p76_opt_in_and_reproducible_contract`는 `gateway/docs/live-regression-attacks.json`에 기록된 시험 파일 SHA-256과 변경 후 SHA-256이 달라 지표 상태가 `stale`이 되면서 실패했다. 요청에 따라 저장소의 결과 파일을 유지했다.
- `test_docs_property_ids_defined.py`와 `test_design_docs_property_refs.py`를 함께 별도 실행해 통과했다. M1 감사 루트, S1~S3 핀, 기존 기대값을 유지했다.
