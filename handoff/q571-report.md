보안 감사 대상

| 변경 파일 | 감사자가 볼 지점 |
| --- | --- |
| `gateway/tests/test_audit_request_pins.py` | 감사 스크립트를 두 번 실행해 같은 시드에서 S1~S3 루트가 일치하는지 확인한다. 요청서의 16자 접두사와 P23 재현 블록을 대조하며 누락 시 적어야 할 값을 표시한다. |
| `handoff/security-audit-r22-request.md` | P23 재현 블록의 `expected`와 `actual`을 워크플로 핀 `9099738853ecf514800854c5ce651bdd1b120076`으로 갱신했다. 뒤에 인용된 두 실행 로그에는 당시 값이 남아 있다. |
| `security/properties.md` | 핀 일치와 같은 시드 재현성을 LIVE-P491로 정의했다. |
| `handoff/q571-report.md` | 기준, 검증 결과와 구현 커밋을 기록한다. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `4fd436b698fed5f049c034497a77e7f49537c9ca`였다. `feat/r21-multihost`도 같은 커밋이었다.

새 시험, 문서 속성 ID 시험 두 파일, 기존 M1 재현 시험은 지정된 가상환경에서 `-q -n 4`로 통과했다. 임시 사본에서 P23 `expected`와 S2 핀을 하나씩 지워 각각 요청서에 값을 적으라는 실패 메시지를 확인했다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

P23 워크플로는 `HEAD:gateway` 트리 전체를 고정한다. 새 시험을 추가하면 이 트리 해시가 바뀌므로 P23 게이트에는 워크플로 핀 갱신이 필요하다. 공식 S1~S3 핀과 M1 핀은 그대로다.
새 시험이 포함된 `gateway` 트리 해시는 `0ae55dff620a5b8e002b1919a6182fe7553dec23`이다.

`scripts/ci_gate.sh --only pytest`는 1,502건 통과, 1건 건너뜀으로 종료했다. 구현 커밋에서 `scripts/ci_gate.sh --only p23`를 실행해 트리 불일치로 실패하는 것을 확인했다.

구현 커밋은 `df19db794f931a72ff7d9915b7cae90aa740d351`이다.
