# 광장 이벤트 재생

저장소 루트에서 다음 명령으로 녹화용 루프백 서버를 시작한다. 실행 중인 프로세스의 정적 허용 목록에 재생 파일 두 개를 등록한다.

```sh
/home/box/gate-venv-t/bin/python -c '
import sys
sys.path.insert(0, "web/mesh")
import server
server.ASSETS.update({
    "/replay.js": ("replay.js", "text/javascript"),
    "/replay.css": ("replay.css", "text/css"),
})
raise SystemExit(server.main())
' --state web/mesh/fixtures/m9-state.json --port 19669
```

브라우저에서 `http://127.0.0.1:19669/?view=trio&replay=1`을 연다. 단계 0에서 시작한다. 재생과 일시정지 버튼 또는 페이지 본문의 스페이스 키로 재생을 전환한다. 좌우 화살표와 단계 버튼으로 한 단계씩 이동한다. 단계 이동과 처음으로 버튼은 재생을 멈춘다. 속도 버튼은 1·2·4배를 제공하며 1배는 초당 한 단계다. 마지막 단계에서 재생이 멈춘다.

`live=1`을 추가하면 기존 환경에서 제공하는 실시간 응답의 첫 성공 스냅샷을 재생 기록으로 사용한다. 기록을 갱신하려면 페이지를 새로 연다. 일반 광장을 열려면 `replay=1`을 뺀다.

재생 화면은 기록의 순서를 따르며 현재 단계까지의 경로·판정과 주인별 이벤트를 표시한다. 공용 항목은 스냅샷의 커밋 순서와 재생한 커밋 수에 따라 나타난다. 상태 형식에는 공용 항목별 변경 이력과 단계별 노드 응답 시각·감사 루트가 없다. 같은 키의 이전 본문은 복원할 수 없다.
