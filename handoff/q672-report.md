보안 감사 대상

- `mesh/launch.py`의 필수 파일과 권한, TCP 포트, 주인별 노드 판정을 확인한다.
- `mesh/tests/test_launch_preflight.py`와 `security/properties.md`의 시험 및 속성 연결을 확인한다.
- `mesh/README.md`와 `handoff/memory-split/recording-order-r22-final.md`의 실행 순서를 확인한다.
- `handoff/q672-report.md`에 재현 결과와 검증 기록을 남긴다.

작업 시작 시 `integration/r21`은 `716fe5086901c61e695a9e92286536cc2083f235`다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 출력은 `4fee54f0d4d4cfaec2142fcd5118ca56ac18b493`다.

## 실행 기록

두 묶음은 각각 기본 2인 구성과 `--run-id m9`로 생성했다. 포트는 아래 `init` 명령에 적었고 호스트 기본값은 `127.0.0.1`이다. 포트 점유는 실행 스크립트의 TCP 소켓에 `bind`와 `listen`을 호출해 만들고 점검 뒤 소켓을 닫았다.

### 2인 묶음

`python -m mesh.launch init --out /tmp/q672-preflight-kcpa92l4/owners-2 --port-gateway 19720 --port-shared 19721 --port-private-a 19722 --port-private-b 19723` 종료 코드 0.

`python -m mesh.launch preflight --dir /tmp/q672-preflight-kcpa92l4/owners-2` 출력.

| 조건 | 종료 코드 | 항목 | 판정 | 이유 |
| --- | --- | --- | --- | --- |
| 정상 | 0 | files | PASS | 필수 파일 확인 |
| 정상 | 0 | token-mode | PASS | 토큰·키 파일 6개 모드 0600 |
| 정상 | 0 | ports | PASS | TCP 포트 4개 바인드 가능 |
| 정상 | 0 | owners | PASS | 주인 2명과 노드 4개 일치 |
| 뷰어 위상 파일 삭제 | 1 | files | FAIL | 필수 파일 없음 viewer/topology.json |
| 뷰어 위상 파일 삭제 | 1 | token-mode | PASS | 토큰·키 파일 6개 모드 0600 |
| 뷰어 위상 파일 삭제 | 1 | ports | PASS | TCP 포트 4개 바인드 가능 |
| 뷰어 위상 파일 삭제 | 1 | owners | PASS | 주인 2명과 노드 4개 일치 |
| 허브 토큰 파일 모드 0640 | 1 | files | PASS | 필수 파일 확인 |
| 허브 토큰 파일 모드 0640 | 1 | token-mode | FAIL | 0600 일반 파일 확인 실패 hub/secrets.json |
| 허브 토큰 파일 모드 0640 | 1 | ports | PASS | TCP 포트 4개 바인드 가능 |
| 허브 토큰 파일 모드 0640 | 1 | owners | PASS | 주인 2명과 노드 4개 일치 |
| 마지막 개인 노드 포트 점유 | 1 | files | PASS | 필수 파일 확인 |
| 마지막 개인 노드 포트 점유 | 1 | token-mode | PASS | 토큰·키 파일 6개 모드 0600 |
| 마지막 개인 노드 포트 점유 | 1 | ports | FAIL | TCP 바인드 실패 19723 |
| 마지막 개인 노드 포트 점유 | 1 | owners | PASS | 주인 2명과 노드 4개 일치 |
| 소켓 해제 | 0 | files | PASS | 필수 파일 확인 |
| 소켓 해제 | 0 | token-mode | PASS | 토큰·키 파일 6개 모드 0600 |
| 소켓 해제 | 0 | ports | PASS | TCP 포트 4개 바인드 가능 |
| 소켓 해제 | 0 | owners | PASS | 주인 2명과 노드 4개 일치 |
| 위상에서 마지막 개인 노드 제거 | 1 | files | PASS | 필수 파일 확인 |
| 위상에서 마지막 개인 노드 제거 | 1 | token-mode | PASS | 토큰·키 파일 6개 모드 0600 |
| 위상에서 마지막 개인 노드 제거 | 1 | ports | PASS | TCP 포트 3개 바인드 가능 |
| 위상에서 마지막 개인 노드 제거 | 1 | owners | FAIL | 주인과 노드 목록 불일치 |

정상 묶음의 `--json` 두 실행은 모두 종료 코드 0이고 출력이 바이트 단위로 일치했다.

```json
[{"item": "files", "verdict": "PASS", "reason": "필수 파일 확인"}, {"item": "token-mode", "verdict": "PASS", "reason": "토큰·키 파일 6개 모드 0600"}, {"item": "ports", "verdict": "PASS", "reason": "TCP 포트 4개 바인드 가능"}, {"item": "owners", "verdict": "PASS", "reason": "주인 2명과 노드 4개 일치"}]
```

### 3인 묶음

`python -m mesh.launch init --out /tmp/q672-preflight-kcpa92l4/owners-3 --port-gateway 19730 --port-shared 19731 --port-private-a 19732 --port-private-b 19733 --run-id m9 --port-private-c 19734` 종료 코드 0.

`python -m mesh.launch preflight --dir /tmp/q672-preflight-kcpa92l4/owners-3` 출력.

| 조건 | 종료 코드 | 항목 | 판정 | 이유 |
| --- | --- | --- | --- | --- |
| 정상 | 0 | files | PASS | 필수 파일 확인 |
| 정상 | 0 | token-mode | PASS | 토큰·키 파일 8개 모드 0600 |
| 정상 | 0 | ports | PASS | TCP 포트 5개 바인드 가능 |
| 정상 | 0 | owners | PASS | 주인 3명과 노드 5개 일치 |
| 뷰어 위상 파일 삭제 | 1 | files | FAIL | 필수 파일 없음 viewer/topology.json |
| 뷰어 위상 파일 삭제 | 1 | token-mode | PASS | 토큰·키 파일 8개 모드 0600 |
| 뷰어 위상 파일 삭제 | 1 | ports | PASS | TCP 포트 5개 바인드 가능 |
| 뷰어 위상 파일 삭제 | 1 | owners | PASS | 주인 3명과 노드 5개 일치 |
| 허브 토큰 파일 모드 0640 | 1 | files | PASS | 필수 파일 확인 |
| 허브 토큰 파일 모드 0640 | 1 | token-mode | FAIL | 0600 일반 파일 확인 실패 hub/secrets.json |
| 허브 토큰 파일 모드 0640 | 1 | ports | PASS | TCP 포트 5개 바인드 가능 |
| 허브 토큰 파일 모드 0640 | 1 | owners | PASS | 주인 3명과 노드 5개 일치 |
| 마지막 개인 노드 포트 점유 | 1 | files | PASS | 필수 파일 확인 |
| 마지막 개인 노드 포트 점유 | 1 | token-mode | PASS | 토큰·키 파일 8개 모드 0600 |
| 마지막 개인 노드 포트 점유 | 1 | ports | FAIL | TCP 바인드 실패 19734 |
| 마지막 개인 노드 포트 점유 | 1 | owners | PASS | 주인 3명과 노드 5개 일치 |
| 소켓 해제 | 0 | files | PASS | 필수 파일 확인 |
| 소켓 해제 | 0 | token-mode | PASS | 토큰·키 파일 8개 모드 0600 |
| 소켓 해제 | 0 | ports | PASS | TCP 포트 5개 바인드 가능 |
| 소켓 해제 | 0 | owners | PASS | 주인 3명과 노드 5개 일치 |
| 위상에서 마지막 개인 노드 제거 | 1 | files | PASS | 필수 파일 확인 |
| 위상에서 마지막 개인 노드 제거 | 1 | token-mode | PASS | 토큰·키 파일 8개 모드 0600 |
| 위상에서 마지막 개인 노드 제거 | 1 | ports | PASS | TCP 포트 4개 바인드 가능 |
| 위상에서 마지막 개인 노드 제거 | 1 | owners | FAIL | 주인과 노드 목록 불일치 |

정상 묶음의 `--json` 두 실행은 모두 종료 코드 0이고 출력이 바이트 단위로 일치했다.

```json
[{"item": "files", "verdict": "PASS", "reason": "필수 파일 확인"}, {"item": "token-mode", "verdict": "PASS", "reason": "토큰·키 파일 8개 모드 0600"}, {"item": "ports", "verdict": "PASS", "reason": "TCP 포트 5개 바인드 가능"}, {"item": "owners", "verdict": "PASS", "reason": "주인 3명과 노드 5개 일치"}]
```

## 검증 범위

- 변이 검사 대상인 `gateway/gateway` 제품 코드 변경이 없어 변이 검사는 필요하지 않다.
- 새 시험은 `LIVE-P523`의 판정과 출력 재현성을 다룬다. 기존 시나리오 시험으로 감사 루트를 확인한다.
- 구현 커밋은 `1cf3c9c82bf1c8303f8b4383fd06b0f1bfbce3d8`, 시험·속성·문서 커밋은 `9cc923687cd5a78d0dc4822dd2235573d231efe6`, 도움말 보완 커밋은 `2c5c7562a12d3b31932fd008a866df7071bb21f1`이다.

- HTTPS 3인 묶음은 루프백 포트 19750~19754에서 네 항목 PASS와 종료 코드 0을 반환했다. `machine-C/tls/server.pem` 삭제 후 `files`만 FAIL이고 종료 코드는 1이었다.
- 첫 게이트 실행에서 보고서의 SHA-256 출력 해시를 커밋 SHA로 읽은 `test_live_p623_report_commit_shas`가 실패했다. 보고서에는 JSON 원문과 바이트 비교 결과를 기록했다.

## 시험 결과

- `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4`는 재실행에서 101건 통과, 종료 코드 0이다. 첫 실행은 기존 `test_live_p480_p481_m9_owner_roots`의 상태 조회에서 `RuntimeError: state read failed`가 발생해 감사 루트 비교까지 진행되지 않았다.
- `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`, `test_recording_order_commands.py`, `test_m9_ports_consistent.py`를 `-q -n 4`로 실행해 종료 코드 0을 확인했다.
- `scripts/ci_gate.sh --only pytest` 재실행은 1600건 통과, 1건 건너뜀, 종료 코드 0이다. `scripts/ci_gate.sh --only roots`는 S1~S3 핀과 M9 감사 루트 일치를 확인했고 종료 코드는 0이다.
- `git diff --check`는 종료 코드 0이다. M1 18단계 픽스처, S1~S3 공식 핀, 기존 mesh 시험의 작업 시작점 대비 diff는 비어 있다.
- 실행 기록 커밋은 `538cc9ebf1275b9e086d358a42dba06017a9041f`이며, 게이트 재실행 기준은 `4e5f9262a69a2874af8f7e3101deaf2c5e692fb6`이다.
