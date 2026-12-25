보안 감사 대상

## 변경 파일

- `handoff/memory-split/rehearsal-s1-s3.md`
- `handoff/q542-report.md`

코드, 시험, 핀은 그대로다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다. 이 커밋은 `integration/r21`과 `feat/r21-multihost`의 팁이고 `21e0aaf`의 후손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q542`, 브랜치는 `q542-rehearsal-s1-s3-three-runs`이다. push하지 않았다.

[리허설 기록](memory-split/rehearsal-s1-s3.md)은 저장소 루트에서 `gateway.demo.run(시나리오, 42)`를 S1, S2, S3마다 세 번 실행한 결과다. `README.md` 시나리오 런 명령 표의 런 이름은 M3 회의 결정부터 감사 루트 대조까지이고, 그 이름에 S1, S2, S3는 없다. 같은 파일 앞부분의 공식 시나리오 명령인 `scripts/repro_10x.sh`와 `scripts/ci_audit_roots.py`가 이 호출을 쓴다. 시드는 42다. 아홉 행의 종료 코드는 0이다. 시나리오 안 세 번의 전체 감사 루트는 서로 같고, `scripts/ci_audit_roots.py`의 `ROOTS 3/3 match`가 출력한 루트와 같다. S1은 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`, S2는 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`, S3은 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`이다. 앞 16자는 각각 `sha256:27183bff0`, `sha256:5a57d1621`, `sha256:3f48bae76`이다.

토큰 표는 저장소 밖 합성 파일이고 확인 뒤에 지웠다. `/workspace/kakao-gateway-secrets`는 읽지 않았다. 긴 수명 프로세스는 남기지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 세 번 실행의 감사 루트 일치는 위 아홉 번 실행과 `scripts/ci_audit_roots.py`로 확인했다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. 측정된 루트는 q94 핀과 같다. `gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 코드·시험 변경이 없어 `pytest`와 `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

리허설 기록 커밋은 `25c142cb0495e4e6fb6aedfd4b5c23bdf87c2f17`이다.
