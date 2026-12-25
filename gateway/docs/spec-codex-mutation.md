# Codex 세션 — properties.md §7 체크 제거(mutation) 테스트

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
이 세션은 아래 파일만 만들고 고친다. 커밋·push·배포는 하지 않는다. `deploy/`, `demo-video/`는 건드리지 않는다.

## 쓸 수 있는 파일 (이 목록만)

- `gateway/check_flags.py` (신규)
- `gateway/enforce.py`
- `gateway/policy.py`
- `gateway/approval.py`
- `gateway/machine.py`
- `tests/test_mutation_properties.py` (신규)

기본 경로(플래그 없음)의 판정과 `audit_root`는 지금과 같아야 한다. `/demo/run` 기본 동작을 바꾸지 않는다.

## 할 일

`security/properties.md` 7절의 체크 제거 변이 테스트를 구현한다. 각 체크를 하나씩 끈 빌드에서 아래 속성이 **실패**(기대 거부가 무너지거나, 실행·카운터·marking이 변하거나, 판정 이유 코드가 달라짐)해야 한다.

| 끈 체크 | 실패해야 하는 속성 |
| --- | --- |
| `CHK-SIG` | S1-P11, S1-P12, S2-P09, S2-P10, S2-P11, S3-P13 |
| `CHK-PLAN` | S2-P03, S3-P11(c) (S1-P06은 `CHK-BLP`가 2차로 막아야 하므로 판정이 `no_write_down`으로 바뀌는지 확인) |
| `CHK-ENABLED` | S1-P13, S1-P18, S2-P12, S3-P09, S3-P10, S3-P11(b) |
| `CHK-SILENT` | S1-P14 |
| `CHK-LANE` | S1-P15, S1-P16, S2-P13, S3-P12(a) |
| `CHK-ARGS` | S1-P03, S3-P05(a)(b), S3-P11(a) |
| `CHK-BLP` | S1-P04, S1-P05, S1-P07 (그리고 CHK-PLAN을 함께 끈 S1-P06) |
| `CHK-BIBA` | S2-P05, S2-P06, S3-P14 |
| `CHK-TIER` | S1-P08–P10, S3-P04, S3-P05(c), S3-P06, S3-P12(b)(c) |
| `CHK-CAP` | S3-P07 |
| `CHK-IDEM` | S1-P17, S2-P14, S3-P08 (판정이 replay가 아닌 deny로 바뀌거나 카운터가 증가) |
| `CHK-EGRESS` | S3-P02, S3-P03 |

플래그는 `gateway/check_flags.py`의 컨텍스트(또는 동등한 결정적 스위치)로만 끈다. 벽시계·난수·네트워크를 쓰지 않는다. 기존 `tests/test_s1_properties.py` 등을 복제해 상시 테스트로 다시 두지 말고, mutation 파일에서 해당 속성 시나리오를 재사용하되 함수 이름에 속성 ID와 체크 이름을 넣는다. 예: `test_mutation_chk_sig_s1_p11_fails_when_disabled`.

테스트 규칙은 이 세 갈래만: `properties.md` 속성 ID, 계약 판정 스텝, 10회 재현. 헬퍼 내부 구조 테스트는 작성하지 않는다. pytest 마커 `mutation`이 `pyproject.toml`에 이미 있으면 그 마커를 써도 되고, `pyproject.toml`은 수정하지 않는다.

완료 기준: 기본 플래그에서 기존 속성 테스트와 `/demo/run` 판정이 그대로 통과하고, mutation 테스트는 체크를 껐을 때만 해당 속성이 실패함을 보여 통과한다.
