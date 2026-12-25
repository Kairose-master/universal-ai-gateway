보안 감사 대상

- `scripts/plaza_record.py`는 live 화면을 읽을 때 실행 모드 변경 이벤트를 보내지 않는다. 이미 생성된 실행의 공개 상태와 감사 자료로 시점을 정하고, 아바타·말풍선·강조된 단계 행이 각 경계 안에 들어온 프레임을 캡처한다.
- `gateway/tests/test_plaza_record.py`는 브라우저 없이 선택자·뷰포트·클리핑 경계를 검증한다. 가짜 모델 서버 스모크는 CLI의 MP4 프레임 수와 산출물의 인증 정보 흔적을 확인한다.
- `security/properties.md`는 LIVE-P692를 경계 시험과 녹화 스모크에 연결한다.
- `handoff/q846-report.md`는 기준, 재현 절차, 검증 결과와 변경 커밋을 기록한다.

## 기준과 커밋

- 작업 사본은 `/workspace/kakao-gateway/wt-q846`이고 브랜치는 `q846-plaza-record-live-avatar`다.
- 작업 시작 때 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`였다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `0e4c0f281d850a711c37a7abd4390c014c2a6c6d`였다.
- `git merge-base ef76afb 66c7e54`의 결과는 `66c7e54`다. 명시된 작업 사본 명령의 시작점인 `integration/r21`을 적용했다.
- 첫 커밋은 보고서 초안 `efcf2c7174b137c09d1f3dff0d9d0d1c5c3d2339`다. 녹화 수정은 `072f66f86cb6982bb92f1a2db956d944d5a1fe7d`다. 속성 및 시험은 `140ab1332ff2a608e0fa774fa08ca91b4a5c397a`와 `76b3696713bc51a15c7f62462d0b6527fbbe0b94`에 있다.
- 검증 결과를 기록한 커밋은 `b585ba7a04bacab813c4a844e42f45547c15c428`다.

## 원인과 재현

기준의 `scripts/plaza_record.py`와 `handoff/plaza-live-ai.md`, `wt-r21/handoff/ht-demo-video-kit.md`의 녹화 절을 확인했다. 기준 커밋에서 아래 기존 스모크를 실행하면 가짜 모델 서버가 연결되고 지정한 pytest 임시 디렉터리에 1~3단계의 `live.mp4`가 생긴다.

```bash
/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_plaza_record.py::test_live_p665_live_mp4 -q -n 2 --basetemp "$demo_tmp"
```

기준 녹화기를 실행하면서 캡처 직전의 DOM 경계를 측정했다. 뷰포트는 1440×1200이었고 지도는 가로 560~880px, 세로 778~1140px에 놓였다. 1~3단계의 `freeze` 시점은 각각 10, 31, 52였다. 세 프레임의 `.pg-progress`가 비어 있고 `.pg-avatar`는 변환 없이 SVG 원점에 겹쳤다. 말풍선은 `visibility`가 설정되기 전에 가로 455~665px에 놓였다. 지도보다 왼쪽으로 105px 벗어난 범위다.

기존 녹화기는 이미 live로 열린 화면의 `#assistant-mode`에 합성 변경 이벤트를 보냈다. 화면의 변경 처리기는 같은 모드에서도 광장 슬롯을 다시 그린다. 기존 준비 조건은 단계 행과 지도 요소의 존재만 확인했고, 말풍선 대기가 8초를 넘긴 뒤에도 캡처를 계속했다. 마지막 검증은 광장과 단계 패널이 뷰포트와 일부 겹치면 통과했다.

수정 후에는 화면이 서버의 실행 모드를 표시할 때까지 기다리고, 1440×960 영역에 광장 지도와 단계 패널을 나란히 둔다. `#plaza-game` 안에서 요청한 단계, 위치가 적용된 아바타 세 개, 표시된 말풍선을 확인한다. 글꼴 로딩 뒤 말풍선 너비를 넘는 줄을 SVG 배경 안에 맞춘다. 지도와 캡처 경계, 강조된 단계 행을 검사한 뒤 고정 시점의 PNG를 찍는다. 준비 시간 초과 또는 클리핑이 있으면 녹화를 실패 처리한다.

## 녹화와 속성 시험

| 확인 | 실행 결과 |
| --- | --- |
| 기준 live 1~3 | 종료 코드 0과 MP4를 재현했다. 세 프레임 모두 지도 경계에서 아바타와 말풍선이 잘렸다. |
| 수정 live 1~3 | 가짜 모델 서버와 실제 하네스에서 MP4 세 프레임을 확인했다. 왼쪽 말풍선은 지도 가장자리에서 5px 안쪽에 있었다. 세 아바타와 말풍선 글자가 각 경계 안에 들어왔다. |
| 수정 live 1~19 | 단일 Chromium으로 순차 캡처했다. `ffprobe` 결과는 1440×960, 19프레임, 9.5초였다. 각 단계에서 표시된 말풍선과 아바타 세 개의 경계 검사를 통과했다. 1~3단계의 PNG는 앞선 실행과 바이트가 같았다. PNG 19개, MP4와 실행 출력의 키 형태 검사 결과는 0건이었다. |
| 종료 코드와 재현 녹화 | `test_live_p665_missing_key`와 `test_live_p665_replay_frames`가 통과했다. 두 재현 녹화는 각각 두 프레임이었다. |
| LIVE-P692와 문서 | `test_live_p692_capture_bounds`, `test_live_p665_live_mp4`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`가 통과했다. |

실제 모델 대신 루프백 가짜 모델 서버를 사용했다. 녹화물과 검증용 PNG는 임시 산출물이다.

## 하네스와 광장 통합 시연

실제 빌더와 `RunStore`를 사용하는 `deploy/tests/test_plaza_e2e.py::test_live_p590_plaza_e2e`와 `mesh/tests/test_harness_integration.py::test_live_p590_harness_integration`을 실행했다. 빌더의 Chromium 재현 흐름은 `gateway/tests/test_plaza_ui_e2e.py::test_live_p669_replay`로 실행했다. 아래 공용 메모리 수와 거부 사유는 같은 빌더 구현을 루프백으로 실행해 실제 API 응답에서 읽었다.

| 설계 순서 | 실행 결과 |
| --- | --- |
| H-0 | `python -m deploy.endpoint_check --base "$base" --surface demo --extra --plaza --json`의 18행이 통과했다. |
| H-1 | Chromium의 재현 모드에서 A·B·C를 연결하고 연결 배지를 확인했다. API에서 세 SDK 연결 기록과 해시를 대조하고, 연결 전 실행 요청이 막혔음을 확인했다. |
| H-2 | 실행 후 3단계에서 A가 대기했다. 다른 주인의 확인 요청은 `not_your_confirmation`을 반환했고 대기 상태와 공용 메모리 0건을 유지했다. |
| H-3 | 3·6·9단계에서 A·B·C의 각 확인 뒤 공용 프로필이 1·2·3건으로 늘었다. |
| H-4 | 13단계에서 A·B·C의 확인을 차례로 받은 뒤 모임 제안을 포함해 공용 메모리가 4건이 됐다. |
| H-5 | 15단계 판정은 HTTP 403, `missing_owner_signature`였다. 공용 메모리는 4건이었다. |
| H-6 | 17·18단계 판정은 HTTP 403, `no_write_down`이었다. 공용 메모리는 4건이었다. |
| H-7 | 19단계 판정은 HTTP 403, `not_owner`였다. 실행 완료와 공용 메모리 4건을 확인했다. |
| H-8 | 실제 감사 API와 Chromium 감사 화면에서 체인 검증 허용, 노드 5개, 교차 연결 17개, 감사 55행을 확인했다. 화면에 표시된 감사 루트를 CLI 결과와 대조했다. |
| H-9 | `bash scripts/harness_plaza_repro.sh`가 `harness-plaza repro OK`를 출력했다. 실제 API 통합 시험에서도 시드 42 두 실행의 전체 응답 바이트와 노드 감사 루트가 일치했다. |

`gateway/tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned`는 M1의 감사 루트를 기존 핀과 대조해 통과했다. 빌더 종단 시험은 S1~S3의 공식 핀과 MCP 표면의 광장 HTTP 404를 확인했다. 기존 SDK 연결, 화면 계약, 규칙 등록 시험도 통과했다. 테스트는 순차 실행하고 pytest 병렬도를 `-n 2`로 제한했다. 계약 모듈의 추가 결함은 관찰하지 않았고 xfail을 추가하지 않았다. 이번 변경에는 게이트웨이 제품 코드가 포함되지 않아 변이 검사는 필요 없다. 자원 규칙에 따라 전체 게이트와 변이 검사는 실행 범위에서 제외했다.

종료 전에 `ps -eo pid,ppid,args | grep mesh.node`로 이 작업에서 띄운 노드가 남아 있지 않음을 확인했다. 전용 임시 폴더를 삭제했다.
