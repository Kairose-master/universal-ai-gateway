보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `mesh/harness_plaza.py` | 주인·노드 구성, 단계 번호, 확인 순서, 모임의 필수 서명과 제출 서명 |
| `web/harness/api.py` | 초기화 본문의 정수 검사, 실행 교체와 이전 노드 종료 |
| `mesh/tests/test_harness_plaza_two_owner.py` | 단계·판정·감사 표, 세 주인 기준 바이트 |
| `web/harness/tests/test_reset_owners.py` | 초기화 오류 응답, 실제 빌더 경유 응답 재현, 화면 실행 버튼 |
| `security/properties.md` | LIVE-P593과 시험 노드 연결 |
| `handoff/q745-report.md` | 기준 동작, 실행 근거와 재현 명령 |

기준 커밋은 `efac530`이다. `feat/r21-multihost`에 있던 다른 작업의 변경과 분리하기 위해 `wt-int21`에서 `q745-harness-two-owner` 작업 사본을 만들었다. 보고서 초안은 `0c64f93`에 커밋했다.

## 기준 동작

| 경로 | 실제 확인 | q745 작업 |
| --- | --- | --- |
| `HarnessPlazaRun` | 기준에서 `owners=2`는 `ValueError`다. 기본 CLI 실행은 18단계와 5개 노드로 완료됐다. | 두 주인 상태, 연결, 단계와 서명을 지원한다. |
| `mesh.scenarios.m9_plaza --owners 2` | 시드 42에서 `m9-2owner` 14단계 실행이 `ok`로 끝났다. 4개 감사 체인과 교차 연결 12건이다. | 단계와 주인 구성의 기준으로 사용했다. |
| `mesh.rehearsal --owners 2` | `--dir`과 `--out`을 지정한 실행에서 14단계 전부 통과를 표시했다. | 기존 절차로 재확인했다. |
| `RunStore`, `POST /plaza/api/reset` | 기준에서 본문 `{"owners":2}`를 보내니 200과 A·B·C 상태가 반환됐다. | 생성과 초기화에 2·3을 받는다. 빈 본문과 빈 객체는 기존 세 주인 초기화를 수행한다. |
| `handoff/m9-two-owner-switch-plan.md` | 문서에 명시된 단계 7–9·12 제외, 단계 14의 비서 B 읽기, 두 주인 감사 루트가 시나리오 실행과 일치했다. | 하네스에도 같은 구성과 단계 번호를 적용했다. |

## 실제 실행 비교

| 단계 | 두 주인 | 세 주인 |
| --- | --- | --- |
| 1·2·3 | A 저장·요청·확인. `allow ok 200`, `pending pending_owner_approval 202`, `allow ok 200` | 같은 순서와 판정 |
| 4·5·6 | B 저장·요청·확인. `allow ok 200`, `pending pending_owner_approval 202`, `allow ok 200` | 같은 순서와 판정 |
| 7·8·9 | 단계 제외 | C 저장·요청·확인. `allow ok 200`, `pending pending_owner_approval 202`, `allow ok 200` |
| 10·11 | A·B가 프로필 두 건을 읽는다. 각각 `allow ok 200` | A·B가 프로필 세 건을 읽는다. 각각 `allow ok 200` |
| 12 | 단계 제외 | C가 프로필 세 건을 읽는다. `allow ok 200` |
| 13 | A·B 서명으로 모임이 공용에 올라간다. `allow ok 200` | A·B·C 서명으로 모임이 공용에 올라간다. `allow ok 200` |
| 14 | B가 모임을 읽는다. `allow ok 200` | C가 모임을 읽는다. `allow ok 200` |
| 15 | A 서명 제출. `deny missing_owner_signature 403` | A·B 서명 제출. `deny missing_owner_signature 403` |
| 16·17·18 | A 개인 읽기 뒤 쓰기와 A·B 전원 서명 모임이 거부된다. `allow ok 200`, `deny no_write_down 403`, `deny no_write_down 403` | 모임에는 A·B·C 전원 서명이 들어간다. 판정은 같다. |
| 코어 감사 검증 | 성공. 4개 노드, 41행, 교차 연결 12건 | 성공. 5개 노드, 53행, 교차 연결 16건 |
| 공개 감사 요약 | 성공. 4개 노드, 41행, 교차 연결 12건 | 기준과 같은 검증 실패. 4개 노드, 49행, 교차 연결 14건 |
| 개인 원문 | 두 실행 각각 공용 저장소·감사·로그·작업 JSON·결과에서 0건 | 같은 범위에서 0건 |

두 주인 빌더 실행은 같은 상태에서 두 번 시작했다. 연결, 실행, 타 주인 확인 거부, 각 주인의 확인, 상태 및 감사 응답의 본문 바이트가 모두 같았다. 세 번째 주인의 연결과 확인은 모두 `{"ok":false,"reason":"unknown_owner"}`였다.

| 바이트 비교 | SHA-256 |
| --- | --- |
| 두 주인 CLI 실행 두 건 | `18587c022882d755964e0e48fb0269026c5cecaa858eafa290520a4a00cc4b46` |
| 두 주인 공개 감사 두 건 | `9f0576f851a90d77cf4c6af06dfecd69789802688e7f83c28827d6f85e52a324` |
| 세 주인 CLI 기준·변경 후 | `0c3915ce0a0e40b055a6a01a3256c5012bbc06643796f899438aa6f7fb24c938` |
| 세 주인 공개 감사 기준·변경 후 | `367f7432c924a9beb029269e9611e1f2e56c028c09130391e596d69a76c0a6ba` |

## 재현과 결함

저장소 루트에서 실행한다.

```sh
export PYTHONPATH=gateway:.
PY=/home/box/gate-venv-t/bin/python
Q745_RUN=$(mktemp -d)
for name in first second; do
    "$PY" -m mesh.harness_plaza --dir "$Q745_RUN/$name" --seed 42 --owners 2 --auto --json > "$Q745_RUN/$name.json"
    "$PY" -m mesh.harness_audit "$Q745_RUN/$name" --json > "$Q745_RUN/$name-audit.json"
done
cmp "$Q745_RUN/first.json" "$Q745_RUN/second.json"
cmp "$Q745_RUN/first-audit.json" "$Q745_RUN/second-audit.json"
"$PY" -m mesh.scenarios.m9_plaza --dir "$Q745_RUN/scenario" --seed 42 --owners 2
"$PY" -m mesh.rehearsal --dir "$Q745_RUN/rehearsal" --out "$Q745_RUN/rehearsal.json" --owners 2
```

| 결함 | 재현 명령 | 관찰 |
| --- | --- | --- |
| `web/harness/static/harness.js`의 실행 버튼 | `"$PY" -m pytest web/harness/tests/test_reset_owners.py::test_live_p593_two_owner_ui_advance -q --runxfail` | 실제 RunStore에서 A·B가 연결된 준비 상태를 받았고, 화면의 `advanceEnabled`가 `false`를 반환했다. 버튼 검사만 `xfail(strict=True)`로 표시했다. |
| `mesh/harness_audit.py`와 `mesh/verify_audit.py`의 세 주인 공개 검증 | `"$PY" -m pytest mesh/tests/test_harness_plaza_two_owner.py::test_live_p593_three_owner_public_audit -q --runxfail` | 공개 검증 범위에서 private-C가 빠져 연결 두 건의 대상이 확인되지 않는다. 공개 요약의 `ok` 검사만 `xfail(strict=True)`로 표시했다. |

## 검증과 커밋

- 수용 명령 `python -m pytest mesh/tests/test_harness_plaza_two_owner.py web/harness -q`는 28 passed, 2 xfailed다.
- 기존 코어 시험과 M1·S1~S3 핀 검사는 3 passed다. M1을 별도로 실행해 18단계와 4개 노드의 감사 루트 및 레코드 수가 픽스처와 일치함을 확인했다.
- `scripts/ci_audit_roots.py`는 S1~S3 공식 루트가 모두 일치했다. `scripts/ci_scenario_roots.py M9 M9-2owner`도 두 구성의 핀이 일치했다.
- 변경 범위에 `gateway/gateway`가 없어 변이 검사는 필요하지 않다.
- 코어 `994aabd`, API `b841786`, 시험과 속성 `8f0d400`, 기존 코어 호출 호환 `1682daf`에 커밋했다.
- 문서 속성 ID 검사 두 파일과 보고서 SHA 검사에서 118건이 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`의 첫 실행에서는 `test_live_p554_occupied_port`가 19171–19190 범위의 루프백 포트를 확보하지 못했다. 같은 시험의 단독 재실행과 전체 게이트 재실행이 통과했다. 전체 재실행은 1629 passed, 1 skipped, 29 xfailed다.
- 실행 결과와 결함을 기록한 보고서 커밋은 `3e38dbcbc51a36659b877c822d10a612662e2827`이다.
