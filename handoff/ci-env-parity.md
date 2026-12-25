# 게이트 실행 환경 대조

`.github/workflows/gate.yml`은 Ubuntu 러너에서 Python 3.13을 설정하고, 복사본 방식으로 `${HOME}/gate-venv`를 만든다. 게이트에는 `GATE_PYTHON`으로 가상환경 인터프리터를 넘긴다. Chromium 설치 단계는 없으며, gitleaks는 별도 단계에서 내려받아 `PATH`에 추가한다.

| 작업 상자의 경로나 설정 | 읽는 위치 | 러너에서의 차이 |
| --- | --- | --- |
| `/home/box/gate-venv-t/bin/python` | `rec_day_check.sh`, `harness_plaza_repeat.sh`, `roots_load_repro.sh` | 녹화 점검과 광장 반복은 `python3`으로 후퇴한다. 감사 루트 부하 재현은 `PYTHON` 미지정 시 존재하지 않는 절대 경로를 실행한다. |
| `gateway/.venv/bin/python` | `final4.sh` | 러너가 만드는 경로는 `${HOME}/gate-venv`다. 새 작업 트리에도 `gateway/.venv`는 없다. |
| `/home/box`, `/home/box/tmp-rev` | `final4.sh` | 작업 상자 계정의 홈과 임시 폴더를 직접 사용한다. |
| `/home/box/.local/bin/gitleaks` | `ci_gate.sh`, `final4.sh` | 작업 상자의 대체 경로다. 러너는 설치 디렉터리를 `PATH`에 추가한다. |
| 활성화된 의존성 설치 환경 | `ci_gate.sh`, `harness_plaza_repro.sh`, `freeze_check.sh`, Python 스크립트의 `env python3` | 게이트는 `GATE_PYTHON`을 명시한다. 다른 진입점의 `python3`은 `PATH`를 따르며, 시스템 Python에는 게이트 의존성이 설치되지 않을 수 있다. |
| 작업 상자의 `/usr/bin/google-chrome`과 실행 설정 | `harness_browser_smoke.py` | 체크아웃과 Python 의존성 설치는 브라우저의 제공 여부나 실행 권한을 정하지 않는다. 점검은 네 가지 실행 파일명을 `PATH`에서 찾는다. |
| `/tmp/r13-verify`, `/tmp/rec-day-check-preflight.lock` | `final4.sh`, `rec_day_check.sh` | 경로는 양쪽에서 지정할 수 있다. 기존 로그와 포트 점검 잠금 상태는 호스트마다 다르다. |

## 실행 방법

```bash
scripts/ci_env_parity.sh --list
scripts/ci_env_parity.sh
scripts/ci_env_parity.sh --tests gateway/tests/test_rec_day_check.py --json --keep
scripts/ci_env_parity.sh --dry-run --tests web/harness/tests
```

도구는 `/usr/bin:/bin`의 Python으로 복사본 방식 가상환경을 만들고 `pip install -e "gateway[dev]" pytest-xdist`를 실행한다. 실행 명령에는 전용 `HOME`, `PATH`, `TMPDIR`만 넘긴다. 작업 상자에서는 Python 3.13.5를 사용했다. 호스트의 실행 파일과 루프백은 공유하므로 동일한 OS 이미지, 커널 또는 포트 점유 상태는 재현하지 않는다.

종료 코드는 통과 0, 재현 실패 1, 사용법 오류 2이다. `--json` 실행 결과는 표준 출력의 `code`, `summary`, `action`, `workdir` 객체이다. 시험 목록은 `--list`에서 한 줄에 하나씩, `--list --json`에서 배열로 출력한다. `--dry-run`은 명령을 출력하고 설치와 시험을 생략한다. JSON 모드에서 명령과 진단은 표준 오류에 기록한다. `--keep`으로 보존한 폴더에는 가상환경과 단계 로그, pytest XML이 남는다.

실제 브라우저 재현 노드가 Chromium을 찾지 못하거나 시작하지 못해 건너뛰면 도구는 종료 코드 1을 반환한다. 기존 xfail의 판정은 pytest가 집계한다.

### 기존 명령을 같은 환경에서 다시 실행

```bash
parity=$(scripts/ci_env_parity.sh --tests gateway/tests/test_ci_env_parity.py --keep --json |
    /usr/bin/python3 -c 'import json, sys; r=json.load(sys.stdin); assert r["code"] == 0; print(r["workdir"])')
clean=(env -i HOME="$parity/home" PATH="$parity/venv/bin:/usr/bin:/bin" TMPDIR="$parity/tmp")
"${clean[@]}" bash scripts/rec_day_check.sh --json --ports 19163-19163
"${clean[@]}" python3 -B scripts/harness_browser_smoke.py
```

PATH에서 절대 경로 참조까지 차단하는지 확인할 때는 로컬 마운트 이름공간에서 빈 디렉터리를 `/home/box/gate-venv-t` 위에 바인드했다. 마운트는 해당 자식 프로세스에만 적용했다. 시스템 Python 비교 행은 `PATH=/usr/bin:/bin`으로 실행했다.

```bash
unshare -Ur -m bash -s -- "$parity" <<'BASH'
empty=$(mktemp -d "$1/tmp/no-box.XXXXXXXX") || exit 1
trap 'rmdir -- "$empty"' EXIT
mount --bind "$empty" /home/box/gate-venv-t || exit 1
env -i HOME="$1/home" PATH=/usr/bin:/bin TMPDIR="$1/tmp" \
    bash scripts/rec_day_check.sh --json --ports 19163-19163
BASH
```

같은 이름공간의 `env -i`에 `PATH="$1/venv/bin:/usr/bin:/bin"`을 넘기면 가상환경 비교 행을 다시 실행할 수 있다.

## 스크립트별 실측

아래 명령은 위의 깨끗한 환경에서 하나씩 실행했다. `python3`은 별도 표시가 없으면 재현 도구가 만든 가상환경에서 해석된다. 도움말 점검은 해당 진입점의 실행과 가져오기까지 확인했다. 종료 코드 124는 측정에 사용한 `timeout`의 값이다.

| 명령 | 종료 | 관측과 권장 조치 |
| --- | --- | --- |
| `scripts/ci_env_parity.sh --keep --json` | 1 → 0 | 첫 실행은 공유 루프백에서 광장 시험 2개가 실패했다. 새로 만든 가상환경으로 재실행해 123개 통과, 기존 xfail 4개를 확인했다. |
| `bash scripts/ci_gate.sh --list` | 0 | 단계 7개를 출력했다. |
| `bash scripts/ci_gate.sh --only p23` | 1 | 새 시험이 `HEAD:gateway` 트리에 들어가 기존 핀과 달라졌다. 통합 담당이 새 트리로 P23 핀을 검토한다. |
| `bash scripts/final4.sh` | 2 | 새 작업 트리에 기본 `gateway/.venv/bin/python`이 없다. 설치된 인터프리터를 `PY`로 넘기고, 휴대성을 위해 홈과 임시 폴더는 호출 환경에서 받는다. |
| `bash scripts/rec_day_check.sh --json --ports 19163-19163` (시스템 PATH) | 1 | `httpx` 누락으로 `python`, `endpoint-check`가 실패했다. 게이트 가상환경의 인터프리터를 `PY`로 넘긴다. |
| `bash scripts/rec_day_check.sh --json --ports 19163-19163` (가상환경 PATH) | 0 | 상자 전용 절대 경로를 가린 상태에서 `python3` 후퇴 분기가 5개 항목을 통과했다. 기준 시험은 `PY=sys.executable`로 자식 인터프리터를 지정한다. |
| `python3 -B scripts/harness_browser_smoke.py` | 0 | 호스트 Chrome에서 감사 53행, 교차 연결 16개, 체인 판정 `ok`를 확인했다. |
| `scripts/ci_env_parity.sh --json --tests gateway/tests/test_harness_browser_smoke.py` (Chromium 시작 차단) | 1 | 실행 파일 검색 뒤 `Chromium 연결 종료`로 기존 pytest가 건너뛴 상황을 도구가 실패로 집계했다. 러너의 브라우저 실행 권한을 확인한다. |
| 같은 브라우저 시험 (Chromium 실행 파일 가림) | 1 | `실행 파일을 찾지 못했다`를 도구가 실패로 집계했다. 러너에서 브라우저 바이너리를 제공한다. |
| `bash scripts/harness_plaza_repeat.sh 2 0` | 1 → 0 | 공유 루프백에서 세 주인 실행의 오염도 조회가 실패했다. 사설 루프백에서 2·3주인 모두 두 회 해시가 일치했다. 포트 선택과 노드 기동을 같은 호스트 수준에서 조정한다. |
| `bash scripts/harness_plaza_repro.sh` | 0 | 시드 42로 두 번 실행한 JSON 바이트가 일치했다. |
| `bash scripts/roots_load_repro.sh 1 0` | 1 | 숨긴 상자 전용 절대 경로를 실행해 내부 종료 코드 127을 기록했다. 기본값을 PATH의 Python으로 찾거나 `PYTHON`을 명시한다. |
| `PYTHON=python3 bash scripts/roots_load_repro.sh 1 0` (공유 루프백) | 124 | 인터프리터는 찾았으며 180초에 64개 케이스 중 31개 이상이 진행됐다. 네트워크와 부하 조건을 명시하고 전체 검증 시간을 확보한다. |
| `PYTHON=python3 bash scripts/roots_load_repro.sh 1 0` (사설 루프백) | 0 | 제한을 720초로 두고 64개 케이스를 실행해 모두 통과했다. 실제 시험은 288초 걸렸다. |
| `bash scripts/freeze_check.sh --json` | 1 | 3개 통과, 3개 실패였다. 브랜치 기준 불일치, P23 트리 차이, 기준 범위의 `handoff/q767-report.md` 공백 행을 통합 단계에서 확인한다. |
| `python3 -B scripts/ci_attacks.py --help` | 0 | CLI 도움말을 출력했다. |
| `python3 -B scripts/ci_audit_roots.py` | 0 | 공식 S1~S3 감사 루트가 3개 모두 일치했다. |
| `python3 -B scripts/harness_audit_report.py --help` | 0 | 내보낸 JSON과 HTML 경로 옵션을 출력했다. |
| `python3 -B scripts/proposal_marks.py --json` | 0 | 집계 JSON을 출력했다. |
| `python3 -B scripts/harness_plaza_rehearsal.py --runs 1 --json` | 0 | 실제 빌더 경계에서 광장 시연 1회, 재현 일치, 변경 단계 0개를 확인했다. |
| `python3 -B scripts/rerecord_scan.py --scan-dir media/explainer` | 0 | 녹화 자료 점검을 통과했다. |
| `python3 -B scripts/mcp_conformance_check.py --json` | 1 | 기본 도구명 13개에 점이 있어 이름 검사에 실패했다. 밑줄을 요구하는 표면은 기존 `--alias` 모드를 사용한다. |
| `python3 -B scripts/mcp_conformance_check.py --alias --json` | 0 | 기존 별칭 모드에서 도구명 검사를 통과했다. |
| `python3 -B scripts/demo_bundle.py --out DIR` | 0 | 임시 폴더에 데모 묶음을 생성했다. |
| `python3 -B scripts/metrics.py --help` | 0 | 게이트웨이 측 CLI 도움말을 출력했다. |
| `python3 -B scripts/harness_plaza_pin_check.py` | 0 | 광장 핀을 검증했다. |
| `python3 -B scripts/metrics_leak_bits.py --help` | 0 | 지표 CLI 도움말을 출력했다. |
| `python3 -B scripts/ci_scenario_roots.py M9` | 0 | 같은 시드의 두 실행과 M9 핀이 일치했다. M1은 별도 문서 핀 시험으로 실행했다. |
| `python3 -B scripts/builder_open_guide_check.py` | 0 | 안내서의 실행 명령을 확인했다. |
| `python3 -B scripts/builder_endpoint_call.py --help` | 0 | 호출 CLI 도움말을 출력했다. |
| `scripts/ci_mutants_sharded.py` | 실행 제외 | 변이 단계는 통합 담당 범위다. |
| `python3 -B scripts/builder_git_build_check.py --help` | 0 | Git 빌드 점검 도움말을 출력했다. |
| `python3 -B scripts/builder_prep_check.py --json` | 0 | 준비 점검 12개를 통과했다. |
| `python3 -B scripts/harness_plaza_guide_check.py` | 0 | 하네스 안내서 점검을 통과했다. |
| `python3 -B scripts/image_tree_smoke.py --json` | 1 | 모사 이미지에 광장 모듈 4개가 빠져 `/plaza`가 404를 반환했다. 이미지 복사 목록과 그 모사 목록을 실제 광장 데모 기준으로 점검한다. |
| `python3 -B scripts/builder_mcp_smoke.py --json` | 0 | 빌더 MCP 점검을 통과했다. |
| `bash deploy/run_local.sh --help` | 0 | 로컬 실행과 광장 모드 도움말을 출력했다. |
| `python3 -B deploy/smoke_local.py --only S1 --json` | 0 | 빌더 S1 점검을 통과했다. |
| `python3 -B deploy/day_of.py --list` | 0 | 당일 점검 목록을 출력했다. |

Chromium 실행 차단 조건은 다음 명령으로 만들었다. 이 작업 상자에서 Chrome 시작 스크립트가 호출하는 바이너리를 별도 마운트 이름공간에서만 가렸다. GitHub 러너의 실제 샌드박스 정책은 적용 범위 밖이다.

```bash
unshare -Ur -m bash -c '
    mount --bind /dev/null /opt/google/chrome/chrome || exit 1
    exec scripts/ci_env_parity.sh --json --tests gateway/tests/test_harness_browser_smoke.py
'
```

실행 파일 검색 실패 행은 같은 명령에서 마운트 대상을 `$(readlink -f /usr/bin/google-chrome)`으로 지정해 재현했다. 가상환경의 PATH에서 gitleaks는 검색되지 않았고 작업 상자의 `/home/box/.local/bin/gitleaks`는 실행 가능했다.
