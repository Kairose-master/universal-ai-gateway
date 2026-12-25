보안 감사 대상

## 변경 파일

- `deploy/tests/test_endpoint_check_surfaces.py`에 표면별 점검 목록과 종료 코드 시험을 추가했다.
- `handoff/q526-report.md`에 감사 지점과 시험 결과를 기록했다.

## 감사 지점

- `demo`와 `mcp` 각각의 점검 11건을 요청 메서드, 경로, 기대 HTTP 상태 코드의 순서 있는 목록으로 비교한다. 누락, 추가, 중복을 검출하며 정상 응답에서는 모든 점검의 성공과 종료 코드 0을 확인한다.
- 두 표면 모두 루프백에서 바인드만 한 포트를 사용해 연결 거부를 재현한다. 점검 목록 11건을 유지하고 각 응답 상태를 JSON의 `null`로 기록하며 종료 코드 1을 반환하는지 확인한다.
- 기존 빌더 서버 픽스처를 재사용한다. 시험 요청은 루프백에만 보낸다.
- (속성 ID 없음) 표면별 점검 재현성을 고정한다. 같은 시드로 두 번 실행해 감사 루트를 비교하는 시나리오 시험은 기존 한 건을 유지했다.

## 기준

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 출력과 `integration/r21`은 모두 `89f96625ed17a62b45cbcc46801ebb287640a0d1`이었다. 작업 브랜치는 `q526-endpoint-check-surface-tests`다.

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest deploy -q`는 46개 통과, 22.89초였다.
- 지정 Python으로 `deploy`와 `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4`로 실행해 종료 코드 0을 확인했다.
- 지정 Python으로 `scripts/ci_gate.sh --only pytest`를 실행했다. 1476개 통과, 1개 건너뜀, 29개 예상 실패로 게이트를 통과했다.
- 제품 코드 결함은 발견하지 않았다. `gateway/gateway` 변경이 없어 `handoff/hr/mutlock2.sh` 변이 검사는 필요하지 않았다.

## 커밋

시험과 보고서 본문을 `d5c142a1af1f440addad4f2b05ab34c175bc7e74`에 커밋했다. 이 절은 후속 커밋에 기록했다.
