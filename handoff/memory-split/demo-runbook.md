# 녹화 안내: 채팅에서 메모리 지도 M2 18단계

대상 브랜치 `integration/r21`. 화면은 1920×1080, 라이트 테마가 기본이다. 토큰이나 키를 만들지 않고, 커밋된 시연 상태 파일만 읽는다.

## 1. 서버 켜기

저장소 루트에서:

```bash
python -m pip install -e gateway
GATEWAY_MESH_STATE="$PWD/mesh/fixtures/m1-state.sample.json" python web/chat/server.py
```

주소는 `http://127.0.0.1:8766`이다. `GATEWAY_MESH_STATE`는 실제 18단계 실행 결과(커밋된 샘플)를 가리킨다. 이 변수를 빼면 손 채움 픽스처 `web/mesh/fixtures/m2-state.json`이 열린다.

서버만 따로 끄려면 이 프로세스의 PID만 종료한다. `pkill -f`는 쓰지 않는다.

## 2. 채팅 화면에서 진입

브라우저에서 `http://127.0.0.1:8766`을 연다. 첫 화면은 재생 워크플로 W1이다.

화면 위쪽 헤더의 **메모리 지도**를 누른다. 같은 창이 `http://127.0.0.1:8766/mesh/`로 이동한다.

또는 처음부터 `http://127.0.0.1:8766/mesh/?step=1`을 연다.

## 3. 18단계 재생 (한 화면)

상단 제목은 `단계 n/18`이다. 오른쪽 ◀ ▶ 또는 키보드 ← →로 이동한다.

녹화 순서와 URL:

| 초 안내 | 단계 | URL | 화면에 보일 것 |
|---|---|---|---|
| 시작 | 1 | `http://127.0.0.1:8766/mesh/?step=1` | 비서 A가 개인 A에 일정 저장, 허용 |
| | 2 | `...?step=2` | 개인 A 읽기, owner-A taint L3 |
| | 3 | `...?step=3` | 공용 직접 쓰기 거부, `no_write_down` |
| | 4 | `...?step=4` | 기밀 해제 요청, 승인 대기 |
| | 5 | `...?step=5` | 주인 A 서명, 공용에 "화요일 오후 가능" |
| | 6 | `...?step=6` | 비서 B가 공용 읽기 |
| | 7 | `...?step=7` | 비서 B가 회의 제안 쓰기, 허용 |
| | 8 | `...?step=8` | 비서 B가 개인 A 읽기 거부, `not_owner` |
| | 9 | `...?step=9` | 토큰 없이 개인 A 읽기 거부, `no_token` |
| | 10 | `...?step=10` | 7단계 Intent 재전송 거부, `replay` |
| | 11 | `...?step=11` | 공용 노드 직접 커밋 거부, `not_gateway` |
| | 12 | `...?step=12` | 비서 B가 개인 B에 일정 저장, 허용 |
| | 13 | `...?step=13` | 개인 B 읽기, owner-B taint L3 |
| | 14 | `...?step=14` | 회의 수락 공용 직접 쓰기 거부, `no_write_down` |
| | 15 | `...?step=15` | 기밀 해제 요청, 승인 대기 |
| | 16 | `...?step=16` | 주인 B 서명, 공용에 "화요일 오후 3시 수락" |
| | 17 | `...?step=17` | 비서 A가 공용 읽기, 하단 "✓ 회의 성사: 화요일 15:00 A·B" |
| | 18 | `...?step=18` | 비서 A가 개인 B 읽기 거부, `not_owner` |

단계 3, 14에서 거부 배지와 사유 문장이 크게 보이는지, 단계 2·13에서 taint 변화가 보이는지, 단계 17에서 공용 항목 3건과 회의 성사 띠가 보이는지를 확인한다.

다크 테마는 브라우저의 `prefers-color-scheme: dark`로 찍는다. 같은 URL에 테마만 바꾸면 된다.

## 4. 두 컴퓨터 나란히 보기

같은 지도에 `view=split`을 붙인다. 왼쪽은 컴퓨터 A 시점, 오른쪽은 컴퓨터 B 시점이고, 가운데는 공용·게이트웨이 지도다. 단계 이동은 상단에서 한 번에 된다.

추천 URL:

- `http://127.0.0.1:8766/mesh/?view=split&step=8` — B가 개인 A를 읽으려다 거부
- `http://127.0.0.1:8766/mesh/?view=split&step=13` — B의 taint가 L3로 오름
- `http://127.0.0.1:8766/mesh/?view=split&step=16` — 주인 B 승인으로 수락이 공용에 올라감
- `http://127.0.0.1:8766/mesh/?view=split&step=17` — 회의 성사 띠

## 5. (선택) 지도 서버만 켜기

채팅 없이 지도만 열려면:

```bash
python web/mesh/server.py --state mesh/fixtures/m1-state.sample.json
```

주소는 `http://127.0.0.1:8767/`이다. 질의 문자열(`?step=`, `?view=split`)은 같다.

## 6. 참고 캡처

실제 상태 파일로 찍은 1920×1080 화면은 `handoff/memory-split/shots-rec-real/`에 있다. 채팅에서 지도를 연 화면은 `handoff/memory-split/shots-chat/`에 있다.

## 7. 12/10 녹화 상태 갱신

저장소 루트에서 현재 코드로 M1을 실행하고 감사 루트와 레코드 수를 픽스처에 대조한다.

```bash
D=$(mktemp -d)
export PYTHONPATH=gateway:.
/home/box/gate-venv-t/bin/python -m mesh.run_demo --dir "$D" --seed 42 --run-id m1
/home/box/gate-venv-t/bin/python -m mesh.verify_audit "$D" --expect mesh/fixtures/m1-state.sample.json
GATEWAY_MESH_STATE="$D/mesh-run.json" /home/box/gate-venv-t/bin/python web/chat/server.py
```

11단계 당시 결과는 [이전 실행 기록 안내](README-pre-q470.md)에 적었다.
