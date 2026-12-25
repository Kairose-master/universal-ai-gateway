# 하네스+광장 통합 시연 설계 메모 (r22, 2026-12-04 12:40 KST)

작성: dev-lead 대행. 동결은 2026-12-09, 통합 확인 기한은 12/7 24:00 KST다. 기한까지 통합이 안 되면 소유자에게 보고한다.

## 1. 목표 흐름 하나

심사위원이 빌더의 데모 표면에서 재현 모드로 광장 시나리오 19단계를 진행한다.

1. 하네스 화면에서 주인 A·B·C가 각자 AI 비서를 SDK 어댑터로 꽂는다(기존 `sdk/assistant_adapters` 재사용).
2. 꽂힌 비서가 광장(M9 메시, 3주인)에 들어가 프로필을 올리고 다른 주인 비서와 모임 제안을 주고받는다.
3. 각 주인이 자기 쪽에서 확인 서명을 한 뒤에만 실행된다. 확인 전에는 제안이 대기 상태이고, 한 주인이 빠지면 실행이 거부된다.
4. 감사 기록이 한 화면에 보인다. 노드 체인 검증 결과와 교차 연결 수를 함께 보인다.

같은 입력이면 같은 결과가 나온다(시드 42, 시각·무작위 없음, 두 번 실행한 JSON이 바이트까지 같다).

## 2. 원칙

- 새 기능은 최소로 한다. 게이트웨이(`gateway/gateway`)는 고치지 않는다. 고쳐야 하면 중단하고 보고한다(변이 검사가 필요해진다).
- 기존 조각만 잇는다: `sdk/assistant_adapters`(어댑터, 레지스트리, 가짜 전송), `mesh/meetup.py`와 `mesh/scenarios/m9_plaza.py`(M9 단계와 다중 서명), `mesh/verify_audit.py`(체인 검증), `web/mesh`(광장 화면 조각), `deploy/builder_app.py`(빌더 경계).
- 보안 속성을 약화하지 않는다. 등급(L1·L3)과 오염 전파, 서명 검증, 주인 확인 서명, No Write Down, 서명 누락 거부의 판정은 기존 코드가 낸 값을 그대로 쓴다. 새 코드가 판정을 대신 계산하거나 우회하지 않는다. 확인은 해당 주인의 서명이 있을 때만 진행한다.
- 공용·감사·화면·로그에는 개인 원문이 나오지 않는다(기존 M9의 0건 검사 유지).
- 시험은 속성 ID나 재현성에 묶인 것만 둔다.
- 변이 검사는 브리프에서 직접 돌리지 않는다.

## 3. 모듈과 인터페이스 계약

통합 시연은 아래 경계를 거쳐 병합된 모듈로 진행한다. 단계별 클릭 순서와 운영 명령은 [운영자 안내서](harness-plaza-operator-guide.md)에 있다.

### 3.1 SDK 꽂기 (`sdk/assistant_adapters/plaza_attach.py`, 새 파일)

- `ATTACHABLE`: 꽂을 수 있는 어댑터 이름의 정렬된 튜플(레지스트리에서 가져온다).
- `attach_record(owner: str, adapter: str) -> dict`: 가짜 전송으로 어댑터를 만들고 `{"owner", "adapter", "adapter_class", "attach_hash"}`를 낸다. `attach_hash`는 정렬된 JSON의 SHA-256이다. 키 값을 읽거나 출력하지 않는다. 모르는 어댑터나 모르는 주인은 `ValueError`(문구는 원인 한 문장).
- `propose_for(owner: str, adapter: str, slot: str) -> dict`: 그 어댑터가 모임 제안 의도를 만드는 결정적 결과(의도 요약 해시 포함).

### 3.2 코어 단계기 (`mesh/harness_plaza.py`, 새 파일)

- `class HarnessPlazaRun(workdir, seed=42, owners=3)`.
- `state() -> dict`: `{"run_id", "seed", "owners", "attached": {owner: attach_record}, "steps": [{"n", "label", "kind", "status": "done|ready|waiting_confirm|blocked", "confirm_by": owner|null}], "next": n|null, "done": bool}`. 키 순서와 값이 결정적이다.
- `attach(owner, adapter) -> dict`: 세 주인이 모두 꽂기 전에는 `advance`가 `blocked`다.
- `advance() -> dict`: 확인이 필요 없는 다음 단계들을 실행하고, 주인 확인이 필요한 단계에서 멈춘다. 결과는 단계 목록과 판정.
- `confirm(owner) -> dict`: 대기 중인 단계의 `confirm_by`가 그 주인일 때만 그 주인의 서명으로 진행한다. 다른 주인이면 `{"ok": false, "reason": "not_your_confirmation"}`이고 상태는 변하지 않는다.
- `audit_dir() -> Path`: 감사 기록이 있는 묶음 디렉터리.
- 세 주인 구성은 `mesh/scenarios/m9_plaza.py`의 STEPS 1~18을 실행한 뒤 19단계에서 비서 B의 공용 항목 철회 요청을 실행한다. 단계 15는 `missing_owner_signature`, 17·18은 `no_write_down`, 19는 `not_owner`로 모두 HTTP 403이다. 거부로 끝난 단계의 상태는 `done`이다.
- CLI는 `python -m mesh.harness_plaza --dir DIR --auto --json`이다. `DIR`에 새 실행 디렉터리 경로를 주면 세 주인의 연결과 확인을 포함한 19단계 결과를 낸다. 같은 입력을 별도 디렉터리에서 실행하면 JSON 바이트가 같다.

### 3.3 감사 한 화면 자료 (`mesh/harness_audit.py`, 새 파일)

- `rows(directory: Path) -> list[dict]`: 모든 노드 체인의 레코드를 `(chain 순서 번호, 노드, seq)` 순으로 합쳐 `{"n", "node", "seq", "actor", "op", "decision", "reason", "hash8", "peer8"}` 행으로 낸다. 개인 원문과 서명값, 토큰은 포함하지 않는다.
- `summary(directory) -> dict`: `mesh.verify_audit.verify_dir` 결과를 요약해 `{"ok", "nodes": {노드: 루트 앞 16자}, "links", "rows"}`로 낸다.
- 감사 CLI는 위 실행 디렉터리를 받는 `python -m mesh.harness_audit DIR --json`이다. JSON에는 `rows`와 `summary`가 있으며, 완료 실행 요약은 `ok: true`, 교차 연결 17개, 55행이다.

### 3.4 하네스 API (`web/harness/api.py`, 새 파일)

- `handle(method: str, path: str, body: bytes, store) -> tuple[int, dict, bytes]`: 표준 라이브러리만 쓰는 순수 라우팅 함수. `store`는 `HarnessPlazaRun`을 하나 쥐는 객체다.
- 경로: `GET /plaza/`(화면), `GET /plaza/static/<파일>`, `GET /plaza/api/state`, `POST /plaza/api/attach {"owner","adapter"}`, `POST /plaza/api/advance`, `POST /plaza/api/confirm {"owner"}`, `GET /plaza/api/audit`, `POST /plaza/api/reset`.
- JSON 응답은 키를 정렬한다. `GET /plaza/api/state?mode=details`는 비서 모드를 포함한다. `POST /plaza/api/run`으로 실행과 모드를 새로 설정하고, `GET /plaza/api/presentation`으로 공개 단계와 공용 메모리 자료를 읽는다. `GET /plaza/api/export`는 내보내기, `GET /plaza/api/verify`는 검증 결과에 쓴다. 잘못된 JSON은 400, 모르는 경로는 404, 허용하지 않은 메서드는 405다. 본문 상한은 4096바이트다.
- 별도 서버 `web/harness/server.py`(루프백 전용, `--check` 지원)와 빌더가 같은 `handle`을 쓴다.

### 3.5 화면 (`web/harness/static/index.html`, `harness.js`, `harness.css`)

- `하네스 광장` 상단의 `비서` 선택에서 `재현(기본)`을 유지한다. `주인` 카드에서 어댑터를 골라 `꽂기`를 누른다. `단계`는 현재 단계와 판정 배지를 표시한다. 같은 영역의 `광장`에는 아바타와 `연출 속도`가 있다. 확인이 필요하면 `⏳ 확인 대기` 카드에서 차례인 주인의 버튼이 켜진다. `하네스 공용 메모리`에는 게시된 요약이 보인다. 왼쪽 `감사`에서 표와 체인 검증 요약을 확인하고 `감사 필터`로 노드와 판정을 고른다.
- 위 3.4의 경로만 호출한다. 키보드로 모든 조작이 된다. 상태 텍스트가 색에만 의존하지 않는다.

### 3.6 빌더 연결 (`deploy/builder_app.py`)

- 데모 표면에서 `/plaza/*`를 3.4의 `handle`로 넘긴다. 기존 경로 허용 목록, 본문 상한, Host 규칙, 405·404 응답은 그대로 둔다. `/plaza/*`는 데모 표면에서만 열고 `mcp` 표면에서는 404다.
- 이미지에 `mesh`, `web/harness`, `sdk` 필요한 파일이 들어가는지 점검하고, 빠지면 Dockerfile의 복사 목록에만 줄을 더한다. 이미지 파일 목록 규칙(시험 파일 0개, 비밀 이름 파일 0개)은 유지한다.

## 4. 브리프 분할과 파일 소유

| 브리프 | 라벨 | 파일 | 속성 |
| --- | --- | --- | --- |
| q730 코어 단계기 | codex | `mesh/harness_plaza.py`, `mesh/tests/test_harness_plaza.py` | LIVE-P571 |
| q731 SDK 꽂기 | codex | `sdk/assistant_adapters/plaza_attach.py`, `sdk/tests/test_plaza_attach.py` | LIVE-P572 |
| q732 하네스 API와 서버 | codex | `web/harness/__init__.py`, `api.py`, `server.py`, `web/harness/tests/__init__.py`, `test_api.py` | LIVE-P573 |
| q733 빌더 연결 | codex | `deploy/builder_app.py`, `deploy/tests/test_builder_plaza.py`, Dockerfile 복사 줄 | LIVE-P574 |
| q734 감사 자료와 재현 | grok | `mesh/harness_audit.py`, `mesh/tests/test_harness_audit.py`, `scripts/harness_plaza_repro.sh` | LIVE-P575 |
| q735 화면 | grok | `web/harness/static/*`, `web/harness/tests/test_ui.py` | LIVE-P576 |

겹치는 파일은 `security/properties.md`뿐이고, 병합 때 합집합으로 푼다. 병합 뒤 통합 시험과 빌더 점검(`deploy/endpoint_check.py`에 `/plaza/*` 행)은 후속 브리프로 한다.

## 5. 재현성 규칙

- 시드 42, 시각·UUID·무작위 없음. 포트는 인자나 비어 있는 로컬 포트를 쓰되 출력과 감사 기록에 포트 번호를 넣지 않는다.
- 같은 입력의 두 번 실행(`state`, `advance` 결과, 감사 행, 요약)이 바이트까지 같다.
- 띄운 자식 프로세스는 자기 PID만 종료한다.

## 6. 녹화 순서표 초안 (장면 12 후보, 장면 09–11 뒤)

장면 09–11(M9 광장 3주인)을 다시 녹화한 뒤에 넣는 통합 장면이다. 길이 약 3분.

| 단계 | 화면 | 동작 | 기대 | 판정 기준 |
| --- | --- | --- | --- | --- |
| H-0 | 사전 점검 | `bash deploy/run_local.sh plaza --port 8766`으로 기동한 뒤 `python -m deploy.endpoint_check --base http://127.0.0.1:8766 --surface demo --extra --plaza`를 실행 | `/plaza/`와 API가 응답한다 | 점검 행 전부 통과 |
| H-1 | 하네스 광장 | `비서`의 `재현(기본)`을 확인하고 주인 A·B·C의 어댑터를 `꽂기` | `꽂힘` 배지에 연결 해시 앞 8자가 보인다 | 세 주인이 꽂힌 뒤 `실행`이 켜진다 |
| H-2 | 단계·공용 메모리 | `실행` 뒤 `다른 주인이 대신 확인 시도` | 단계 3에서 주인 A가 대기하고 `not_your_confirmation`이 표시된다 | 공용 프로필 0건, 단계 3 확인 대기 유지 |
| H-3 | 확인 카드 | A 확인 → 실행 → B 확인 → 실행 → C 확인 | 단계 3·6·9에서 프로필이 하나씩 게시된다 | 공용 메모리에 프로필 3건 |
| H-4 | 모임 제안 | 실행 뒤 A→B→C 확인 | 단계 13에서 세 주인의 확인을 거쳐 모임 제안이 올라간다 | 공용 메모리 4건 |
| H-5 | 서명 누락 거부 | 실행 뒤 A→B 확인 | 단계 15에 `✕ 거부` 표시 | `missing_owner_signature` |
| H-6 | No Write Down 거부 | 실행 뒤 A→B→C 확인 | 단계 17·18에 `✕ 거부` 표시 | `no_write_down` |
| H-7 | 공용 항목 철회 거부 | 실행 | 단계 19에 `✕ 거부` 표시 | `not_owner`, 공용 메모리 4건, 실행 완료 |
| H-8 | 감사 | 왼쪽 `감사`를 열어 감사 표와 노드 루트 확인 | `체인 검증 ✓ 허용`, 교차 연결 17개, 55행 | 거부 사유와 다섯 노드 루트가 보인다 |
| H-9 | 재현 | `bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK` | 두 실행의 JSON 바이트 일치 |
