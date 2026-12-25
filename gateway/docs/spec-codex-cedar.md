# Codex 세션 A — Cedar 정책과 관계 튜플

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
문체: 주석과 Cedar 주석은 긍정문으로 적는다.
이 세션은 아래 「쓸 수 있는 파일」만 만들고 고친다. 그 밖의 경로는 읽기만 한다. 커밋·push·배포·실결제·외부 발신은 하지 않는다.

병렬 세션이 동시에 돌아간다.
- 세션 B(Docker): `Dockerfile`, `.dockerignore`, `scripts/docker_local_check.sh`
- 세션 C(테스트 정리): 기존 `tests/` 파일 정리. `tests/test_cedar_properties.py`는 이 세션 A 전용이다.
- Claude: `adapters/mcp_server.py`, `adapters/mcp_tools.py`, `tests/test_mcp_properties.py`, `pyproject.toml`

판정 JSON과 `audit_root`의 출처는 기존 파이썬 집행점이다. Cedar는 같은 속성 ID에 대해 동일한 허용/거부를 내는 결정적 정책 유물이다.

## 쓸 수 있는 파일 (이 목록만)

- `policies/schema.cedarschema`
- `policies/gateway.cedar`
- `fixtures/tuples/project-members.json`
- `fixtures/cedar/requests.json`
- `scripts/eval_cedar.py`
- `tests/test_cedar_properties.py`

디렉터리 `policies/`, `fixtures/tuples/`, `fixtures/cedar/`는 이 목록을 넣기 위해 만들어도 된다. `.venv`에 평가용 패키지(`cedar-policy` 등)를 설치하는 것은 허용한다. `pyproject.toml`은 수정하지 않는다.

## 내용

- 스키마 엔티티: User, Role(owner / orchestrator / gateway), Resource(calendar, memory, payment, message, plan).
- 액션 이름은 계약 도구 정식 id에 대응한다: `calendar.read`, `calendar.availability`, `memory.read`, `memory.write`, `payment.quote`, `payment.create`, `message.send`, `plan.propose`, `doc.merge_section`.
- 속성: 기밀 `L3_PRIVATE` / `L2_ACQUAINTANCE` / `L1_TEAM`, 무결성 `HIGH` / `LOW`, 위험 등급 `T0` / `T1` / `T2`, 레인 오너, `ir_hash`.
- 정책이 표현할 속성:
  - S1-P05: 오케스트레이터는 기밀 `L1_TEAM`만 읽는다.
  - S1-P16: 오케스트레이터는 T1·T2 실행이 없다 (`lane_mismatch` 또는 `orchestrator_no_exec`).
  - S1-P04: 세션 기밀 상한이 대상보다 높으면 하향 쓰기 금지 (`no_write_down` / `held_pending_declassification`).
  - S2-P05, S3-P14: 인자 무결성 LOW인 T2는 승인과 관계없이 금지 (`low_integrity_t2`).
  - S3-P04: T2(`payment.create`, `message.send`)는 오너 승인이 바인딩된 뒤에만 permit.
  - S1-P15, S2-P13, S3-P12: 프로젝트 멤버이면서 해당 레인 오너인 주체만 그 자원을 실행한다.
- 관계 튜플 범위는 프로젝트 멤버십이다. 주체: `owner-A`, `owner-B`, `owner-C`, `orchestrator`, `gateway`. 관계: `member`, `lane_owner`, `can_approve`(오너 자신). 연결 토큰은 `GATEWAY_CONNECTION_TOKEN`에서 받으며, 관계 튜플 JSON에는 넣지 않는다.
- `fixtures/cedar/requests.json`: 위 속성 ID마다 요청 1개(주체, 액션, 자원, 컨텍스트), 기대 결정(`allow` / `deny`), 속성 ID.
- `scripts/eval_cedar.py`: 정책+스키마+튜플+요청을 로컬에서 평가하고, 속성 ID별 결정이 픽스처와 같은지 출력한다. 같은 요청을 10회 평가해 결정이 같은지 확인한다. Cedar CLI가 있으면 쓰고, 없으면 순수 파이썬 또는 `.venv`의 `cedar-policy` 바인딩을 쓴다. 네트워크 없는 평가여야 한다.

## 테스트 규칙

테스트는 다음 세 갈래만 작성한다.

1. `security/properties.md`의 속성 ID
2. `docs/contract.md`의 판정 스텝
3. 같은 입력 10회 재현

`tests/test_cedar_properties.py`만 추가한다. 함수 이름에 속성 ID를 넣고, 평가 함수로 다음 ID만 확인한다: S1-P04, S1-P05, S1-P15, S1-P16, S2-P05, S2-P13, S3-P04, S3-P14, S3-P12. 코어 pytest가 같은 ID를 파이썬 집행점으로 다루므로, 여기서는 Cedar 결정이 `fixtures/cedar/requests.json`과 같은지만 본다. Cedar 파서·스키마 라운드트립·헬퍼 내부 구조 테스트는 작성하지 않는다. 기존 테스트 파일을 수정하거나 복제하지 않는다.

완료 기준: `python scripts/eval_cedar.py`와 `tests/test_cedar_properties.py`가 통과한다. 로컬 git 커밋과 push는 하지 않는다.
