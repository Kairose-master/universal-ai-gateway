보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/harness_plaza_pin.json` | 주인 수별 전체 실행 결과 해시 |
| `scripts/harness_plaza_pin_check.py` | 실제 CLI 실행, JSON 직렬화, 비교, 종료 코드 |
| `gateway/tests/test_harness_plaza_pin.py` | 핀 형식, 실제 실행과의 일치, 변조 핀 거부 |
| `security/properties.md` | LIVE-P594와 시험 노드 연결 |
| `handoff/q746-report.md` | 기준 커밋, 재현 증거와 검증 결과 |

작업 시작 시 `integration/r21`과 `wt-r21` HEAD는 모두 `ff2b3fafebaa36f69dcce364a0bf34dc7b4b2480`이다. `f10a873`의 후손이다.

`scripts/ci_scenario_roots.py`는 시드 42로 독립된 임시 디렉터리에서 시나리오를 실행하고 `scripts/scenario_roots.json`의 노드별 감사 루트와 대조한다. `scripts/harness_plaza_repro.sh`는 실제 하네스 CLI의 JSON 출력 두 개를 바이트 단위로 비교한다.

q746은 하네스 CLI가 반환하는 `ok`, `state`, `steps`, `audit` 전체를 해시한다. JSON을 파싱한 뒤 `json.dumps(result, ensure_ascii=False, sort_keys=True)`로 다시 직렬화하고, 마지막 줄바꿈을 제외한 UTF-8 바이트에 SHA-256을 적용한다. 결과는 `sha256:` 접두사를 붙여 `scripts/harness_plaza_pin.json`의 `owners3`, `owners2`에 둔다. 기준 CLI에는 `--owners` 옵션이 없고 기본 실행이 3주인이다. CLI가 해당 옵션을 제공할 때 2주인 실행을 수행한다.

제품 코드 변경이 없으므로 변이 검사는 필요하지 않다.

## 독립 실행 증거

저장소 루트에서 아래 명령을 주인 수별로 세 번 실행했다. 매번 새 임시 디렉터리를 만들고 실행이 끝나면 지웠다.

```bash
dir=$(mktemp -d)
/home/box/gate-venv-t/bin/python -m mesh.harness_plaza --dir "$dir" --seed 42 --auto --json
rm -rf -- "$dir"
dir=$(mktemp -d)
/home/box/gate-venv-t/bin/python -m mesh.harness_plaza --dir "$dir" --seed 42 --auto --json --owners 2
rm -rf -- "$dir"
```

| 모드 | 회차 | 종료 코드 | 핀 문자열 앞 16자 | 결과 |
| --- | --- | --- | --- | --- |
| owners3 | 1 | 0 | `sha256:5c6988cc2` | 완료, `ok=true` |
| owners3 | 2 | 0 | `sha256:5c6988cc2` | 1회차와 전체 해시 일치 |
| owners3 | 3 | 0 | `sha256:5c6988cc2` | 1회차와 전체 해시 일치 |
| owners2 | 1 | 2 | 해당 없음 | `unrecognized arguments: --owners 2` |
| owners2 | 2 | 2 | 해당 없음 | 같은 인자 오류 |
| owners2 | 3 | 2 | 해당 없음 | 같은 인자 오류 |

3주인 다이제스트의 16진수 앞 16자는 `5c6988cc206e3239`다. 2주인 모드는 기준 CLI에서 지원하지 않아 `null`로 고정했다.

## 검증 결과

| 확인 | 결과 |
| --- | --- |
| `cd gateway && python -m pytest tests/test_harness_plaza_pin.py tests/test_scripts_help.py -q` | 4개 통과 |
| 위 두 파일과 `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 `-q -n 4`로 실행 | 121개 통과 |
| 하네스 코어·감사, SDK 꽂기, 광장 API·화면, 빌더 경계 및 `test_live_p339_m1_and_s_pins_unchanged`를 `-q -n 4`로 실행 | 62개 통과 |
| `PYTHON=/home/box/gate-venv-t/bin/python bash scripts/harness_plaza_repro.sh` | 두 3주인 실행의 원본 JSON 바이트 일치 |
| `scripts/harness_plaza_pin_check.py --help` | 종료 코드 0, `Usage` 출력 |
| `scripts/harness_plaza_pin_check.py --update` | 종료 코드 0, 표준 출력과 핀 파일의 바이트 일치, 실행 전후 핀 파일의 Git 해시 일치 |
| `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest` | 통과 1,632개, 건너뜀 1개, 기존 xfail 29개, 실패 0개 |
| `git diff --check ff2b3fa HEAD` | 통과 |

시험은 `/home/box/gate-venv-t/bin/python`으로 실행했다. 기존 M1·q94 핀 검사와 공식 S1~S3 실행을 포함한 전체 게이트가 통과했다. 기존 시나리오 핀, 시험 기대값, 게이트웨이 제품 코드의 기준 대비 차이는 0건이다. 계약 모듈 시험에서 새 결함은 발견되지 않았고 새 xfail은 없다. 2주인 인자 미지원은 독립 실행 증거의 명령으로 재현된다.

## 구현 커밋

- `42baba8`에서 두 모드의 핀을 기록했다.
- `a9c93d8`에서 검사 스크립트를 추가했다.
- `55a5585d0e549a2b774bda04c5cbdc7514055ff7`에서 시험과 LIVE-P594를 연결했다.
- 검증한 구현 HEAD는 `40b3433eb5b432890640826f3c1616530952d978`이다.
