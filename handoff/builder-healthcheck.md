# 빌더 컨테이너 헬스체크

Docker는 컨테이너 안에서 `python -m deploy.healthcheck --default-url http://127.0.0.1:8765/healthz`를 실행한다. 점검은 `127.0.0.1`의 빌더 리스너에 GET을 보내고 첫 응답의 HTTP 상태 코드를 확인한다. 기본 포트는 빌더와 같은 8765이며 기본 경로는 두 표면에서 공통으로 제공하는 `/healthz`다. 빌더의 호스트 허용 목록을 지정할 때는 `127.0.0.1`을 포함한다.

저장소 루트에서 다음 명령으로 실행할 수 있다.

```sh
python -m deploy.healthcheck
BUILDER_PORT=8766 BUILDER_HEALTH_PATH=/healthz python -m deploy.healthcheck
python -m deploy.healthcheck --port 8766 --path /healthz
```

| 설정 | 명령 인자 | 환경 변수 | 기본값 |
| --- | --- | --- | --- |
| 포트 | `--port` | `BUILDER_PORT` | `8765` |
| 경로 | `--path` | `BUILDER_HEALTH_PATH` | `/healthz` |

`--port`와 `--path`가 환경 변수보다 우선하고, 해당 환경 변수가 없으면 `--default-url`의 값을 쓴다. 컨테이너에서 `BUILDER_PORT`를 바꾸면 리스너와 점검에 함께 적용된다. 점검은 연결과 응답을 기다릴 때 소켓 제한 2초를 사용한다. HTTP 200이면 출력 없이 0으로 종료한다. 다른 응답과 연결 오류는 표준 오류에 원인 한 줄을 남기고 1로 종료한다. 출력에는 시각과 응답 본문이 포함되지 않는다. 점검은 토큰 설정을 읽거나 인증 헤더를 보내지 않는다.

Docker 점검 간격은 30초, 시작 유예는 30초, 실행당 시간 제한은 3초다. 실패로 집계되는 점검이 3회 연속 실패하면 Docker가 컨테이너를 `unhealthy`로 표시한다. 다음 명령에서 `builder`는 실행 중인 컨테이너의 이름이다.

```sh
docker inspect --format '{{json .State.Health}}' builder
docker exec builder python -m deploy.healthcheck
```
