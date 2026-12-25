# 아바타 광장 녹화

| 파일 | 길이 | 내용 |
| --- | --- | --- |
| plaza-game-demo.mp4 | 26.7초 | 합성 상태로 만든 첫 시연(대기, 게시, 메시지, 확인, 제안, 거부). |
| plaza-game-polish.mp4 | 18.7초 | 말풍선 요약과 이동 경로를 다듬은 뒤의 연출(q803). |
| plaza-record-replay-19.mp4 | 19.0초 | 재현 모드 19단계 전체를 단계마다 한 장씩(1fps) 녹화. `python scripts/plaza_record.py --mode replay --steps 1-19 --fps 1 --theme dark --out <파일>`로 같은 결과를 다시 만든다. |
| plaza-record-replay.mp4 | 1.5초 | 녹화 도구 시험용 짧은 샘플(q818). |
| plaza-record-fake-live.mp4 | 3.0초 | 가짜 서버로 실제 AI 모드 1–3단계를 1fps로 녹화했다(q834). 화면 상단에 '실제 AI: 재현 보장 없음'이 있다. `python scripts/media_refresh.py --only fake-live --theme dark --out-dir media/ui-compare/plaza-game-demo`로 다시 만든다. |

실제 AI 모드 녹화는 `--mode live`이며 omni-coder 래퍼 안에서만 실행한다. 키 값은 화면과 파일에 남지 않고, 화면 상단에 '실제 AI: 재현 보장 없음'이 표시된다. 가짜 서버를 쓴 흉내 녹화는 `scripts/media_refresh.py`가 루프백 임시 포트에 `scripts/fake_openai_server.py`를 띄운 뒤 `--mode live`로 1–3단계를 녹화한다.
