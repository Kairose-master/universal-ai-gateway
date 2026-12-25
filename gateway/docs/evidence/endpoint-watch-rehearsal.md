# endpoint_watch.py 리허설 기록

이 문서는 2026-12-01 22:40–22:53 KST (Asia/Seoul) 리허설 기록이다. 기록 이후 `gateway/types.py`의 `_parse_connection_token_env`는 값이 `{`로 시작하면 경로 검사 없이 JSON으로 파싱한다. 1.1절의 255바이트 실패는 그 시각 트리의 사실이다. 현재 동작은 `deployment.md`와 코드를 본다.

- 일시: 2026-12-01 22:40–22:53 KST (Asia/Seoul)
- 트리: `b6330dc397e7047fd04d3b6e00416f9676befcae` (브랜치 `watch-rehearsal`, 추적 파일 수정 0)
- 엔진: Docker 26.1.5+dfsg1, 호스트 Python은 기존 `.venv`(httpx 포함)
- 토큰 값·env-file 내용·`docker inspect` 결과는 이 문서에 넣지 않았다.

## 1. 서버 기동 (`docs/deployment.md` §4 경우 A)

이 트리로 이미지를 만들고 컨테이너 하나를 띄웠다. 호스트 `127.0.0.1:8000`은 다른 프로세스가 쓰고 있어 건드리지 않았다.

```
docker build --tag kakao-gateway-rehearsal:check <worktree>
docker run --detach --name kakao-gateway-rehearsal \
  --publish 127.0.0.1:18000:8000 \
  --user 1000:1000 \
  --mount type=bind,source=<operator secrets file>,target=/run/secrets/tokens.json,readonly \
  --env-file <0600 temp env-file under /tmp>
```

- 컨테이너 환경 변수 이름: `DEMO_MODE`(=1), `GATEWAY_CONNECTION_TOKEN`(컨테이너 안 경로 `/run/secrets/tokens.json`).
- env-file은 `umask 077`로 만들고 `docker run` 직후 지웠다. 명령줄에는 토큰 값이 없다.
- `GET /demo/health`는 `{"ok":true,"demo_mode":true}`를 돌려주었다(기동 약 3초 뒤).

### 1.1 첫 시도 실패: 인라인 JSON 토큰 표

`scripts/docker_local_check.sh`와 같은 방식(토큰 표를 한 줄 JSON으로 env-file에 넣음)으로 처음 띄웠고, 컨테이너가 기동 중 종료했다(Exited 1).

- 원인: `gateway/types.py` `_parse_connection_token_env`가 JSON 파싱 전에 `Path(raw).is_file()`을 부른다. 현재 토큰 표의 압축 JSON은 266바이트이고 파일 이름 한도(255)를 넘어 `OSError: [Errno 36] File name too long`이 난다.
- 같은 예외 메시지에 인자(토큰 표 JSON)가 들어가 컨테이너 로그에 토큰 값이 한 줄 남았다. 해당 컨테이너는 로그째 바로 지웠고 값은 출력·저장하지 않았다.
- 영향: 현재 HEAD에서 `scripts/docker_local_check.sh`와 "토큰 표 JSON을 env로 넘기는" 경우 A 배포는 기동하지 않는다. 이 리허설에서는 코드를 고치지 않고 파일 경로 방식(위 §1)으로 띄웠다. 수정 여부는 동결 전에 별도로 정한다.
- `docs/evidence/docker-check.log`는 덮어쓰지 않았다.

## 2. 명령과 결과

`P=<venv python>`. 모든 명령은 워크트리 루트에서 실행했다.

| # | 명령 | stdout(한 줄) | 종료 코드 |
| --- | --- | --- | --- |
| 1 | `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:18000 $P scripts/endpoint_watch.py` | `PASS health=ok S1=v3 S2=v3 S3=v3` | 0 |
| 2 | `GATEWAY_DEMO_BASE_URL= $P scripts/endpoint_watch.py` | `FAIL base_url=empty (GATEWAY_DEMO_BASE_URL)` | 2 |
| 3 | `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:18999 $P scripts/endpoint_watch.py` (닫힌 포트) | `FAIL unreachable (ConnectError)` | 3 |
| 4 | `GATEWAY_WATCH_TOKEN=<임의 위조 값> GATEWAY_DEMO_BASE_URL=http://127.0.0.1:18000 $P scripts/endpoint_watch.py` | `PASS health=ok S1=v3 S2=v3 S3=v3` | 0 |
| 5 | `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:18998 $P scripts/endpoint_watch.py` (스텁, 아래 참고) | `FAIL health=not_ok S1=root_mismatch(sha256:000000000000…) S2=root_mismatch(sha256:000000000000…) S3=root_mismatch(sha256:000000000000…)` | 1 |
| 6 | `GATEWAY_DEMO_BASE_URL=http://127.0.0.1:18000 $P scripts/replay_audit_root.py` | S1·S2·S3 각 `runs=10 identical=True pass=True`, `audit_root`는 아래 v3 값 | 0 |

- 1번 판정은 기대값 `PASS health=ok S1=v3 S2=v3 S3=v3`와 같다.
- 4번: 위조 값은 비밀 파일에서 읽지 않은 임의 문자열이다. 현재 `/demo/health`·`/demo/run`은 요청 토큰을 요구하지 않으므로 위조 Bearer로도 PASS(0)가 나온다. 서버와 스크립트는 바꾸지 않았다. 빌더 가이드가 요청 인증을 요구하면 이 행의 기대값을 다시 정한다.
- 5번: 종료 코드 1 경로를 보이려고 `127.0.0.1:18998`에 Python `http.server` 스텁을 잠깐 띄웠다. `GET`은 200 `{"ok": false}`, `POST /demo/run`은 200 `{"pass": true, "audit_root": "sha256:000…0"}`을 돌려준다. 공식 코드는 건드리지 않았고, 실행 뒤 스텁 프로세스와 파일을 지웠다(포트 18998 리스너 0).

v3 `audit_root`(seed 42):

```
S1 sha256:27183bff058e6df335bb408b68069d170a7cf95737682f186e8f95912e5a9996
S2 sha256:5a57d162134cb2891b3512fc269c209ef692893e41977511ae51c8fee15d4177
S3 sha256:3f48bae765900949664b09687c9b762cc6d5bd3001168a69dcdad33570579cc0
```

## 3. 비밀 점검

- 두 번째 컨테이너의 로그(44줄)에서 토큰 접두사(`tok` + 밑줄) 0건.
- 이 문서와 /tmp 실행 로그에서 토큰 접두사, 실제 토큰 값(비밀 파일의 값과 대조), 호스트 비밀 디렉터리 경로를 grep해 0건을 확인했다. 문서에 나오는 `/run/secrets/tokens.json`은 컨테이너 안 마운트 지점이다.
- 첫 컨테이너 로그의 토큰 값 1줄은 §1.1대로 컨테이너와 함께 지웠다.

## 4. 정리

- 컨테이너 `kakao-gateway-rehearsal`과 이미지 `kakao-gateway-rehearsal:check`를 지웠다(남은 컨테이너 0).
- `/tmp/kakao-gateway-env.*` 0개, 포트 18000 리스너 0.
- 호스트 `127.0.0.1:8000` 프로세스는 건드리지 않았다.
