# Codex 세션 — properties.md §7 mutation 테스트 (테스트 전용, 재시도)

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
커밋·push·배포는 하지 않는다. `deploy/`, `demo-video/`는 건드리지 않는다.

앞 세션은 프로덕션 모듈에 검사 종료 스위치를 넣는 안을 거절했다. 이번 세션은 **pytest 프로세스 안에서만** 기존 함수를 monkeypatch하여, `security/properties.md` 7절의 공식 검증 방법(체크를 끄면 해당 속성이 실패하는가)을 구현한다. HTTP·환경 변수·데모 API로 검사를 끄는 경로는 만들지 않는다. 오너 승인 화면은 만들지 않는다.

## 쓸 수 있는 파일 (이 목록만)

- `tests/test_mutation_properties.py` (신규)

`gateway/enforce.py`, `policy.py`, `approval.py`, `machine.py` 등 프로덕션 파일은 수정하지 않는다. 기본 `/demo/run` 판정과 `audit_root`는 그대로여야 한다.

## 할 일

`pytest`의 `monkeypatch`로, 테스트 함수 범위에서만 해당 체크 함수를 통과(no-op 또는 always-allow)로 바꾼 뒤, 아래 속성이 실패(기대 거부 무너짐, 실행·카운터·marking 변화, 이유 코드 변화)하는지를 확인한다. 테스트는 그 실패를 assert하여 **통과**한다. 마커 `mutation`을 쓴다.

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
| `CHK-IDEM` | S1-P17, S2-P14, S3-P08 |
| `CHK-EGRESS` | S3-P02, S3-P03 |

함수 이름에 체크 이름과 속성 ID를 넣는다. 기존 `tests/test_s*_properties.py`를 수정하지 말고, 필요한 시나리오 준비 코드는 mutation 파일에서 재사용 또는 import 한다. 체크 함수를 식별하기 위해 프로덕션 소스는 읽기만 한다.

이 세 갈래 밖의 테스트는 작성하지 않는다. 기본 플래그(패치 없음)에서 기존 전체 pytest와 `/demo/run` 10회 재현이 그대로 통과해야 한다.
