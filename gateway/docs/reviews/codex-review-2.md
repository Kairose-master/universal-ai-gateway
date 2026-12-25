# Case C 도구 및 엔드포인트 워치 독립 리뷰

- 검토일 2026-12-01 (Asia/Seoul)
- 범위 `원본 저장소 SHA (gateway, commit): 99ee7e3..원본 저장소 SHA (gateway, commit): b6330dc` (요청 범위에 따라 시작 커밋 자체도 포함). `원본 저장소 SHA (gateway, commit): 99ee7e3`, `원본 저장소 SHA (gateway, commit): 4157258`, `원본 저장소 SHA (gateway, commit): b6330dc`의 변경과 HEAD의 동작을 대조했다.
- 브랜치 `codex-review-99ee-b633`
- HEAD `원본 저장소 SHA (gateway, commit): b6330dc397e7047fd04d3b6e00416f9676befcae`

| ID | 심각도 | 주제 | 발견 사항 |
| --- | --- | --- | --- |
| CR2-01 | High | CHK-BLP | 쓰기 판정에서 입력으로 받은 세션 taint를 누락했다. 수정 완료. |
| CR2-02 | High | 워치 토큰 출력 | 감사 루트 불일치 출력과 HTTP 디버그 로그에 반사된 자격증명이 남을 수 있었다. 수정 완료. |
| CR2-03 | Medium | 데모 키 신뢰 | 신뢰 설정에 명시한 픽스처 키를 다른 16진수 표기로 넣으면 공용 레지스트리의 비데모 필터가 놓친다. |
| CR2-04 | Medium | CHK-IDEM | 모의 커넥터는 같은 키에 다른 요청이 들어와도 이전 결과를 재생한다. |
| CR2-05 | Low | 배포 문서 SQLite | 연결 초안은 MCP의 파일 요구 사항을 반영하고, 배포 환경 변수 표는 비데모에서만 필수라고 적는다. |
| CR2-06 | Low | 연결 예시 셸 문법 | 꺾쇠 자리표시자를 인용하지 않아 그대로 실행하면 셸이 리디렉션으로 해석한다. |
| CR2-07 | Info | CHK-SIG·Case C 구성 | 서명 검증과 감사 체인 검사는 공용 구현을 사용하며 워크플로가 상태와 판정 순서를 관리한다. |
| CR2-08 | Info | 워치 요청 및 연결 계약 | 워치는 공식 요청 네 건을 보내며 캐시 응답도 마지막 데모 상태를 갱신한다. |

## CR2-01 · 쓰기 판정의 세션 taint 누락

HEAD의 `labels_check`는 `session_taint`를 복원해 결과에 돌려주면서 쓰기 판정에는 `label`만 넘겼다. 따라서 L3 읽기에서 나온 taint를 전달해도, 인자 레이블과 목적지가 L1이면 `ok`가 나왔다. 전체 게이트웨이는 세션 taint와 인자 레이블을 조인한 다음 흐름을 판정한다. 계획 내 쓰기에서는 기밀해제 승인 대기로 이어질 수 있다. 근거는 HEAD의 `gateway/portable.py:29–48`, `gateway/enforce.py:616–650`, `gateway/policy.py:194–224`다.

수정 후 래퍼가 두 레이블을 조인해 `write_reason`에 넘긴다. 집중 검사에서 L3 taint의 L1 쓰기는 `no_write_down`, LOW taint의 HIGH 제자리 쓰기는 `no_write_up`이었다. taint를 생략한 L1 쓰기는 `ok`였다. 리뷰 직후 `docs/case-c-port.md`의 쓰기 입력 설명을 이 조인 동작에 맞췄다. 근거는 수정본 `gateway/portable.py:29–49`, `docs/case-c-port.md`, `gateway/labels.py:26–31,73–78`이다.

## CR2-02 · 워치의 자격증명 출력 경로

HEAD는 서버가 준 `audit_root`를 문자열로 바꿔 앞부분을 표준 출력에 붙였다. 서버가 요청의 Bearer 값을 응답에 반사하면 길이에 따라 일부 또는 전부가 노출될 수 있었다. HTTP 전송 디버그 로그는 응답 헤더도 기록할 수 있다. 비ASCII 토큰으로 헤더 생성이 실패하면 기존 예외 처리 범위를 벗어나 traceback이 출력됐다. 근거는 HEAD의 `scripts/endpoint_watch.py:32–39,60–89`와 설치된 `httpcore/_trace.py:38–66`이다.

수정본은 고정된 불일치 코드와 요청 실패 시 예외 클래스명만 출력하며, 요청 중 로깅을 억제한 뒤 기존 설정을 복원한다. `httpx.MockTransport`로 반사 응답, 디버그 로깅, 비ASCII 헤더 오류를 검사해 표준 출력·표준 오류에서 임시 표식이 검출되지 않음을 확인했다. 근거는 수정본 `scripts/endpoint_watch.py:38–66,70–91`이다.

## CR2-03 · 픽스처 공개키 문자열 비교

`plan_verify`는 `demo_mode=False`, `use_env=False`로 기본 신뢰 범위를 설정한다. 공식 서명 번들은 기본 설정에서 `bad_signature`, 명시적 데모 모드에서 `ok`였다. 다만 공용 `KeyRegistry`는 비데모 픽스처 키를 원본 문자열로 비교하고 Ed25519 검증은 16진수 바이트로 변환한다. 신뢰 설정에 같은 공개키의 대문자 표기를 직접 등록하면 레지스트리에 남는 것을 공개키만으로 확인했다. 전체 게이트웨이도 같은 레지스트리를 쓰며, Case C 문서는 신뢰 설정을 빌더가 관리하도록 지정한다. 근거는 `gateway/portable.py:56–66` (HEAD), `gateway/crypto.py:103–122,139–154,214–227`, `gateway/enforce.py:165–168`, `docs/case-c-port.md:25–27`이다.

## CR2-04 · 같은 키의 다른 행동을 재생

전체 게이트웨이는 런과 행위자로 키를 조회하고 레인·행동 해시를 대조해 불일치 시 `idempotency_conflict`를 반환한다. Case C는 상태 스냅샷을 이어받아 모의 커넥터의 키 조회를 그대로 쓴다. 같은 캘린더 키에 다른 슬롯을 보내는 집중 검사에서 최초 결과를 `idempotent_replay`로 받았고 카운터는 유지됐다. 스냅샷 생략·롤백이나 분기 간 동시 실행을 막는 저장소는 워크플로의 책임이다. 근거는 `gateway/enforce.py:449–466,522`, `gateway/persist.py:71–81`, `gateway/portable.py:81–107` (HEAD), `gateway/connectors.py:66–83,131–139`, `docs/case-c-port.md:33–43`이다.

## CR2-05 · MCP 파일 요구 사항과 배포 요약

두 MCP 전송 방식은 `prepare_gateway`에서 일반 `Gateway`를 만들고, 해당 생성자는 데모 모드에서도 SQLite 파일 경로를 요구한다. 연결 초안과 배포 §1.5는 이 규칙을 반영한다. 배포 §2의 필수 칸은 비데모 경로만 명시해 데모 MCP 구성에 혼동을 줄 수 있다. 공식 `/demo/run`은 별도 생성 경로에서 메모리 SQLite를 사용한다. 토큰 표 주입, stdio 단일 토큰, HTTP 요청별 Bearer와 401 규칙은 연결 초안과 배포 §1.4에 일치한다. 근거는 `docs/connection-info-draft.md:16–25,50–69`, `docs/deployment.md:39–60,74–85`, `adapters/mcp_server.py:83–100,164–176,217–237,261–268`, `gateway/enforce.py:143–156`, `gateway/demo.py:337–344`다.

## CR2-06 · 셸 자리표시자

로컬 MCP의 stdio 예시와 워치 실행 예시는 꺾쇠 자리표시자를 환경 변수 할당에 인용 없이 넣는다. 실행 전에 자리표시자를 치환해야 하며, 예시를 그대로 붙여넣으면 셸이 꺾쇠를 리디렉션으로 읽는다. 근거는 `docs/connection-info-draft.md:54–59,128–134`와 `scripts/endpoint_watch.py:2–4`다.

## CR2-07 · 검증 함수와 워크플로 경계

`Machine`은 생성 시 IR 해시와 레인별 오너 서명을 검증한다. `check_fire`는 이 결과를 전이 검사보다 우선한다. 집중 검사에서 미서명과 잘못된 IR 해시는 각각 `unsigned_plan`, `bad_signature`였다. 워크플로가 검증에 사용할 도구·인자·마킹을 넘겨야 하며, `check_fire`에서 `tool`을 생략하면 공용 `Machine`의 도구 대조도 생략된다. 전체 게이트웨이는 실제 호출 도구를 넘긴다. Case C에서 `mock_execute`는 이전 판정을 자체 조회하지 않으므로 빌더가 거부 분기에서 실행 호출을 차단해야 한다. 감사 래퍼는 앞선 레코드의 체인과 시나리오·시드를 확인하고 `AuditLog.append`로 필드를 검증한다. 기록할 판정과 기존 체인의 출처는 워크플로가 관리한다. 근거는 `gateway/portable.py:56–126` (HEAD), `gateway/machine.py:18–23,47–77`, `gateway/plan_ir.py:215–235`, `gateway/enforce.py:478–506`, `gateway/audit.py:35–49,74–103`, `docs/case-c-port.md:3–5,25–58`이다.

## CR2-08 · 공식 경로와 캐시 상태

워치는 `GET /demo/health` 1회와 S1·S2·S3 seed 42의 `POST /demo/run` 각 1회를 보낸다. 리디렉션은 따라가지 않는다. 요청 순서, 경로, 본문을 `httpx.MockTransport`에서 확인했다. 기본 데모 기동은 공식 캐시를 채우고, 캐시 히트는 응답 바이트를 재사용하면서 `/demo/state`가 읽는 프로세스 내 마지막 상태를 갱신한다. 콜드 캐시에서는 같은 공식 요청으로 메모리 캐시를 채울 수 있다. 연결 초안의 데모 기동, 인증 없이 호출하는 두 경로, 시나리오·시드 제한과 MCP 헬스 경로는 코드와 맞는다. 근거는 `scripts/endpoint_watch.py:38–65,80–82` (수정본), `gateway/api.py:79–126,155–181,192–223`, `adapters/mcp_server.py:217–237`, `docs/connection-info-draft.md:27–42,61–69,75–84`다.

## 검증 결과

- 요청된 전체 pytest 명령에서 **319 passed**.
- 0600 임시 토큰 표로 `gateway.demo.run(scenario, 42, demo_mode=True)`를 실행했다. 세 응답의 `pass`가 참이었고, 인프로세스 API의 공식 캐시 응답 바이트가 각 실행 결과의 직렬화와 일치했다. 검사 후 임시 표를 삭제했다.
- Case C 레이블, 서명, 멱등 재생, 감사 체인과 워치 요청 범위·출력을 집중 검사했다.
- `git diff --check` 통과.

| 시나리오 | 확인한 v3 `audit_root` |
| --- | --- |
| S1 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S2 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S3 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
