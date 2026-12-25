# HT_데모영상 하네스·광장 v2 재녹화 인계

동결일은 2026-12-09다. 세 주인 재현의 시드는 42다. [대본 v4](../media/harness-plaza/script-v4.md)의 장면 01~17과 광장 실행 단계 1~19를 구분한다.

## 자료와 사전 조건

- 저장소 루트에서 `python scripts/demo_kit.py list`로 비교 PNG와 MP4의 경로, 바이트 수, UTC 수정 시각, SHA-256을 확인한다. 수정 시각은 작업 사본의 값이다. 파일 내용의 동일성은 SHA-256으로 확인한다.
- `python scripts/demo_kit.py check`로 파일, [비교 목록](../media/ui-compare/README.md), [녹화 목록](../media/ui-compare/plaza-game-demo/README.md), 대본과 보류 조건을 점검한다.
- 전체 재현 참고 영상은 [plaza-record-replay-19.mp4](../media/ui-compare/plaza-game-demo/plaza-record-replay-19.mp4)다. 단계마다 한 프레임씩 기록한다. 대본의 전체 편집본에는 장면표의 길이와 조작을 적용한다.
- Python은 `/home/box/gate-venv-t/bin/python`을 사용한다. 녹화에는 Chromium과 ffmpeg가 필요하다. 비교 PNG에는 Pillow, 한글 글꼴과 `pairs.json`의 원본 PNG가 필요하다.
- Chromium은 한 번에 하나만 띄운다. 전체 게이트와 촬영을 겹치지 않는다. 직접 기동한 서버는 새 프로세스 그룹에서 실행하고, 기록한 자기 그룹만 종료한다. 키, 인증 파일, 환경 값을 조회하거나 화면에 표시하지 않는다.
- 실제 AI 모드는 OmniRoute가 HTTP 200일 때만 운영용으로 촬영한다. 준비 상태는 운영 담당자가 확인한다. 루프백 가짜 서버 녹화는 연결 흐름과 안내 띠를 확인하는 리허설이다.
- 장면 09~11은 x402 결정과 M9 2-owner 결정 뒤 재녹화한다. 표의 상태 고정 값은 보류 중 편집 대조에 사용한다.

## 작업 순서

`demo_out`에 미리 만든 빈 출력 폴더의 절대 경로를 지정한다. 이 폴더에 녹화와 비교 PNG를 생성한다.

1. **상태 고정.** `python scripts/rerecord_state.py --list-steps`로 초기 상태 0과 단계 1~19를 확인한다. 아래 표에서 고른 `N`을 `python scripts/rerecord_state.py --check --step N`에 넣어 단계, 확인 대기, 감사 행 수, 루트를 확인한다. 고정 화면은 `setsid --wait python scripts/rerecord_state.py --step N --theme dark --for 120`으로 열고 표시된 루프백 주소를 사용한다. 고정 화면은 지정 단계 직전 상태다.
2. **재현 모드 녹화.** 빈 출력 폴더에 자동 녹화를 만들고, 대본의 장면별 조작을 수동 촬영에 적용한다. 실행 설정의 어댑터는 A openai, B anthropic, C mcp다. 감사 표에서 서버의 거부 사유와 체인 결과를 읽는다. `bash scripts/harness_plaza_repro.sh`의 `harness-plaza repro OK`를 확인한다.

   ```bash
   python scripts/plaza_record.py --mode replay --steps 1-19 --fps 1 --theme dark --out "$demo_out/plaza-record-replay-19.mp4"
   ```

3. **가짜 서버 실제 AI 녹화.** 도구가 포함된 승인된 녹화 작업 사본에서 아래 명령으로 단계 1~3을 리허설한다. `scripts/media_refresh.py`는 작업 시작 기준 `66c7e54` 이후 커밋 `a84c503`에 들어 있다. 이 작업에서는 `wt-r21`의 사본을 사용했다. 녹화에서 `실제 AI: 재현 보장 없음` 배너를 확인한다.

   ```bash
   python scripts/media_refresh.py --only fake-live --theme dark --out-dir "$demo_out"
   ```

4. **비교 PNG 갱신.** 필요한 원본 캡처를 준비한 뒤 기준 작업 사본에서 `python scripts/ui_compare.py --check`를 실행한다. `python scripts/ui_compare.py --out "$demo_out/compare"`로 PNG와 README를 생성한다. 번호와 이미지를 대조한 뒤 반영한 자료에 `python scripts/demo_kit.py check`와 `list`를 실행한다.

## 장면별 재녹화 판단

`N`은 `rerecord_state.py --step` 값이다. 보류 행의 판정과 감사 수치는 세 주인 재현의 편집 확인 값이다.

| 번호 | 재녹화 | 화면 확인 |
| --- | --- | --- |
| 01 | 제목 카드 재사용 | 대본 제목과 시드 42를 확인한다. |
| 02 | 필요 | N=0, 실행 설정이 접힌 첫 화면, 감사 0행. |
| 03 | 필요 | N=0부터 시작해 어댑터를 꽂고 접는다. N=1은 연결을 마친 상태다. |
| 04 | 필요 | N=3, 주인 A 확인 대기, 감사 4행. |
| 05 | 필요 | N=3에서 다른 주인의 확인을 시도한다. `not_your_confirmation` 뒤 같은 대기 상태를 유지한다. |
| 06 | 필요 | N=4·6·7·9, 확인을 따라가며 공용 프로필을 확인한다. |
| 07 | 필요 | N=10·13, 주인 A·B·C 순으로 모임 제안을 확인한다. |
| 08 | 필요 | N=15에서 A·B 확인 뒤 `missing_owner_signature`를 찍는다. N=16에서 감사 44행이다. |
| 09 | 보류 | N=18, 단계 17·18의 `no_write_down`을 확인한다. |
| 10 | 보류 | N=19에서 실행해 `not_owner`와 공용 항목 유지를 확인한다. |
| 11 | 보류 | 단계 19 완료 뒤 감사 표의 노드 5개, 교차 연결 17개, 55행을 확인한다. |
| 12 | 필요 | 같은 시드의 재현 두 실행에서 감사 루트가 같은지 확인한다. |
| 13 | 필요 | 광장 카드에서 아바타와 확인 대기 말풍선을 찍는다. |
| 14 | 기존 컷 대조 | M9 지도 18단계와 M4 지도 4·5단계를 확인한다. |
| 15 | 조건부 | 가짜 서버로 리허설한다. 운영 촬영은 OmniRoute 상태 확인 뒤 진행한다. |
| 16 | 기존 컷 대조 | q813 채팅 W2에서 확인 대기 결제 카드를 확인한다. |
| 17 | 필요 | `처음부터` 조작 뒤 주인 0/3과 단계 막힘을 확인한다. |
