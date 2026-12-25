보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `gateway/scripts/scenario_b3_copurchase.py` | v1과 mock:test 조합의 거부 문장 |
| `handoff/memory-split/x402-demo-script.md` | 표준 오류와 같은 화면 문장, 되돌리는 명령 |
| `gateway/tests/test_x402_v1_mock_reject.py` | 종료 코드, 표준 오류, 파일 미생성, 대본 일치 |
| `security/properties.md` | LIVE-P736 정의 |
| `handoff/q890-report.md` | 재현 명령, 실측 결과, 커밋 기록 |

v1과 mock:test 조합의 거부 결과를 시연 화면과 문서와 시험에서 일치시킨다.

- 작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다.
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `1a7eb3cc26bb69927fe7012845e49a7bb6b1468e`이다.
- 임시 폴더에서 실제 스크립트의 종료 코드와 표준 오류, 파일 생성 여부를 확인한다.
- 거부 조건과 허용 네트워크, 루프백 제한, 감사 루트 핀을 확인한다.
- 병합된 하네스와 광장 모듈로 시연 계약을 확인한다.

## 변경 전 실측

저장소 루트에서 아래 명령으로 빈 임시 폴더에서 실행했다. 종료 코드는 2이고 표준 출력은 0바이트다. 폴더에 파일이나 하위 디렉터리가 생기지 않았다.

```bash
repo=$PWD
(
  dir=$(mktemp -d /tmp/q890-reject.XXXXXX)
  trap 'rmdir "$dir"' EXIT
  cd "$dir"
  PYTHONPATH="$repo/gateway:$repo" /home/box/gate-venv-t/bin/python "$repo/gateway/scripts/scenario_b3_copurchase.py" --seed 42 --payment x402 --x402-version 1 --x402-network mock:test --json
  rc=$?
  printf '종료 코드 %s\n' "$rc"
  find . -mindepth 1
)
```

표준 오류는 다음과 같았다.

```text
usage: scenario_b3_copurchase.py [-h] [--json] [--seed SEED]
                                 [--payment {mock,x402}]
                                 [--x402-version {1,2}]
                                 [--x402-network {mock:test,eip155:84532}]
scenario_b3_copurchase.py: error: x402 v1 requires eip155:84532; mock:test has no v1 name
```

첫 커밋은 `0d5a6aa3`이다. 시작 기준에 `f10a873`이 포함되어 있다.

## 변경 후 시연 실측

저장소 루트에서 대본의 준비 명령을 적용하고 1~9행을 순서대로 실행했다. 5행은 별도 프로세스 그룹에서 서버를 띄워 루프백 HTTP로 확인한 뒤 그 그룹을 종료했다. 6행과 9행은 표준 출력이 0바이트이고 파일이 생기지 않았다. 9행을 변경 전과 같은 빈 폴더에서도 시험했다.

| 대본 행 | 실측 결과 | 감사 루트 접두사 |
| --- | --- | --- |
| 1 | 종료 0. 일부 서명에서 `deny/unsigned_plan`, 승인 전에는 `pending/pending_owner_approval`이다. 판매 서버 호출과 헤더 생성은 각 0건이다. | `ef43fa5b` |
| 2 | 종료 0. 루프백 `/premium-data`가 HTTP 402를 반환했다. 1행과 JSON 바이트가 같았다. | `ef43fa5b` |
| 3 | 종료 0. 40126 KRW, 요구·헤더 생성·검증·정산 각 1건, 최종 상태 200, `payment_response=true`다. | `ef43fa5b` |
| 4 | 종료 0. 모의 KRW와 x402의 감사 루트 두 줄이 일치했다. | `ef43fa5b` |
| 5 | HTTP/1.0 200, `text/html; charset=utf-8`, 제목 `B3 x402 모의 결제`를 확인했다. 응답 본문은 15,805바이트다. | `ef43fa5b` |
| 6 | 종료 2. 기본 네트워크에서 9행과 같은 표준 오류 마지막 줄을 출력했다. | 없음 |
| 7 | 종료 0. 40126 KRW, 수취인 `0x519d13cb…e9550`, 최종 상태 200이다. 판정과 사유는 1행과 일치했다. | `9bafb381` |
| 8 | 종료 2. 표준 오류 마지막 줄은 `server.py: error: 실행 기록, 포트 또는 루프백 바인딩을 확인한다.`이다. | 없음 |
| 9 | 종료 2. 표준 오류 마지막 줄은 아래 문장과 같다. 복구 명령은 종료 0이며 7행과 같은 감사 루트를 냈다. | 거부 없음, 복구 `9bafb381` |

```text
scenario_b3_copurchase.py: error: x402 v1은 mock:test를 지원하지 않으므로 --x402-network eip155:84532로 다시 실행한다.
```

5행의 대본 기재 크기는 1,857바이트다. 실측 차이는 대본 1행과 5행을 차례로 실행하고 `curl -fsS http://127.0.0.1:8768/ | wc -c`로 재현한다. 5행의 기존 기록은 범위에 따라 유지했다.

## 하네스와 광장 실측

`deploy.builder_app.build_app`의 데모 표면을 실제 ASGI 요청으로 호출했다. 임시 데모 토큰 표는 `deploy.local_support.write_token_table`로 생성했다. `/plaza/`와 정적 파일 11개가 HTTP 200을 반환했다. 실제 `handle`과 `RunStore`에서 재현 모드로 실행했고 SDK 어댑터 세 개의 연결 기록을 `attach_record`와 대조했다. 연결 전 실행은 막혔으며 다른 주인의 확인을 거부한 뒤 상태와 공용 메모리가 그대로였다.

| 확인 지점 | 실측 결과 |
| --- | --- |
| 15단계 | HTTP 403, `missing_owner_signature` |
| 17·18단계 | HTTP 403, `no_write_down` |
| 19단계 | HTTP 403, `not_owner` |
| 실행 완료 | 19단계, 공용 메모리 4건 |
| 감사 | `ok=true`, 노드 5개, 교차 연결 17개, 55행 |
| 재현 | 시드 42로 별도 두 실행의 `/plaza/api/export` 응답 바이트가 일치했다. |

## 커밋과 검사 범위

- `0d5a6aa3` 보고서 초안.
- `8b0610e2` 변경 전 거부 결과.
- `01e52cf3` 스크립트 안내 문장.
- `a930ed00` LIVE-P736 정의와 회귀 시험.
- `05cacc64` 시연 대본의 거부 행과 복구 명령.
- 변경은 지정 브랜치의 다섯 파일에 커밋했다. 대상 시험만 실행했다. 변이 검사 대상인 `gateway/gateway` 변경이 없어 변이 검사가 필요 없다.
- 대상 시험 131개가 통과했다. LIVE-P736, 문서 속성 ID 검사 두 개, B3 x402 바인딩과 변형, 공식 S1~S3 q94 핀, M1 재실행 루트 검사를 포함한다.
- 프로세스 목록에서 이 작업 사본의 `mesh.node`가 남아 있지 않음을 확인했다. q890 전용 임시 폴더를 정리했다.
