보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/plaza_record.py` | 재현 모드 기본값, live 키 부재 시 종료 코드 3, 화면 상단 안내와 모델 이름, 키·기준 주소 미출력, 자기 서버·브라우저·노드만 종료 |
| `gateway/tests/test_plaza_record.py` | LIVE-P665 노드, 가짜 서버 live 3단계, 재현 프레임 수, 키와 주소 미포함 |
| `security/properties.md` | LIVE-P665 정의와 시험 노드 |
| `media/ui-compare/plaza-game-demo/plaza-record-replay.mp4` | 재현 모드 1–3단계 샘플 |
| `handoff/q818-report.md` | 실행 기록과 기준 커밋 |

기준 브랜치 integration/r21 작업 시작 HEAD는 `dba74ed9d3d694996c343c6ce6055492e0eeba97`이다. 보고 시점의 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`이다. 작업 브랜치는 `q818-plaza-live-recording-tool`이다. push하지 않았다. `gateway/gateway` 차이는 없다.

## 구현

`scripts/plaza_record.py`는 임시 포트에 하네스 서버를 띄우고 단계마다 `#plaza-game`과 단계 패널을 찍어 ffmpeg로 mp4를 만든다. `--mode` 기본값은 `replay`이다. `live`는 `POST /plaza/api/run`의 `assistant_mode=live`로만 연다. `OMNIROUTE_API_KEY`가 없으면 종료 코드 3과 `실제 AI 환경 설정을 사용할 수 없다.`를 내고 영상을 만들지 않는다. live 화면 상단에는 `실제 AI: 재현 보장 없음`이 있고, 상태의 `live_ai.model`만 덧붙인다. 키와 `GATEWAY_LLM_BASE_URL` 값은 표준 출력, 표준 오류, 화면에 남기지 않는다. 종료 시 이 프로세스가 연 브라우저, HTTP 서버, `RunStore.close()`의 노드만 닫는다.

재현 샘플은 `media/ui-compare/plaza-game-demo/plaza-record-replay.mp4`이다. 1440×1200, 프레임 3, 길이 1.500000초, 70942바이트이다. 명령은 `--mode replay --steps 1-3 --fps 2 --theme dark`이다.

## 실행

| 명령 | 결과 |
| --- | --- |
| `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_record.py -q -n 4` | 종료 코드 0. 작업 트리 루트에서 두 번 실행했다. 게이트 직후 메모리 부족으로 Chromium 기동이 한 번 실패했고, 이어서 `gateway` 디렉터리에서 같은 시험을 다시 실행해 `3 passed in 25.90s`, 종료 코드 0을 확인했다. |
| `gateway`에서 속성 표·보고서 머리 시험 | `122 passed in 6.40s`, 종료 코드 0. 대상은 `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_report_headers.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`이다. |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_OUT=/tmp/q818-ci-gate scripts/ci_gate.sh --only pytest` | 종료 코드 1. `1780 passed, 11 failed, 1 skipped, 3 errors`, 548.98초. 실패 목록에 `test_plaza_record.py`는 없다. 실패는 시간 초과, `private-B` 기동 종료, 브라우저 `Runtime.evaluate` 대기 초과이다. |
| 가짜 서버 live 1회 진행 | `POST /plaza/api/run` 200, `assistant_mode=live`, `live_ai.enabled=true`, `model=plaza-record`. 어댑터 세 개 부착 200. `advance` 200, 상태 `waiting_confirm`. 1단계 `allow` `ok` `private.write`, 2단계 `pending` `pending_owner_approval` `declassify.request`. 키 값은 출력하지 않았다. |
| 재현 샘플 ffprobe | `width=1440`, `height=1200`, `nb_read_frames=3`, `duration=1.500000`. 파일 바이트에 `Bearer `와 환경의 키·기준 주소가 없다. |

전체 게이트에서 실패한 시험은 `test_p19_signer_recovers_stale_socket_and_preserves_live_listener`, `test_live_p491_audit_request_pins`, `test_live_p614_repeat_json`, `test_live_p98_c16_text_output_has_no_secrets`, `test_live_p471_doc_command[freeze-property-references]`, `test_live_p616_rejects_address`, `test_output_omits_synthetic_tokens`, `test_live_p620_mimic_http`, `test_live_p506_scenario_roots_env_independence[B3-x402-sepolia-C]`, `test_live_p643_same_seed_audit_root`, `test_live_p505_recording_order_commands`, `test_live_p595_browser_reproducible`, `test_live_p595_browser_chain_verdict`, `test_live_p595_browser_displayed_roots`이다. M1 18단계 감사 루트 시험과 S1~S3 핀 시험은 이 목록에 없다. 기대값은 바꾸지 않았다.

모듈 결함으로 남길 xfail은 없다. live 1회 진행은 기존 판정 코드로 1단계를 허용하고 2단계에서 확인 대기로 멈췄다.

## 변이 검사

`gateway/gateway`를 수정하지 않았다. 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 통합 담당 실행은 `handoff/hr/mutlock2.sh --shards 3`이다.

## 커밋

| SHA | 내용 |
| --- | --- |
| `6f6ca38583d588c5533121f901917119a4b59657` | 보고서 초안 |
| `529737344878a21906983314aa63b4dd768bb0cf` | 녹화 스크립트 |
| `d8a7c067a803e93360311ea830040d6757d691c0` | 시험과 LIVE-P665 |
| `ac0c51e1c6213b26b0a6f78a3173d7764609b259` | 다른 장치 경로 저장 |
| `f1f1bde148801c137af3fcc5717df3882fcf822c` | 재현 샘플 mp4 |

샘플과 시험이 들어 있는 커밋은 `f1f1bde148801c137af3fcc5717df3882fcf822c`이다. 실행 기록을 담은 보고서 커밋은 `664f7fe4b7d5392d79bd7fdfbdbb57a580f61999`이다.
