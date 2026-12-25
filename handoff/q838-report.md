보안 감사 대상

- `scripts/demo_kit.py`의 자료 경로, 목록 대조와 파일 읽기 범위를 확인한다.
- `handoff/ht-demo-video-kit.md`의 녹화 순서와 보안 판정 표시를 확인한다.
- `gateway/tests/test_demo_kit.py`와 `security/properties.md`의 LIVE-P685 연결을 확인한다.
- `handoff/q838-report.md`에 실행 결과와 변경 커밋을 기록한다.

## 목표

HT_데모영상 팀의 하네스·광장 시연 v2 재녹화 자료와 점검 절차를 모은다. 동결일은 2026-12-09다.

## 기준과 확인 항목

- 작업 시작 시 `integration/r21`은 `66c7e54`다.
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `b0a93fd7cf59d744f796c5a062532598af0bf486`이다.
- 실제 자료, 녹화 명령, 장면별 상태, 기존 계약과 같은 시드의 감사 루트를 확인한다.
- 대상 시험과 문서 속성 시험을 병렬도 2 이하로 확인한다.

## 커밋과 기준

| 작업 | 커밋 |
| --- | --- |
| 첫 보고서 초안 | `1f46c26347404e1109295bcea29169f4703aca1e` |
| 목록과 사전 점검 | `fc1c570803c7bffa31270ed04ffd0d4f13a00c1e` |
| 녹화 인계 절차 | `f4844441bdc71653ad99b57b6df723aa052b720f` |
| 시험과 LIVE-P685 | `5e1ae7edb8ca87ee74f5403b83e4def16873a030` |
| 출력 폴더 준비 절차 | `b5288d483bdae56f7fba424ac49e7bfec4f30fa5` |

작업 시작 시 `integration/r21` 전체 SHA는 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. `f10a873`이 이 기준의 조상임을 확인했다. `scripts/media_refresh.py`는 시작 기준에 없고 `wt-r21`의 `a84c503a8e363643c127a1b1f59d8daf4b9cc563`에 있다. 루프백 가짜 서버 녹화에 해당 작업 사본을 사용했다. 재현 녹화와 비교 PNG 생성은 q838 작업 사본에서 실행했다.

## 검증 결과

| 실행 | 결과 |
| --- | --- |
| `python scripts/demo_kit.py check`와 `list` | 점검 통과. 비교 PNG 10장과 MP4 4개의 크기, UTC 수정 시각, SHA-256을 출력했다. |
| `python scripts/ui_compare.py --check`, `python scripts/ui_compare.py --out OUT` | 원본 10쌍 확인. 출력 폴더에 PNG 10장과 README를 생성했고 README는 보관본과 바이트가 같았다. |
| `python scripts/rerecord_state.py --check --step N` | N=0, 1, 3, 4, 6, 7, 9, 10, 13, 15, 16, 18, 19의 단계, 확인 대기, 감사 행 수, 루트가 대본의 상태 고정 표와 일치했다. |
| `python scripts/plaza_record.py --mode replay --steps 1-19 --fps 1 --theme dark --out OUT` | 실제 코어·API·SDK·광장 UI에서 19프레임을 녹화했다. `ffprobe`로 프레임 수를 확인했다. |
| `python scripts/media_refresh.py --only fake-live --out-dir OUT` | 루프백 가짜 서버와 실제 녹화 경로에서 3프레임과 `실제 AI: 재현 보장 없음` 안내를 확인했다. `ffprobe`로 프레임 수를 확인했다. |
| `gateway/tests/test_demo_kit.py`, 문서 속성 시험 두 파일, 지도·채팅 카드·초기화 시험 | `-n 2`에서 총 143건 통과. 같은 시드 두 실행의 노드별 전체 감사 루트가 일치했다. |
| `deploy/tests/test_builder_plaza.py`, `gateway/tests/test_plaza_ui_e2e.py`, `web/harness/tests/test_plaza_game_live_bubbles.py`, `gateway/tests/live/test_official_roots.py` | `-n 0`에서 18건 통과, 기존 strict xfail 1건. 빌더 경로, 브라우저의 19단계 완료와 감사 표, 공식 S1~S3 q94 핀을 확인했다. |
| `bash scripts/harness_plaza_repro.sh` | `harness-plaza repro OK`. 두 자동 실행 JSON이 바이트까지 일치했다. |
| `python -m mesh.run_demo --dir DIR --seed 42 --json` | M1 18단계 출력이 시작 기준과 일치했다. SHA-256은 `a5b0a1c34251083961369640eb4e9f37ce4fbc78d77d20bcb9caf91abe84fd94`다. |

## 장면표 확인 근거

| 장면 | 실행에서 확인한 값 |
| --- | --- |
| 01 | `demo_kit.py check`가 제목 카드 행과 내레이션 번호를 확인했다. 제목 카드는 재사용한다. |
| 02 | N=0의 감사 0행. 브라우저의 실행 설정은 접힌 상태였다. |
| 03 | N=1에서 연결을 마친 화면. 브라우저 재현에서 세 어댑터를 연결했다. |
| 04 | N=3에서 주인 A 확인 대기, 감사 4행. |
| 05 | 실제 `RunStore`의 다른 주인 확인 응답은 `not_your_confirmation`이었다. |
| 06 | N=4·6·7·9의 감사 행 수는 10·14·20·24였다. |
| 07 | N=10·13의 감사 행 수는 30·36이었고 단계 13이 확인을 기다렸다. |
| 08 | N=15에서 확인 대기, N=16에서 감사 44행. 서버 판정은 `missing_owner_signature`였다. |
| 09 | N=18에서 확인 대기, 감사 50행. 단계 17·18은 `no_write_down`으로 거부됐다. |
| 10 | N=19의 실행 직전 감사 53행. 실행 뒤 `not_owner`로 거부됐다. |
| 11 | 완료 화면에서 노드 5개, 교차 연결 17개, 감사 55행을 확인했다. |
| 12 | 재현 도구의 두 JSON과 시험의 노드별 감사 루트가 일치했다. |
| 13 | 19프레임 녹화에서 실제 광장 연출과 단계별 프레임 수를 확인했다. |
| 14 | 실제 지도 `layout`에 보관 상태를 넣어 M9 18의 `no_write_down`, M4 4의 `not_owner`와 M4 5의 철회 허용을 확인했다. |
| 15 | 가짜 서버 녹화와 브라우저 시험에서 실제 AI 안내를 확인했다. 운영용 실제 AI 촬영은 OmniRoute HTTP 200 확인까지 보류했다. |
| 16 | `web/chat/tests/test_thread_cards.py`에서 결제 요약과 확인 대기 카드 렌더링을 확인했다. 기존 컷을 대조 대상으로 둔다. |
| 17 | `test_live_p593_reset_owners`에서 실제 `handle`의 초기화 응답이 초기 상태와 일치했다. |

장면 09~11의 재촬영은 x402 결정과 M9 2-owner 결정 뒤 진행한다.

## 기존 공개 상태 결함

LIVE-P676에서 실제 AI 시도 횟수는 실행 응답의 단계에 있고 공개 조회로 전달하는 단계에는 없다. 이 때문에 일반 UI의 공개 조회로 만든 아바타 표시에서 시도 횟수가 빠진다. 기존 strict xfail은 공개 투영의 횟수 단언 하나를 감싼다. 재현 명령은 다음과 같다.

```bash
/home/box/gate-venv-t/bin/python -m pytest web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts -q -n 0 -rx
```

제품 코드 변경이 없어 변이 검사는 필요하지 않다. 전체 게이트는 통합 담당 범위다. 작업에 사용한 임시 폴더를 삭제했고 프로세스 목록과 실행 경로를 확인해 q838이 기동한 mesh 노드가 남아 있지 않음을 확인했다.
