# 광장 실제 AI 예행 연습

운영자는 `omni-coder` 래퍼가 환경 변수를 넣은 셸에서 저장소 루트로 이동한 뒤 실행한다. 키 값은 명령, 로그, 예외, 화면, 보고서에 적지 않는다. `/workspace/omniroute`와 `/workspace/kakao-gateway-secrets`는 읽지 않는다.

```bash
bash scripts/plaza_live_rehearsal.sh
bash scripts/plaza_live_rehearsal.sh --fault wrong-tool
bash scripts/plaza_live_rehearsal.sh --fault delay
bash scripts/plaza_live_rehearsal.sh --fault http-500
bash scripts/plaza_live_rehearsal.sh --fault truncated
bash scripts/plaza_live_rehearsal.sh --real
bash scripts/plaza_live_rehearsal.sh --list
```

`--list`는 오류 모드 이름을 출력하고 종료 코드 0이다. 알 수 없는 옵션은 종료 코드 2다. `--real`은 아래 세 이름이 비어 있으면 `실제 AI 예행 연습 건너뜀`을 출력하고 종료 코드 0이다. 값이 있으면 가짜 서버를 띄우지 않고 그 환경으로 하네스에 `assistant_mode=live`를 보낸다. 값은 출력하지 않는다.

## 환경 변수 이름

| 이름 | 용도 |
| --- | --- |
| `OMNIROUTE_API_KEY` | 실제 AI 전송 인증. 래퍼가 넣는다. |
| `GATEWAY_LLM_BASE_URL` | `/chat/completions` 앞의 OpenAI 호환 기본 주소 |
| `GATEWAY_LLM_MODEL` | 모델 식별자 |

가짜 서버를 쓰는 실행은 키가 비어 있으면 프로세스 안에서만 임시 값을 만들고 출력하지 않는다. 기본 주소는 루프백 임시 포트의 `/v1`이다. 모델 이름은 `rehearsal-model`이다.

## 재현 모드와 실제 AI

광장의 기본 실행은 `replay`다. 감사 핀은 `scripts/harness_plaza_pin.json`이다. 예행 연습의 기본 실행은 이 핀 검사기를 실제 AI 구간과 분리해서 호출한다. 핀 파일은 바꾸지 않는다.

`POST /plaza/api/run`에 `{"assistant_mode":"live"}`를 보낸다. 응답이 409 `{"error":"live ai unavailable"}`이거나 경로가 없어도 재현 실행으로 바꾸지 않는다. 실제 AI 구간에는 `실제 AI: 재현 보장 없음`을 출력한다. 재현 모드 핀 문장은 `재현 모드 핀` 제목 아래에만 둔다.

실제 AI는 단계의 도구와 인수를 제안한다. 허용, 확인 대기, 거부는 기존 단계기와 게이트웨이 판정이다. 확인 서명, 주인 확인, `no_write_down`, `not_your_confirmation`은 그대로 둔다.

## 실패별 조치

| 관측 | 한국어 오류 | 조치 |
| --- | --- | --- |
| 도구 이름 `not_stage_tool` | 실제 AI 제안이 이 단계의 도구 또는 인수와 맞지 않는다 | 그 단계는 거부로 기록하고 다음 단계로 이동한다. 모델 프롬프트와 도구 목록을 확인한다. |
| 짧은 제한에서 시간 초과 | 요청 시간이 초과됐다. 서버 상태와 전송 계층의 시간 제한 설정을 확인한다. | 단계 사유는 `live_ai_unavailable`이다. 화면 문구는 실제 AI 응답을 받을 수 없다. 다음 단계로 이동한다. 기본 주소의 응답 시간을 확인한다. |
| HTTP 500을 두 번 | 2회 시도 후 서버 오류가 발생했다(HTTP 500). 서버 상태를 확인한다. | 단계 사유는 `live_ai_unavailable`이다. 다음 단계로 이동한다. 모델 서버 상태를 확인한다. |
| 200과 잘린 JSON | 서버 응답을 JSON으로 읽을 수 없다. 서버 응답 본문의 JSON 형식과 인코딩을 확인한다. | 전송 계층은 이 실패를 `live_ai_unavailable`로 감싼다. 화면 문구는 실제 AI 응답을 받을 수 없다. 다음 단계로 이동한다. |
| HTTP 409 | 실제 AI 설정을 사용할 수 없다. | 세 환경 변수 이름이 채워졌는지 확인한다. 재현 모드로 바꾸지 않는다. |
| HTTP 404 `not_found` | 요청한 경로가 없다. | 이 기준에 `POST /plaza/api/run`이 없다. 18단계를 진행하지 않는다. 재현 모드로 바꾸지 않는다. |
| 응답 또는 감사의 키 문자열 수가 0보다 큼 | 출력에서 키 문자열을 제외하지 못했다. | 실행을 멈추고 해당 프로세스를 종료한다. 값을 로그에 남기지 않는다. |

계약상 단계 계속이 `예`인 것은 q780 단계기가 실패를 기록한 뒤 다음 단계로 이동한다는 뜻이다. 이번 실행의 단계 진행이 `아니오`이면 그 실행은 18단계까지 가지 않았다.

## 종료 코드

| 코드 | 뜻 |
| --- | --- |
| 0 | 표를 만들었거나 `--real`이 환경 변수 없음으로 건너뛰었다. |
| 1 | 키 검출, 핀 불일치, 가짜 서버 응답이 모드와 다름, live 응답이 409, 또는 live 단계가 끝나지 않음 |
| 2 | 사용법 |
| 3 | 가짜 서버를 띄울 때 키 환경 변수가 비어 있음 |

## 프로세스

스크립트는 가짜 서버와 하네스 서버를 띄운 뒤 그 PID만 종료한다. `pkill`을 쓰지 않는다. `set -x`를 켜지 않는다.

## 녹화

녹화 화면과 터미널에 환경 변수 값을 찍지 않는다. 실제 AI 장면에는 `실제 AI: 재현 보장 없음`이 보이게 한다. 재현 모드 핀이 일치하는 화면을 실제 AI 감사 바이트가 같다는 근거로 쓰지 않는다. 키 파일과 시크릿 디렉터리를 열지 않는다. 포트 번호와 PID는 표에 넣지 않는다.

## 이 기준

`integration/r21`에는 q780의 `mesh.harness_plaza_live`와 `POST /plaza/api/run`이 없다. 스크립트는 그 응답을 표에 적고 단계 진행을 하지 않는다. q780이 병합된 트리에서는 같은 스크립트가 어댑터를 꽂고 현재 단계 수까지 API로 진행한다.
