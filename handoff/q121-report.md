# Q121 채팅 UI용 게이트웨이 읽기 API

- 브랜치 `feature/chat-ui-api`
- 기준 SHA `22d60353c9d8fe33e7ea3e1e6ed9b2cc2ce958a5`
- 구현 SHA `29656284e10999fddef2b731f641ed952235eae1`

## 공개 API

| 시그니처 | 반환과 동작 |
| --- | --- |
| `gateway.demo.session_view(scenario: str, seed: int = 42, *, stop_at_pending: bool = True) -> dict[str, Any]` | 행위자별 BLP·Biba 등급과 taint, T2 및 기밀 해제 대기, 최근 감사 레코드 최대 8개, 실행 결과를 반환한다. 기본 조회 시점은 첫 T2 대기이며, T2 대기가 없는 시나리오는 실행 종료 시점을 반환한다. |
| `PendingStore.pending_snapshot(self) -> list[dict[str, str]]` | 전이 ID와 행동 해시 순으로 현재 저장된 대기의 도구, 전이 ID, 행동 해시, 리소스 오너, 종류를 반환한다. 각 항목은 JSON으로 직렬화할 수 있다. |
| `gateway.demo.run(scenario: str, seed: int = 42, *, demo_mode: bool \| None = None, detector_enabled: bool = True, stop_at_pending: bool = False) -> tuple[dict[str, Any], Gateway]` | 기본 호출은 시나리오를 끝까지 실행한다. 정지 옵션은 첫 `pending_owner_approval`에서 멈춘다. 응답의 `pending_t2`는 실행 종료 시점의 대기 목록이다. `pass`는 전체 시나리오의 완료 및 기대 결과 충족을 표시한다. `demo_mode=True`는 연결 토큰 표 없이 실행한다. |

`trace.records`에 `actor_id`, `risk_tier`, `labels`, `session_taint`를 추가했다. 채팅 UI는 공개 세션 뷰를 사용하며 승인 카드를 조회 전용으로 표시한다.

## q94 감사 루트

각 행을 새 실행으로 3회 재현했다. 공식 데모는 seed 42를 사용했고 LIVE e2e는 매회 임시 설정으로 실행했다.

| 감사 루트 | 일치 | SHA-256 |
| --- | --- | --- |
| S1 v3 | 3/3 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S2 v3 | 3/3 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S3 v3 | 3/3 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| 기본 e2e `audit_root` | 3/3 | `sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374` |
| 보증 e2e `audit_root` | 3/3 | `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006` |
| 기본 e2e `flow_audit_root` | 3/3 | `sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225` |
| 보증 e2e `flow_audit_root` | 3/3 | `sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee` |
| pay-ext `audit_root` | 3/3 | `sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0` |

## 검증

- 게이트웨이 전체 pytest 677개가 통과했다. 지정 가상환경에 `pytest-xdist`가 없어 직렬로 실행했다.
- 연결 토큰 표 없이 실행한 `web/chat/tests` 5개가 통과했다. 승인 카드의 읽기 전용 마크업과 재현성을 확인했다.
- q94 감사 루트 24개 비교가 모두 일치했다.
- gitleaks 전체 참조 이력과 작업 트리 검사에서 검출 0건이었다.
- `git diff --check`가 통과했다.
