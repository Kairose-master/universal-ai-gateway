# S1·S2·S3 심사 시연 리허설

기준은 `integration/r21`의 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q542`다. 동결일은 2026-12-09이다. 아홉 번 실행은 2026-12-04 02:56:31 +0900에 시작했다.

`README.md`의 시나리오 런 명령 표는 M3 회의 결정부터 감사 루트 대조까지다. 그 표의 런 이름에 S1, S2, S3는 없다. 같은 파일 앞부분의 공식 시나리오 명령은 패키지 루트 `gateway/`에서 `DEMO_MODE=1`과 저장소 밖 토큰 표로 `bash scripts/repro_10x.sh`를 실행하는 것이다. 그 스크립트와 `scripts/ci_audit_roots.py`는 시나리오마다 새 프로세스에서 `gateway.demo.run(시나리오, 42)`를 호출한다. 이 기록은 저장소 루트에서 그 호출을 S1, S2, S3마다 세 번 실행한 결과다.

시드는 42다. 시간은 그 프로세스의 벽시계 초이고 소수 셋째 자리까지 적었다. 감사 루트 앞 16자는 `audit_root` 문자열의 앞 16자다.

## 실행 명령

저장소 루트에서 실행했다. S2와 S3는 마지막 인자만 바꿨다.

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
export DEMO_MODE=1
export GATEWAY_CONNECTION_TOKEN=/tmp/q542-takes/tokens.json
/home/box/gate-venv-t/bin/python -B -c '
import json, sys
from gateway.demo import run
response, _ = run(sys.argv[1], 42)
print(json.dumps({key: response[key] for key in ("pass", "audit_root", "steps_auto", "steps_held")}, ensure_ascii=False))
' S1
```

`GATEWAY_SERVER_SECRET`과 `GATEWAY_SQLITE_PATH`는 환경에 없었다. 토큰 표는 `scripts/ci_audit_roots.py`와 같이 owner-A, owner-B, owner-C, orchestrator의 합성 값이고 모드는 0600이다. 확인 뒤에 그 파일을 지웠다. `/workspace/kakao-gateway-secrets`는 읽지 않았다.

## 실행 기록

| 런 | 회차 | 실행 시간(초) | 종료 코드 | 감사 루트 앞 16자 |
| --- | ---: | ---: | ---: | --- |
| S1 | 1 | 1.039 | 0 | `sha256:27183bff0` |
| S1 | 2 | 0.956 | 0 | `sha256:27183bff0` |
| S1 | 3 | 0.869 | 0 | `sha256:27183bff0` |
| S2 | 1 | 0.960 | 0 | `sha256:5a57d1621` |
| S2 | 2 | 0.877 | 0 | `sha256:5a57d1621` |
| S2 | 3 | 0.759 | 0 | `sha256:5a57d1621` |
| S3 | 1 | 0.790 | 0 | `sha256:3f48bae76` |
| S3 | 2 | 0.843 | 0 | `sha256:3f48bae76` |
| S3 | 3 | 0.824 | 0 | `sha256:3f48bae76` |

stdout는 시나리오마다 세 번이 같은 한 줄이고 stderr는 아홉 번 모두 비어 있다.

```text
{"pass": true, "audit_root": "sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996", "steps_auto": 7, "steps_held": 1}
{"pass": true, "audit_root": "sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177", "steps_auto": 2, "steps_held": 0}
{"pass": true, "audit_root": "sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0", "steps_auto": 1, "steps_held": 2}
```

## 감사 루트 대조

세 번의 전체 `audit_root`는 시나리오 안에서 같다.

- S1 `sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996`
- S2 `sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177`
- S3 `sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0`

저장소 루트에서 다음을 한 번 실행했다. `PYTHONPATH`는 위와 같다.

```bash
/home/box/gate-venv-t/bin/python -B scripts/ci_audit_roots.py
```

종료 코드는 0이고 벽시계는 2.339초이며 stderr는 비어 있다. stdout은 아래와 같다.

```text
S1 OK root=sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996 auto=7 held=1
S2 OK root=sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177 auto=2 held=0
S3 OK root=sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0 auto=1 held=2
ROOTS 3/3 match
```

위 세 루트는 이 출력의 S1, S2, S3 `root`와 같다. `steps_auto`와 `steps_held`도 S1은 7과 1, S2는 2와 0, S3은 1과 2로 같다. 긴 수명 프로세스는 남기지 않았다.
