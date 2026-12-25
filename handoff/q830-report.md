보안 감사 대상

| 변경 파일 | 감사 확인 지점 |
| --- | --- |
| `scripts/ui_snapshot_guard.py` | 루프백 캡처, 64비트 평균 해시, 비교 종료 코드 |
| `handoff/ui-snapshot-baseline.json` | 화면과 테마별 실제 캡처 결과 |
| `handoff/ui-snapshot-guard.md` | 기준 기록 및 확인 절차 |
| `gateway/tests/test_ui_snapshot_guard.py` | 판정 경계 및 재현성 |
| `security/properties.md` | LIVE-P677과 시험 연결 |
| `handoff/q830-report.md` | 실행 결과와 기준 SHA |

작업 시작 시 `integration/r21`은 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `cf42352905677055b44f25bbf110544fb8d7f45c`이다.

## 확인 결과

- 스냅샷 기준은 Chromium에서 직접 기록한 1440×810 화면 14종이다. 상태와 x402 화면은 제품의 다크 팔레트를 두 브라우저 테마 설정에서 그대로 렌더링한다.
- 빌더 데모의 정상 Host 검사와 라우팅을 거쳐 하네스 화면과 감사 API를 읽는다. 감사 캡처에 필요한 실행은 실제 하네스가 지정한 주인의 확인으로 진행한다.
- 새 시험, 문서 속성 검사 두 파일, M1·S1~S3 핀 시험을 함께 실행한 첫 확인은 종료 코드 0이다. 제품 코드, 핀, 기존 기대값은 편집 대상에서 제외했다.
- `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh`는 `harness-plaza repro OK`를 출력했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest`는 1699 통과, 143 실패, 4 건너뜀, 30 xfail을 집계했다. 루프백 연결 및 하위 프로세스 시간 초과와 xdist 워커 종료가 발생했다. 새 재현성 시험은 이 실행에서 메시 노드의 20초 기동 제한에 도달했다. 전체 실행 로그는 이 환경의 `/tmp/tmp.W7tPnQnAoM/pytest.log`에 있다.
- 실제 하네스 재현 중 하위 명령 시간 초과를 별도로 관측했다. 재현 명령은 `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_ui_snapshot_guard.py::test_live_p677_same_seed_audit_root -q`다. 실패한 하위 명령은 `mesh.assistant shared-read`였고 기존 `mesh/run_demo.py`의 60초 제한에 도달했다. 같은 시험이 다른 실행에서 통과해 결함을 특정할 수 없었다.
- 제품 코드 변경이 없어 변이 검사는 필요하지 않다.

## 통합 동작 확인

| 단계 | 실제 관측 |
| --- | --- |
| H-0 | 같은 빌더 데모 표면에서 `deploy.endpoint_check --surface demo --extra --plaza` 18개 통과 |
| H-1 | 실제 RunStore에 주인 3명 연결, 시드 42 |
| H-2 | 실제 API에서 다른 주인 확인에 `not_your_confirmation`, 공용 메모리 0건, 실행 상태 동일 |
| H-3 | 단계 3·6·9에서 HTTP 200, 공용 메모리 1·2·3건 |
| H-4 | 단계 13에서 HTTP 200, 공용 메모리 4건 |
| H-5 | 단계 15에서 HTTP 403 `missing_owner_signature`, 공용 메모리 4건 |
| H-6 | 단계 17·18에서 HTTP 403 `no_write_down`, 공용 메모리 4건 |
| H-7 | 단계 19에서 HTTP 403 `not_owner`, 공용 메모리 4건, 실행 완료 |
| H-8 | 실제 감사 API의 체인 검증 허용, 교차 연결 17개, 55행, 루트 5개 |
| H-9 | 두 자동 실행의 JSON 바이트 일치 |

H-1~H-8의 판정은 실제 `web.harness.api.handle`과 `RunStore`를 통해 확인했다. H-0과 스냅샷의 하네스·감사·광장 화면은 실제 빌더의 `/plaza/` 연결을 사용했다.

최종 코드와 기준 파일이 포함된 검증 대상 커밋은 `212e514c9f2c767989abe2d8711bb8ee8f975598`이다. 최종 집중 검증은 새 시험 11개, 문서 속성 참조, M1·S1~S3 핀, 빌더 광장 브라우저 재현, 메시 규칙 등록을 포함해 138개가 통과했다. 별도 CLI 실행에서 `python -S`로 Pillow를 제외하면 안내와 종료 코드 3, `--threshold 65`는 안내와 종료 코드 2를 확인했다.

## 최종 브라우저 캡처

Chrome for Testing 159.0.8154.6, Pillow 13.0.0에서 실행했다. 한글 기본 글꼴 조회 결과는 NanumGothic이다. 초기 확인에서 감사 라이트 화면의 축소 밝기가 정수 반올림 경계에 걸려 해시 1비트가 달라졌다. 감사 표의 비동기 렌더링을 기다리고 각 셀의 평균 밝기를 소수점 정밀도로 유지한 뒤 기준을 다시 기록했다.

| 실행 | 결과 |
| --- | --- |
| `--record` 두 회 | 14개 해시와 크기를 기록했고 `cmp`에서 JSON 바이트 일치 |
| `--check` 기본 임계값 | 14개 허용 범위, 종료 코드 0 |
| `--check --threshold 0` | 14개 해시와 크기 일치, 종료 코드 0 |
| 채팅 다크 기준 해시의 11비트를 바꾼 임시 JSON으로 `--check` | `chat-dark` 한 행, 거리 11, 크기 1440×810, 종료 코드 1 |

## 전체 pytest 재실행

같은 pytest 전용 게이트가 종료 코드 0으로 끝났다. pytest 최종 결과는 1839 통과, 1 건너뜀, 36 xfail이다. 새 xfail을 추가하지 않았다. 재실행 로그는 이 환경의 `/tmp/q830-snapshots.QBKWlf/gate-retry/pytest.log`에 있다. 최종 파일에서 `python -m pytest gateway/tests/test_ui_snapshot_guard.py -q`를 단독으로 실행해 11개 통과를 확인했다.
