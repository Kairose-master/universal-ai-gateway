보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `handoff/plaza-api-contract.md` | 경로별 키 집합, 응답 형식, 오류 상태, 비공개 값 범위 |
| `web/harness/tests/test_plaza_api_contract.py` | 문서와 실제 응답 대조, 키 형태 문자열 검사, 감사 루트 재현 |
| `security/properties.md` | LIVE-P657 정의와 시험 노드 |
| `handoff/q810-report.md` | 기준 커밋, 재현 명령, 검증 결과 |

작업 시작 기준 `integration/r21`은 `711246797726f0bf910ad8354354ee2b4148900d`다.
`git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `0fc23f7a3ca68a53e697d6a6f4378d7b7c92e092`다.

## 수집과 판정

실제 `Server(0, RunStore(...))`를 루프백 임시 포트에 띄워 등록 경로 10개를 HTTP로 호출했다. 첫 수집에서 응답 86개를 확인했다. 시험은 이 요청에 미등록 주인과 실행 시작 뒤 연결도 추가한다. 같은 요청을 시드 42로 두 번 실행해 재현 응답 바이트와 노드별 전체 감사 루트를 비교한다. 두 주인 실행은 감사 행 43개와 교차 연결 13개, 세 주인 실행은 감사 행 55개와 교차 연결 17개를 반환했다. 두 실행 모두 광장 재현 핀과 일치했다.

실제 AI 상태는 관련 환경 변수를 제거한 상태와 루프백 주소·시험용 모델·합성 자격 증명을 설정한 상태에서 수집했다. 설정이 없을 때 실행 생성은 HTTP 409와 `{"error":"live ai unavailable"}`을 반환했고 직전에 연결한 어댑터가 남았다. 설정이 있을 때 생성·상태·연결 미완료 진행·내보내기 응답에 실제 AI 모드와 안내가 있었다. 이 수집은 제공자 요청을 보내기 전 단계까지 진행했다.

## 확인된 결함

`mesh/harness_plaza.py`의 상태와 단계 결과가 `mesh/scenarios/m9_plaza.py`의 단계 설명을 그대로 반환한다. 기밀 해제 요청인 2·5·8단계의 `steps[].label`과 `steps[].summary_ko`에서 공용 프로필 저장소 키 세 개가 확인됐다. 진행·내보내기 응답의 중첩 상태에도 같은 설명이 들어간다. 해당 단계·필드·공용 프로필 키 조합의 비노출 단언만 `xfail(strict=True)`로 표시했다. 같은 필드에 다른 키가 포함되거나 확인된 키가 다른 위치에 들어가면 계약 시험이 실패한다.

재현 명령은 다음과 같다.

```sh
/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys -q -rx
```

전용 서버의 직접 재현은 `/home/box/gate-venv-t/bin/python -m web.harness.server --port 0`으로 시작한다. 출력된 루프백 포트에 `GET /plaza/api/state`를 보내면 200 응답에서 2·5·8단계의 라벨을 확인할 수 있다. 직접 확인에 사용한 서버는 시작한 자식 PID에 SIGINT를 보내 종료했다.

변이 검사는 제품 코드 변경이 없어 필요하지 않다. 검증에는 `ci_gate.sh`의 `--only pytest`와 `--only roots`를 사용했다.

## 변경 커밋

| SHA | 범위 |
| --- | --- |
| `380becf` | 감사 보고서 초안 |
| `96f8fb2` | 응답 계약 문서 |
| `0959630` | HTTP 계약 및 재현 시험 |
| `5a4cab8` | LIVE-P657 정의와 시험 연결 |
| `5353072` | 단계 설명 키 노출과 엄격한 예상 실패 |
| `6af14a179d163d834a73070648fbd92b7f037813` | 발표 응답의 단계 번호 정렬 |
| `b80a5d2` | 응답 수집과 결함 재현 보고 |
| `51ed334a0594a509d469907aad3a7a7ff4df2e14` | 수용 대상 문서·시험·속성의 최종 상태 |

## 검증 결과

| 검사 | 결과 |
| --- | --- |
| `python -m pytest web/harness/tests/test_plaza_api_contract.py -q` | 1 통과, 엄격한 예상 실패 1 |
| `/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_api_contract.py -q -n 4` | 1 통과, 엄격한 예상 실패 1 |
| `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`, `deploy/tests/test_builder_plaza.py` | 통과 |
| `mesh/tests/test_scenario_m9.py::test_live_p339_m1_and_s_pins_unchanged` | 통과. M1 18단계와 공식 S1~S3 기존 핀 일치 |
| `scripts/ci_gate.sh --only pytest` | 1787 통과, 건너뜀 1, 기존 예상 실패 34 |
| `scripts/ci_gate.sh --only roots` | S1~S3 3/3 일치, M9 감사 루트 일치 |
| `git diff --check 7112467..HEAD` | 통과 |
