# q484 시나리오 감사 루트 게이트

기준은 q470과 q471을 포함하는 `integration/r21`의 `836d72a`다. 작업 브랜치는 `q484-scenario-roots-gate`다.

`scripts/ci_scenario_roots.py`는 시드 42로 런마다 별도 프로세스를 두 번 실행한다. 메시의 각 실행은 새 임시 디렉터리를 쓴다. 두 결과와 핀을 대조하며, 루트가 다르거나 실행을 마치지 못하면 런 이름을 출력하고 종료 코드 1을 반환한다.

## 핀 대조

| 런 | 보고서 | 일치한 루트 |
| --- | --- | ---: |
| M3 | `q489-report.md` | 8 |
| M4 | `q476-report.md` | 4 |
| M5 | `q490-report.md` | 4 |
| M6 | `q479-report.md` | 4 |
| M7 | `q491-report.md` | 4 |
| M8 | `q492-report.md` | 5 |
| B3 | `q475-report.md` | 1 |
| B3-x402 | `q482-report.md` | 1 |

q477, q478, q480, q481은 구현 보류 경위를 기록했다. 해당 런의 루트는 구현이 통합된 q489~q492 보고서에서 가져왔다. M3의 수락·거절 경로 각각과 M8의 메시 게이트웨이·모의 발신 루트를 핀에 포함했다. 두 실행과 보고서 사이에 불일치한 루트는 0개다.

## 시험

- `gateway/tests/test_scenario_roots.py`의 LIVE-P204 시험 한 건이 `mesh/scenarios/` 모듈의 기본 런 이름, 게이트의 모듈 매핑, B3 두 변형을 포함한 핀 이름을 대조한다.
- 두 문서 속성 ID 시험과 공식 S1~S3 q94 핀 시험을 새 시험과 함께 `-q -n 4`로 실행해 통과했다. M1 18단계 전도기 핀 시험은 `-q -n 4`로 실행해 1건 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1472건 통과, 1건 건너뜀, 예상 실패 29건이다.
- 새 게이트를 실제 핀으로 실행해 8개 런이 일치했고 종료 코드는 0이었다.
- 두 실행이 다른 M3과 같은 두 실행이 핀과 다른 B3-x402를 시험용 값으로 주입했다. 게이트가 두 런 이름을 출력하고 코드 1을 반환했으며 전체 런을 각각 두 번 호출했다.
- `gateway/gateway` 변경이 없어 변이 검사 대상이 없다.

LIVE-P204의 정의 문서인 `security/properties.md`는 기존 파일 편집 금지 범위에 해당해 등록을 보류했다. 아래 행을 규칙 표에 추가할 수 있다. 두 문서 참조 시험은 기존 참조를 검사하므로 통과했다.

```markdown
| LIVE-P204 | 감사 루트 핀의 런 이름은 메시 시나리오의 기본 런과 B3 결제 변형 두 가지의 집합과 같다. | `gateway/tests/test_scenario_roots.py` |
```

## 후속 한 줄 패치

`handoff/final4.sh`는 기준 트리에 없고 추적 경로는 `scripts/final4.sh`다. 여기에는 기존 roots 블록 뒤에 아래 줄을 제안한다.

```diff
+ (cd "$R" && "$PY" scripts/ci_scenario_roots.py) > "$LOGDIR/e-scenario-roots.log" 2>&1 || fail=1
```

`scripts/ci_gate.sh`의 `run_roots`에서 기존 공식 루트 호출 바로 뒤에 아래 줄을 제안한다.

```diff
+    "$py" "$root/scripts/ci_scenario_roots.py" || code=$?
```

구현 커밋은 `d4f8ffd7a87a9afbc5b155db9d1438e833179dc7`다.
