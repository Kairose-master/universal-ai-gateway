보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `scripts/media_refresh.py` | `--only compare\|replay\|fake-live\|all`, `--dry-run`, `--out-dir`, `--theme`. 비교 이미지, 재현 1–19단계, 가짜 서버 live 1–3단계의 순서. 종료 코드 2·3. 키는 자식 환경에만 있고 출력과 파일에 없음 |
| `gateway/tests/test_media_refresh.py` | dry-run 명령 목록, 옵션 오류, PATH를 비운 도구 안내, 키 형태, 시드 42 감사 루트 1건. 문서 문자열은 `(속성 ID 없음)` |
| `media/ui-compare/plaza-game-demo/README.md` | `plaza-record-fake-live.mp4` 행과 다시 만드는 명령 |
| `media/ui-compare/plaza-game-demo/plaza-record-fake-live.mp4` | 실제 생성한 H.264. 상단 안내 `실제 AI: 재현 보장 없음` |
| `security/properties.md` | `LIVE-P681` 정의와 시험 노드 다섯 개 |
| `handoff/q834-report.md` | 아래 실행 표와 커밋 |

작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `1b0d77ba7b90c58ff3cf1651d63b7b089ba4182f`이다. 그 커밋은 `f10a873`의 후손이다. 동결은 2026-12-09이다. 작업 브랜치는 `q834-media-refresh-script`이고 push하지 않았다.

## 감사자가 볼 동작

`scripts/media_refresh.py`는 세 단계를 한 프로세스로 잇는다. compare는 `scripts/ui_compare.py`로 PNG와 목차를 쓴다. replay는 `scripts/plaza_record.py --mode replay --steps 1-19 --fps 1`이다. fake-live는 `scripts/fake_openai_server.py --port 0 --fault none --seed 42`를 새 프로세스 그룹으로 띄우고, 준비 줄의 루프백 포트로 `GATEWAY_LLM_BASE_URL`을 만들어 `--mode live --steps 1-3 --fps 1`을 녹화한다. 키는 `q834-`와 `secrets.token_hex`로 실행 중에만 만들고 자식 환경 변수로 넘긴다. 표준 출력, 표준 오류, 인자 목록에는 그 값을 쓰지 않는다. 끝난 뒤 그 프로세스 그룹에 종료 신호를 보낸다. ffmpeg, Chromium, Pillow 가운데 없으면 종료 코드 3과 `필요한 도구가 없다.`이다. 잘못된 옵션은 종료 코드 2와 `옵션이 올바르지 않다.`이다. `--dry-run`은 명령 줄만 출력하고 파일을 만들지 않는다.

게이트웨이 제품 코드 `gateway/gateway`는 변경하지 않았다. 보안 판정은 녹화와 감사 시험이 호출한 기존 모듈의 반환값이다. 모듈 결함으로 남긴 xfail은 없다. 재현 녹화와 가짜 서버 녹화가 종료 코드 0으로 끝났고, 시드 42 감사 루트 시험도 통과했다.

## 커밋

| 커밋 | 내용 |
| --- | --- |
| `5dbe440b456ccfa634d097f9c7cf4916cf2e6038` | 보고서 초안 |
| `a84c503a8e363643c127a1b1f59d8daf4b9cc563` | `scripts/media_refresh.py` |
| `790fcbb19756f981fae3b6af94894ad93d510eae` | 시험과 `LIVE-P681` |
| `08074c2b05694a1f8db284770467a0a2d86286ab` | `plaza-record-fake-live.mp4`와 목록 |
| `af52ff58e22a1da3669f6f03fd0168749c9b37bc` | 실행 결과 보고서 |

## 실행

명령의 현재 디렉터리는 저장소 루트이고 인터프리터는 `/home/box/gate-venv-t/bin/python`이다. 녹화 실행에서는 `OMNIROUTE_API_KEY`와 `GATEWAY_LLM_BASE_URL`을 환경에서 뺐다.

| 명령 | 종료 코드 | 결과 |
| --- | --- | --- |
| `--dry-run --only all --theme dark --out-dir /tmp/q834-dry-a` 두 번 | 0 | 표준 출력 바이트가 같다. 명령 4줄. 파일 없음 |
| `--only replay --dry-run --theme light` | 0 | `plaza_record.py --mode replay --steps 1-19 --fps 1 --theme light` 한 줄 |
| `--only fake-live --dry-run` | 0 | 가짜 서버 `--port 0 --fault none --seed 42`, 이어서 live `--steps 1-3` |
| `--only nope` | 2 | 표준 오류 `옵션이 올바르지 않다.` |
| `PATH=/tmp/q834-empty-path --only compare` | 3 | `필요한 도구가 없다. ffmpeg, Chromium, Pillow를 확인한다. 없는 항목: ffmpeg.` 출력 디렉터리 없음 |
| `--only compare --out-dir /tmp/q834-compare-out --theme dark` | 0 | 아래 비교 표. PNG 10장과 `README.md` |
| `--only replay --out-dir /tmp/q834-replay-out --theme dark` | 0 | `재현`, `프레임 19`. mp4 307435바이트, 1440×1200, 19프레임, 19.0초 |
| `--only fake-live --theme dark --out-dir media/ui-compare/plaza-game-demo` | 0 | `실제 AI: 재현 보장 없음`, `모델 plaza-rehearsal`, `프레임 3`. mp4 82807바이트, 1440×1200, 3프레임, 3.0초 |
| `pytest gateway/tests/test_media_refresh.py -q -n 2` | 0 | 10건 통과 |
| 속성 표·경로·노드·문서 ID·보고서 머리 시험 | 0 | `test_properties_table_format.py`, `test_properties_test_paths.py`, `test_properties_nodes_exist.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_report_headers.py` |

dry-run all의 명령은 다음 순서다.

1. `scripts/ui_compare.py --pairs media/ui-compare/pairs.json --out <out>/compare`
2. `scripts/plaza_record.py --mode replay --steps 1-19 --fps 1 --theme dark --out <out>/plaza-record-replay.mp4`
3. `scripts/fake_openai_server.py --port 0 --fault none --seed 42`
4. `scripts/plaza_record.py --mode live --steps 1-3 --fps 1 --theme dark --out <out>/plaza-record-fake-live.mp4`

비교 단계가 쓴 파일이다.

| 경로 | 바이트 |
| --- | ---: |
| `/tmp/q834-compare-out/compare/01-하네스-광장-단계-패널-omp-터미널-톤.png` | 265264 |
| `/tmp/q834-compare-out/compare/02-하네스-광장-완료-화면-다크.png` | 605163 |
| `/tmp/q834-compare-out/compare/03-하네스-광장-라이트.png` | 313392 |
| `/tmp/q834-compare-out/compare/04-채팅-넓은-스레드-라이트.png` | 175216 |
| `/tmp/q834-compare-out/compare/05-채팅-대화-스레드.png` | 699904 |
| `/tmp/q834-compare-out/compare/06-채팅-도구-호출-확인-대기-카드.png` | 271495 |
| `/tmp/q834-compare-out/compare/07-채팅-입력창.png` | 238856 |
| `/tmp/q834-compare-out/compare/08-광장-메모리-지도.png` | 347905 |
| `/tmp/q834-compare-out/compare/09-아바타-광장-게임-시각화.png` | 443866 |
| `/tmp/q834-compare-out/compare/10-감사-화면-다크.png` | 213357 |
| `/tmp/q834-compare-out/compare/README.md` | 2864 |

가짜 서버 영상의 1프레임과 3프레임을 추출해 보았다. 상단 안내는 `실제 AI: 재현 보장 없음 모델 plaza-rehearsal`이다. 3프레임은 3단계 `확인 대기`이고 주인 A 확인이 켜져 있다. 공용 게시판은 0건이다. mp4 바이트에서 `sk-` 형태, `Bearer`, `OMNIROUTE_API_KEY` 검색은 0건이다.

재현 녹화와 가짜 서버 녹화 뒤에 `plaza-record` 임시 디렉터리의 `mesh.node`는 남아 있지 않았다. 다른 작업의 `mesh.node`는 종료하지 않았다.

## 시험과 핀

`LIVE-P681` 시험은 dry-run 명령, 옵션 오류, 도구 없음, 키 형태, 시드 42 두 실행의 노드 감사 루트이다. 감사 루트 시험은 `python -m mesh.harness_plaza --dir DIR --seed 42 --auto --json`을 서로 다른 디렉터리에서 두 번 실행하고, 새 프로세스 그룹으로 띄운 뒤 그룹에 종료 신호를 보낸다. 기대 루트 값은 기존 핀 파일에서 가져오지 않았고, 두 실행이 서로 같은지만 확인한다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 수정하지 않았다. 그 시험은 이번 브리프에서 다시 실행하지 않았다. `mesh/rules`와 `mesh/tests/test_rules_registry.py`도 수정하지 않았다.

변이 검사는 필요하지 않다. `gateway/gateway`를 변경하지 않았고 `handoff/hr/mutlock2.sh`는 실행하지 않았다. `scripts/ci_gate.sh`와 `scripts/final4.sh`도 실행하지 않았다.

## 범위 밖

`gateway/gateway`와 계약 모듈 `mesh/harness_plaza.py`, `mesh/harness_audit.py`, `sdk/assistant_adapters/plaza_attach.py`, `web/harness`, `deploy/builder_app.py`는 고치지 않았다.
