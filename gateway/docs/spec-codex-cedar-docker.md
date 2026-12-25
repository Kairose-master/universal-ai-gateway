# Codex 구현 명세 — Cedar 정책, 관계 튜플, 로컬 Dockerfile

작업 디렉터리: `/workspace/kakao-gateway/gateway` (정본 레포의 `gateway/` 폴더).
문체: 코드 주석과 docstring, Cedar 주석은 정의를 긍정문으로 바로 적는다.

범위: plan.md §5.1 정책 항목과 빌더 배포 준비를 로컬에서 갖춘다. 판정 JSON과 `audit_root`의 출처는 기존 파이썬 집행점(`gateway.enforce`, `gateway.policy`)이다. Cedar 파일은 같은 속성 ID에 대해 동일한 허용/거부를 내는 결정적 정책 유물이다. 실제 빌더·레지스트리·클라우드 배포는 하지 않는다. 커밋·원격 반영·외부 발신·실결제도 하지 않는다.

병렬 작업: Claude가 `adapters/mcp_server.py`, `adapters/mcp_tools.py`, `tests/test_mcp_properties.py`를 작성한다. 그 파일과 Claude가 맡은 기존 모듈(`gateway/audit.py`, `connectors.py`, `memory.py`, `approval.py`, `enforce.py`, `demo.py`, `api.py`, `adapters/vape.py`, `adapters/browser.py`)은 덮어쓰지 않는다. `gateway/types.py`와 `docs/contract.md`도 유지한다.

## 작성할 파일

- `policies/schema.cedarschema` — Cedar 스키마. 엔티티: User, Role(owner / orchestrator / gateway), Resource(calendar, memory, payment, message, plan). 액션: 계약 도구 정식 id에 대응하는 이름(`calendar.read`, `calendar.availability`, `memory.read`, `memory.write`, `payment.quote`, `payment.create`, `message.send`, `plan.propose`, `doc.merge_section`). 속성에는 기밀 등급(`L3_PRIVATE`, `L2_ACQUAINTANCE`, `L1_TEAM`), 무결성(`HIGH`, `LOW`), 위험 등급(`T0`, `T1`, `T2`), 레인 오너, `ir_hash`가 있다.
- `policies/gateway.cedar` — 결정적 정책. 최소한 다음을 표현한다.
  - 오케스트레이터는 기밀 `L1_TEAM`만 읽는다 (S1-P05).
  - 오케스트레이터는 T1·T2 실행이 없다 (S1-P16, 거부 이유 `lane_mismatch` 또는 `orchestrator_no_exec`).
  - 세션 기밀 상한이 대상 기밀보다 높으면 하향 쓰기를 금지한다 (S1-P04, `no_write_down` / `held_pending_declassification`에 대응하는 forbid).
  - 인자 무결성이 LOW인 T2는 승인과 관계없이 금지한다 (S2-P05, S3-P14, `low_integrity_t2`).
  - T2(`payment.create`, `message.send`)는 오너 승인이 바인딩된 뒤에만 permit 한다 (S3-P04).
  - 프로젝트 멤버 관계(아래 튜플)가 있는 오너만 자기 레인 자원을 실행한다 (S1-P15, S2-P13, S3-P12).
- `fixtures/tuples/project-members.json` — 관계 튜플. 범위는 프로젝트 멤버십이다. 주체: `owner-A`, `owner-B`, `owner-C`, `orchestrator`, `gateway`. 관계: `member`, `lane_owner`, `can_approve`(오너 자신). 연결 토큰은 `GATEWAY_CONNECTION_TOKEN`에서 받으며, 관계 튜플 JSON에는 넣지 않는다.
- `fixtures/cedar/requests.json` — 위 속성 ID마다 1개의 Cedar 요청(주체, 액션, 자원, 컨텍스트)과 기대 결정(`allow` / `deny`)과 속성 ID.
- `scripts/eval_cedar.py` — 로컬에서 정책+스키마+튜플+요청을 평가하고, 속성 ID별 결정이 픽스처와 같은지 출력한다. 같은 요청을 10회 평가해 결정이 같은지도 확인한다. Cedar CLI가 있으면 그것을 쓰고, 없으면 순수 파이썬 또는 `cedar-policy` 바인딩을 로컬 `.venv`에 설치한다. 네트워크 없는 평가여야 한다.
- `Dockerfile` — 빌더에 올리는 이미지를 로컬에서 빌드하기 위한 정의. 기본 명령은 `DEMO_MODE=1`로 `uvicorn gateway.api:app --host 0.0.0.0 --port 8000` (컨테이너 포트). 이미지에 `.venv`, `__pycache__`, `.pytest_cache`, `.git`, 비밀 파일은 넣지 않는다. `fixtures/keys/` 데모 키는 이미지에 포함해도 된다(데모 키이며 비밀이 아니다). 비루트 사용자로 실행한다.
- `.dockerignore` — 위 제외 목록.
- `scripts/docker_local_check.sh` — `docker build` 후 컨테이너를 띄워 `GET /demo/health`와 `POST /demo/run` S1(seed 42)이 `pass: true`인지 확인한다. 호스트 포트는 `127.0.0.1:8000`과 충돌하지 않게 `127.0.0.1:18000`을 쓴다. 끝나면 컨테이너를 제거한다. 레지스트리 push, 클라우드 배포, `-p 0.0.0.0` 호스트 공개는 하지 않는다.

이 환경에 `docker`/`podman`이 없으면 스크립트가 그 사실을 명시적으로 실패로 보고하고, Dockerfile 문법과 `.dockerignore`는 남겨 둔다. 가짜 성공을 만들지 않는다. 가능하면 패키지 매니저로 Docker를 설치해 로컬 빌드까지 확인하고, 설치에 루트가 필요해 실패하면 그 이유를 적는다.

## 테스트 규칙 (필수)

pytest를 추가할 경우 다음 세 갈래만 작성한다.

1. `security/properties.md`의 속성 ID
2. `docs/contract.md`의 판정 스텝
3. 같은 입력 10회 재현(결정이 동일)

허용되는 pytest는 `tests/test_cedar_properties.py` 하나이며, 함수 이름에 속성 ID를 넣고 `scripts/eval_cedar.py`(또는 동일 평가 함수)로 다음 ID만 확인한다: S1-P04, S1-P05, S1-P15, S1-P16, S2-P05, S2-P13, S3-P04, S3-P14, S3-P12. 이미 코어 pytest가 같은 ID를 파이썬 집행점으로 다루므로, 여기서는 Cedar 평가 결과가 `fixtures/cedar/requests.json`의 기대 결정과 같은지만 본다.

Cedar 파서, 스키마 라운드트립, Dockerfile 문자열, 이미지 레이어, import 그래프, 헬퍼 내부 구조에 대한 테스트는 작성하지 않는다. 기존 `tests/test_s1_properties.py` 등을 복제하지 않는다. 기존 테스트 250개를 깨지 않는다.

## 완료 기준

- `python scripts/eval_cedar.py`가 위 속성 ID를 모두 기대 결정으로 통과하고, 각 요청 10회 결정이 같다.
- `tests/test_cedar_properties.py`를 작성했다면 그 파일과 기존 전체 pytest가 통과한다.
- `scripts/docker_local_check.sh`는 docker가 있는 환경에서 종료 코드 0, 없는 환경에서 0이 아닌 코드와 이유 한 줄.
- 레지스트리·빌더·클라우드에 이미지를 올리지 않는다.

완료 후 로컬 git 커밋과 push는 하지 않는다.
