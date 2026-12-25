# 빌더 릴리즈 Endpoint 호출

Agent 빌더의 릴리즈 탭에서 운영 중인 릴리즈의 호출 주소 전체를 복사한다. 주소 끝에는 `/agent/v1/run`이 한 번 들어간다. 빌더의 키 관리에서 해당 Agent를 호출 대상으로 설정한 키를 사용한다.

```bash
export AGENTFLOW_API_KEY='<빌더 API 키>'
python scripts/builder_endpoint_call.py --url 'https://<릴리즈 호스트>/agent/v1/run' --input '<채팅 입력>'
python scripts/builder_endpoint_call.py --url 'https://<릴리즈 호스트>/agent/v1/run' --input-file '<UTF-8 입력 경로>' --timeout 60 --json
python scripts/builder_endpoint_call.py --help
```

키는 환경 변수 `AGENTFLOW_API_KEY`에서 읽는다. `--input`과 `--input-file` 중 하나를 사용한다. 입력 파일의 텍스트는 JSON의 `input_value`에 담는다. 타임아웃은 초이며 기본값은 60이다. 클라이언트는 HTTPS 주소를 허용하며 로컬 시험에는 `http://127.0.0.1:<포트>/agent/v1/run`을 사용한다.

성공하면 답변 본문을 표준 출력에 쓰고 0으로 종료한다. `--json`은 답변을 `{"text":"<답변>"}` 형식으로 출력한다. 오류는 원인과 조치를 표준 오류에 각각 한 줄로 쓴다. 빈 응답과 HTTP 오류는 종료 코드 1이다. 키 누락, 인자 오류, 허용되지 않는 주소와 UTF-8 JSON 본문의 1,000,000바이트 초과는 종료 코드 2다. 429에서는 숫자로 받은 `Retry-After`를 초로 표시하고 수동 재호출을 안내한다. 클라이언트는 요청을 한 번 보낸다.
