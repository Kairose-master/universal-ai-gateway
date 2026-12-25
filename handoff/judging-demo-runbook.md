# 심사 시연 재현 절차

## 준비 · 약 1분

Bash, Python 가상환경과 저장소의 게이트웨이 의존성, 브라우저, 루프백 접속 권한이 필요하다. 녹화에는 Chromium과 ffmpeg가 필요하다. 이 절차는 `integration/r21`의 `66c7e54` 기준에서 확인했다. 전체 시연은 약 5분이다. 재현 모드는 시드 42와 주인 세 명을 사용한다.

저장소 루트에서 가상환경을 활성화한 Bash 터미널을 열고 마지막 정리까지 같은 터미널을 사용한다. 작업 제어를 끄면 백그라운드에서 `setsid`가 새 세션과 프로세스 그룹을 만들고 `$!`로 그 그룹 번호를 보관할 수 있다.

```bash
set +m
q842_dir=$(mktemp -d /tmp/q842-demo.XXXXXX)
q842_pid=
q842_stop() {
    if [[ -n "$q842_pid" ]]; then
        kill -TERM -- "-$q842_pid" 2>/dev/null || true
        wait "$q842_pid" || true
        q842_pid=
    fi
}
q842_cleanup() {
    q842_stop
    rm -r -- "$q842_dir"
}
trap q842_cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python scripts/runbook_check.py handoff/judging-demo-runbook.md
setsid --wait python scripts/rerecord_state.py --check --step 3
```

점검 표의 모든 행은 `통과`다. 상태 고정 출력은 `단계 3`, `확인 대기 예`, `감사 4`, `루트 916972288`이다. 상태 고정 서버는 명령이 끝날 때 종료된다.

## 빌더 시작 · 약 30초

```bash
setsid bash deploy/run_local.sh plaza >"$q842_dir/builder.log" 2>&1 &
q842_pid=$!
```

로그에 `builder-ready`와 루프백 광장 주소가 나온 뒤 아래 명령을 실행한다. 도중에 기동이 멈추면 로그의 시작 오류와 가상환경 의존성을 확인한다.

```bash
cat "$q842_dir/builder.log"
q842_url=$(sed -n '/^http:\/\/127\.0\.0\.1:.*\/plaza\/$/p' "$q842_dir/builder.log")
python -m deploy.endpoint_check --base "${q842_url%/plaza/}" --surface demo --extra --plaza
```

점검 JSON의 `ok`는 `true`이고 18개 행이 통과한다. 브라우저에서 로그의 광장 주소를 연다. 처음 화면은 `하네스 광장`, 연결 0/3, 첫 단계 막힘, 감사 0행이다.

## 광장 실행 · 약 2분

`실행 설정`을 펼치고 비서 모드는 재현으로 둔다. 아래 표에서 `실행`은 상단 버튼이고, 주인 확인은 화면에 활성화된 확인 버튼이다.

| 순서 | 조작 | 화면과 기대 결과 |
| --- | --- | --- |
| 1 | A는 openai, B는 anthropic, C는 mcp를 선택하고 각각 `꽂기`를 누른다. | 연결 해시 앞 8자가 세 카드에 표시되고 `실행`이 활성화된다. |
| 2 | `실행`을 누르고 단계 3에서 `다른 주인이 대신 확인 시도`를 누른다. | 주인 A의 확인 대기가 유지된다. 화면에 대기 중인 주인의 차례를 안내한다. API 사유는 `not_your_confirmation`이다. 공용 항목 0건, 감사 4행이다. |
| 3 | A 확인 → 실행 → B 확인 → 실행 → C 확인 순으로 누른다. | 단계 3·6·9에서 보드게임·산책·커피 프로필이 하나씩 게시된다. 공용 항목은 3건이다. |
| 4 | 실행 → A → B → C 확인 순으로 누른다. | 단계 13에서 토요일 오후 3시 모임 제안이 게시된다. 공용 항목은 4건이다. |
| 5 | 실행 → A → B 확인 순으로 누른다. | 단계 15가 `missing_owner_signature`로 거부된다. |
| 6 | 실행 → A → B → C 확인 순으로 누른다. | 단계 17·18이 각각 `no_write_down`으로 거부된다. |
| 7 | 실행을 누른다. | 단계 19가 `not_owner`로 거부되고 19단계 실행이 완료된다. 공용 항목은 4건이다. |

연결이 막히면 주인별 꽂힘 배지와 재현 모드를 확인한다. 확인 버튼이 비활성이면 현재 단계와 차례인 주인을 확인한다. 거부 단계의 상태는 완료로 진행하며 판정 배지는 거부를 표시한다.

## 감사 확인과 재현 · 약 1분

왼쪽 `감사`에서 `체인 검증 ✓ 허용`, 교차 연결 17개, 행 수 55를 확인한다. 감사 표에서 네 거부 단계의 사유를 확인한다. 노드별 루트 표시는 아래와 같다. 감사 CLI의 JSON은 같은 값에 `sha256:` 접두사를 붙인다.

| 노드 | 화면 루트 |
| --- | --- |
| gateway | `f96a81c38` |
| shared | `a7541534e` |
| private-A | `59f50bcb1` |
| private-B | `dff166413` |
| private-C | `f33bd93fc` |

`처음부터`를 눌러 연결 0/3, 첫 단계 막힘, 감사 0행을 확인한다. 브라우저 탭을 닫고 빌더를 종료한 뒤 CLI를 순서대로 실행한다.

```bash
q842_stop
setsid --wait python -m mesh.harness_plaza --dir "$q842_dir/audit" --seed 42 --owners 3 --auto --json >"$q842_dir/plaza.json"
python -m mesh.harness_audit "$q842_dir/audit" --json >"$q842_dir/audit.json"
python -c 'import json,sys; print(json.load(sys.stdin)["audit"])' <"$q842_dir/plaza.json"
setsid --wait bash scripts/harness_plaza_repro.sh
setsid --wait python scripts/ci_scenario_roots.py M9
```

`plaza.json`의 `audit`는 노드별 전체 해시와 교차 연결 17개, `ok: true`를 담는다. `audit.json`의 `summary`에는 화면의 다섯 노드 루트와 55행이 있다. 재현 스크립트는 `harness-plaza repro OK`를 출력한다. 마지막 명령은 하네스와 별도의 M9 시나리오를 두 번 실행하고 `M9 감사 루트 일치`를 출력한다. 값이 다르면 주인 수, 시드, 시작 시점의 연결 0/3을 확인하고 기존 핀과 판정은 그대로 둔다.

## 선택 녹화 · 약 30초

빌더와 시연용 브라우저를 종료한 상태에서 실행한다. 출력은 `재현`과 `프레임 19`다. MP4의 단계별 말풍선과 판정 배지를 확인한다. 실패 시 Chromium 및 ffmpeg 설치와 출력 폴더 쓰기 권한을 확인한다.

```bash
setsid --wait python scripts/plaza_record.py --mode replay --steps 1-19 --fps 1 --theme dark --out "$q842_dir/plaza-replay.mp4"
```

## 정리 · 약 30초

필요한 녹화본을 보관한 뒤 임시 디렉터리와 기록한 그룹을 정리한다. `grep` 결과에 다른 작업에서 띄운 노드가 있으면 그대로 둔다.

```bash
q842_cleanup
trap - EXIT INT TERM
ps -eo pid,ppid,args | grep '[m]esh.node'
```

자기 빌더의 프로세스 그룹과 광장 실행의 노드 프로세스가 없어야 한다.
