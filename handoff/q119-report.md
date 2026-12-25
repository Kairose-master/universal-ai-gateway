# q119 감사 내보내기와 실패 폐쇄

## 이미 있음 / 남은 것

- 이미 있음. q115가 병합된 기준에는 JCS JSONL append-only 싱크, 디스크 동기화, 재시작 복구, Ed25519 체크포인트와 체인 검증, 메모리 반영 전 싱크 훅이 있다.
- 남은 것. 내보내기 검증 진입점과 P67·P68 검증, 싱크 실패 정책과 P69 실행 차단 검증, 기준 루트 및 회귀 검증을 마무리한다.

## 커밋과 파일

- 기준 SHA `e9d2e5ecc3cf1c287e2e8eb28c4d4b190bb0f99a`.
- 구현 SHA `2f521b4ad21231f8bff04b659bc07c0426a92346`. 보고서는 구현 커밋 다음에 별도로 기록한다.
- `gateway/gateway/audit_file.py`에서 실패 후 후속 쓰기도 실패 폐쇄한다. `gateway/gateway/enforce.py`, `gateway/gateway/types.py`, `gateway/adapters/mcp_tools.py`는 실패를 `audit_sink_failed` 거부에 연결한다.
- `gateway/scripts/replay_audit_root.py`의 `verify`가 `gateway/scripts/verify_audit_file.py`를 재사용한다. 신뢰할 수 있는 메모리 루트를 `--expected-root`로 전달해 마지막 레코드 변조와 꼬리 삭제까지 검출한다. 체크포인트 간격이 기본값 100과 다르면 `--checkpoint-every`로 기록 시 간격을 지정한다.
- `gateway/tests/live/test_audit_persist.py`, `gateway/tests/live/test_external_mcp.py`에서 속성 P67–P69를 검증한다.

## 검증

- 전체 pytest `-n 4` 677개 통과. P67–P69 집중 실행 13개 통과.
- P67에서 파일의 체인을 검증해 계산한 루트가 메모리 루트와 일치했다.
- P68에서 중간 및 마지막 레코드 변조, 레코드 삭제 및 재배치, 꼬리 삭제가 모두 검증에 실패했다.
- P69에서 쓰기 실패 직후 호출과 재호출 모두 `audit_sink_failed`를 반환했다. 마킹, 메모리 루트, 디스크 파일이 유지됐고 외부 MCP 세션과 도구 호출은 각각 0회였다.
- 로컬 q115 재현 스크립트와 합성 자격 증명으로 q94 루트 8개를 각각 10회 대조했다.

| 감사 루트 | 일치 | SHA-256 |
| --- | --- | --- |
| S1 v3 | 10/10 | `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996` |
| S2 v3 | 10/10 | `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177` |
| S3 v3 | 10/10 | `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0` |
| 기본 e2e `audit_root` | 10/10 | `sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374` |
| 보증 e2e `audit_root` | 10/10 | `sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006` |
| 기본 e2e `flow_audit_root` | 10/10 | `sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225` |
| 보증 e2e `flow_audit_root` | 10/10 | `sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee` |
| pay-ext `audit_root` | 10/10 | `sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0` |

- 변이 검사 90개는 지정된 공유 락에서 대기 중이다.
- gitleaks 검출 0건. 추적 파일 스냅샷과 기준 이후 커밋을 각각 스캔했다.
- `git diff --check` 통과.

## 남은 문제

- 통합자가 P23 핀을 재계산한다.
- 소유 범위 밖의 `gateway/docs/contract.md`에 이전 설정 스위치와 사유 코드가 남아 있다.
- 외부 네트워크를 쓰지 않고 로컬 q115의 r12 기준 커밋에서 작업 사본을 만들었다.
