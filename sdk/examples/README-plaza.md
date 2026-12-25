# 광장 꽂기 예제

어시스턴트 개발자는 저장소 루트에서 아래 명령으로 어댑터 하나를 광장 연결에 꽂는다. 예제는 서버와 API 키 없이 `attach_record`와 `propose_for`만 호출한다.

```bash
python sdk/examples/plaza_attach_example.py --help
python sdk/examples/plaza_attach_example.py
python sdk/examples/plaza_attach_example.py --adapter openai
```

`--adapter`는 `anthropic`, `gemini`, `mcp`, `openai` 중 하나다. 생략하면 정렬된 첫 이름 `anthropic`을 쓴다. 주인과 슬롯은 예제 안에서 `owner-A`와 `sat-1500`으로 고정한다.

표준 출력은 네 줄이다.

1. `adapter`와 어댑터 이름
2. `attach_hash8`과 연결 해시의 앞 8자
3. `proposal_keys`와 `propose_for`가 반환한 키 목록
4. `verdict`와 그 호출의 `run`이 반환한 대기 판정 본문

출력에 시각, 경로, 개인 원문, 서명값을 넣지 않는다. 같은 명령을 두 번 실행하면 표준 출력이 같다.

알 수 없는 어댑터와 읽을 수 없는 인자는 표준 오류에 원인 한 문장과 조치 한 문장을 쓰고 종료 코드 2로 끝난다. 이 동작은 LIVE-P611이다.
