# 빌더 인수인계

처음 이 저장소를 이어받는 사람을 위한 인수인계다. 아키텍처와 요청 경로는 [아키텍처 문서](../docs/ARCHITECTURE.md)를 본다.

작업 브랜치는 `feat/r21-multihost`다. q901~q904·q906과 이 문서·아키텍처 문서를 포함한 푸시 SHA는 `0172ea1663e96caa17d3f2b669be3d6d4e07583f`다. 이 절의 SHA만 채운 문서 전용 커밋이 그 뒤에 이어질 수 있다.

## 목차

1. [현재 상태](#1-현재-상태)
2. [빌드·실행·게이트](#2-빌드실행게이트)
3. [빌더 배포로 이어가는 절차](#3-빌더-배포로-이어가는-절차)
4. [남은 일](#4-남은-일)
5. [일정](#5-일정)
6. [지켜야 할 규칙](#6-지켜야-할-규칙)
7. [작업 방식](#7-작업-방식)
8. [관련 문서](#8-관련-문서)

## 1. 현재 상태

- 작업 브랜치: `feat/r21-multihost`. `main`에는 직접 푸시하지 않는다.
- 푸시: `0172ea1663e96caa17d3f2b669be3d6d4e07583f` (2026-12-05). 로컬 전체 게이트(1987 passed, mutants SKIP, roots·gitleaks·p23·rerecord·diffcheck PASS)와 `demo_kit check`를 통과한 뒤 강제 없이 `feat/r21-multihost`에 올렸다. 직전 원격은 `665508b2`다. GitHub 게이트는 `665508b2`에서 성공으로 끝났다.
- 이 푸시에 포함된 병합: q901(LIVE-P746, Sepolia 시연 대본), q902(LIVE-P747, x402 점검 문서 거부 문장), q903(LIVE-P748, 동결 현황 줄 인용), q904(LIVE-P749, op·사유 줄바꿈), q906(LIVE-P740 보강, 보기 클릭 가림). q903 병합 뒤 q901이 순서표에 더한 부록 행 때문에 줄 번호를 한 번 고쳤다. 아키텍처 문서는 `docs/ARCHITECTURE.md`다.
- P23 고정: `.github/workflows/live-p23.yml`의 `expected_tree`가 `git rev-parse HEAD:gateway`와 같아야 한다. 게이트웨이 트리가 바뀌면 이 값과 `handoff/security-audit-r22-request.md`의 `expected=`·`actual=`을 같이 고친다. `scripts/ci_gate.sh --only p23`으로 확인한다. q901~q906을 병합한 뒤에도 게이트웨이 트리는 바뀌지 않아 값은 `2ede608bbb1d51fb63faeb088d87e4b54e7eabd6` 그대로다.

완료된 기능(코드와 시나리오 런이 있는 범위):

- A1~A4, B1~B5: mesh 시나리오와 `proposal/03_scenario_matrix.md`의 확장 런. M3~M8이 이 축에 대응한다.
- x402: 테스트넷 이름 `eip155:84532`(및 `base-sepolia`)와 모의 네트워크 `mock:test`만 허용한다. 메인넷 이름은 거부한다. B3 경로로 루프백 모의 결제를 실행한다. 속성 P900~P909, LIVE-P420.
- 하네스와 광장 UI: `web/harness`, 주소 기본값 `http://127.0.0.1:8769/plaza/`. 시드 42, 19단계, 주인 A·B·C.
- mesh 3노드: 게이트웨이 9100, 공용 9101, 개인(주인 A) 9111. 기본 기동은 `scripts/local_mcp_quickstart.sh up`. 주인 B는 9112, 주인 C를 쓰는 M9는 9113이 더해진다.

## 2. 빌드·실행·게이트

설치 버전은 `constraints-gateway.txt`로 고정한다. README의 설치 블록과 같다.

```bash
python3 -m venv gateway/.venv
source gateway/.venv/bin/activate
export PIP_CONSTRAINT="$PWD/constraints-gateway.txt"
python -m pip install pip==25.1.1
python -m pip install -e './gateway[dev]' pytest-xdist
```

게이트(`scripts/ci_gate.sh`)에는 `pytest-xdist`, gitleaks 8.28.0, 전체 이력 복제, `flock`이 필요하다. 자세한 목록은 README를 따른다.

로컬 전체 게이트는 박스에서 한 번에 하나만 돌린다. GitHub 게이트가 진행 중이면 로컬 전체 게이트와 푸시를 하지 않는다. 변이 단계는 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로만 실행한다(상한 3). 아래는 변이를 뺀 예시다.

```bash
TIP=$(git rev-parse HEAD)
OUT=/tmp/gate-$TIP
mkdir -p "$OUT"
GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=2 \
  GATE_DIFF_BASE=665508b2d5e9bafeb0aeaa074afe49edab8ed025 \
  GATE_OUT="$OUT" scripts/ci_gate.sh --skip-mutants
```

녹화 자료 점검:

```bash
python scripts/demo_kit.py check
```

데모·시나리오 실행:

- 심사 재현: README의 `judge_setup.py`와 `DEMO_MODE=1 GATEWAY_CONNECTION_TOKEN=... bash gateway/scripts/repro_10x.sh`. 토큰 표 값은 이 문서에 적지 않는다.
- 하네스 광장: `python -m web.harness.server --port 8769` 뒤 브라우저에서 `http://127.0.0.1:8769/plaza/`. 화면 조작은 `handoff/builder-open-guide.md`.
- mesh 노드: `scripts/local_mcp_quickstart.sh setup` 다음 `up`. 기본 포트 9100, 9101, 9111.
- 시나리오 한 개: README 「시나리오 런 명령」표(`python -m mesh.scenarios...`). 카카오 채널은 `--channel mock-kakao`만 쓴다.

## 3. 빌더 배포로 이어가는 절차

배포 대상은 AIFactory 빌더다. 오픈은 2026-12-04로 계획되어 있다. 엔드포인트와 기동 점검은 아래 문서를 이어서 본다.

- [docs/builder.md](../docs/builder.md)
- [docs/builder-endpoint-runbook.md](../docs/builder-endpoint-runbook.md)
- [handoff/builder-hosting-runbook.md](builder-hosting-runbook.md) (q775)
- [handoff/builder-env-template.md](builder-env-template.md)
- [handoff/builder-deploy-checklist.md](builder-deploy-checklist.md)
- [handoff/builder-open-guide.md](builder-open-guide.md)

환경 변수는 이름만 적는다. 값은 적지 않는다. 템플릿 생성과 이름 검사는 `python deploy/env_template.py --print`와 `--check`다. 기동 전 형식 검사는 `deploy/env_check.py`, `deploy/startup_check.py`다.

필수(저장소에서 기본 MCP 표면을 직접 기동할 때): `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_SQLITE_PATH`.

공개 운영에서 명시하는 호스트: `GATEWAY_ALLOWED_HOSTS`.

그 밖에 런북 표에 있는 이름: `BUILDER_MAX_BODY_BYTES`, `BUILDER_MCP_SERVER_NAME`, `BUILDER_PORT`, `BUILDER_REQUEST_LOG`, `BUILDER_REQUEST_TIMEOUT_SECONDS`, `BUILDER_SURFACE`, `BUILDER_TOOL_NAME_ALIAS`, `FORWARDED_ALLOW_IPS`, `GATEWAY_AUDIT_CHECKPOINT_EVERY`, `GATEWAY_AUDIT_PATH`, `GATEWAY_AUDIT_PUBLIC_KEY_HEX`, `GATEWAY_AUDIT_SIGNER_SOCKET`, `GATEWAY_BROWSER`, `GATEWAY_EXTERNAL_TOOLS`, `GATEWAY_MCP_HTTP_HOST`, `GATEWAY_OWNER_PUBKEYS`, `GATEWAY_SCENARIO`, `PYTHON`, `WEB_CONCURRENCY`. 템플릿에 추가로 있는 이름: `BUILDER_DEMO_TOOLS`, `BUILDER_LINK_ROUTES`, `BUILDER_MCP_STATELESS`, `BUILDER_PLAZA_TOKENS`, `BUILDER_PUBLIC_BASE_URL`.

배포, 계정 연결, 비밀 주입, 공개 DNS·TLS 설정은 사용자가 확인한 뒤에만 수행한다. 런북의 「사용자 확인 대기」표를 따른다.

2026-12-05에 빌더 화면을 확인했고, 배포 진행은 같은 날 12:33(Asia/Seoul)에 승인되었다. 워크스페이스 `범용 AI 게이트웨이`는 이미 있다. 외부 도구는 리소스 > MCP Server로만 붙이며, Streamable HTTP만 받는다. REST나 웹훅 등록 화면은 없다.

기본 MCP는 이미 있다. 경로 `POST /mcp`, 구현 `gateway/adapters/mcp_server.py`와 `deploy/builder_app.py`. Dockerfile은 `deploy/Dockerfile`이다. 이미지 기본 표면은 `mcp`이고, 외부 연결 기본값은 모의·S1이다. 로컬에서 `scripts/builder_mcp_smoke.py`로 initialize와 `tools/list`(공식 도구 13개), `gw.calendar.read` 호출을 확인했다. 이 박스에는 Docker·cloudflared·tailscale이 없어 컨테이너와 공개 터널은 띄우지 않았다.

추천 방식은 (a) Git 소스 빌드다. 저장소를 공개하지 않고, 박스에서 공개 URL을 열지 않아도 된다. 빌더 폼에 넣을 값: Git URL은 이 비공개 저장소 주소, 브랜치/ref는 `feat/r21-multihost`(기본값 `main`을 쓰지 않는다), Dockerfile 경로는 `deploy/Dockerfile`(기본값 `Dockerfile`을 쓰지 않는다), 컨테이너 포트는 8765. 빌드 컨텍스트는 저장소 루트와 맞다. (b)는 레지스트리와 로그인이 더 필요하다. (c)는 공개 HTTPS URL이 필요하다. 무료 터널의 예는 cloudflared quick tunnel(`trycloudflare.com`, 계정 없이 가능)과 Tailscale Funnel이다. 지금은 이 박스에 둘 다 없고, 실제로 열지 않았다. 열 때의 위험은 주소가 재시작마다 바뀔 수 있고, URL을 아는 쪽이 엔드포인트에 닿으며, 박스가 꺼지면 심사 기간 동안 끊긴다는 점이다. 인증 헤더와 토큰 값은 채팅이나 문서에 적지 않는다. 유료 플랜은 쓰지 않는다.

사용자에게 받을 것(값은 이 문서에 적지 않고, PAT는 빌더 폼에 직접 입력한다): 비공개 저장소 읽기용 PAT, `GATEWAY_CONNECTION_TOKEN` 토큰 표 시크릿, 배포 후 호스트 이름을 넣은 `GATEWAY_ALLOWED_HOSTS`(HEALTHCHECK용 `127.0.0.1`을 함께).

Agent 후보: 이름 `범용 AI 게이트웨이`, Slug `universal-ai-gateway`(변경 불가), 설명 `제안 제출, 상태 조회, 공용 메모리, 일정, 모의 결제와 메시지를 Streamable HTTP MCP로 제공한다. 실행은 기존 정책과 주인 서명을 따른다. 외부 연결은 모의와 테스트넷 기본값을 쓴다.`

## 4. 남은 일

### 대기열 hold

| 번호 | 파일 | 설명 |
| --- | --- | --- |
| q905 | `q905-shared-memory-column-restore.grok.md` | 재현 화면에서 공용 메모리 칸이 왼쪽 너비 640으로 붙는다. 원래 배치를 확인하고, 의도되지 않았으면 되돌린다. 1440×810 첫 카드 한 줄(q893)과 지도 최소 160×180은 유지한다. |
| q892 | `q892-proposal-missing-impl-candidate.grok.md` | 기획서 구현 누락 후보 한 줄 판정. `proposal/02_impl_status.md`가 이미 미구현으로 적혀 있어 오래되었다. |
| q317 | `q317-demo-approval-headers-props.grok.md` | 옛 r13 기준의 `/demo/approval`·`/demo/state` 헤더 보호 속성 시험. |
| q319 | `q319-f5-taint-before-upstream.grok.md` | 옛 r13 기준의 상류 실패 전에 taint가 반영되는지 시험. |

q904와 q906은 병합했다. 이 문서를 갱신한 시점에 pending과 running은 비어 있다. 새 브리프는 더 만들지 않는다.

빌더 (a) Git 소스 등록은 PAT, 토큰 표 시크릿, `GATEWAY_ALLOWED_HOSTS`를 사용자가 넣은 뒤에 진행한다.

### 미해결 화면 문제

- 1a7eb3cc 화면에서 공용 메모리 칸이 왼쪽 640 열로 보인다. hold의 q905로 남아 있다.
- 665508b2 영상의 보기 클릭 가림은 q906으로 고쳤다. 단어 중간 줄바꿈은 q904로 고쳤다. 장면 13 재촬영 때 두 수정을 확인하면 된다.

### 영상

현재 파일은 `media/harness-plaza/harness-plaza-v2.mp4`다. 길이는 242.21초다(인수인계에 적힌 242.19초에 해당). 장면 13(감사 화면)은 q904·q906이 들어간 팁으로 재촬영을 기다린다.

## 5. 일정

날짜는 2026년이다. 시각은 Asia/Seoul(UTC+9)이다.

- 12/6 저녁: x402 범위 결정. 입력은 `handoff/x402-status-1206.md`, `handoff/x402-reduction-options-1206.md`.
- 12/7: 릴리스 검토. 보안 감사 요청서 `handoff/security-audit-r22-request.md`를 보낸다. 요청 발송은 사용자 승인이 필요하다.
- 12/7 24:00: M9 축소 여부 결정(주인 3명 구성을 `integration/r21`에 넣을지, 주인 2명으로 줄일지).
- 12/8~9: 배포 감사. mesh 쪽 목표는 r21 보안 감사와 수정, 이어지는 동결이다.
- 12/9: 동결. 게이트와 보안 감사가 끝난 뒤에만 `main`으로 fast-forward한다. 동결 점검은 `gateway/docs/freeze-checklist.md`, 현황은 `handoff/freeze-status-r22.md`.
- 12/10: 영상. 동결 태그 `contest-freeze`도 이 날짜로 계획되어 있다.
- 12/11 15:00: 마감. `runner5.sh`의 기한도 이 시각이다.

## 6. 지켜야 할 규칙

- 저장소는 비공개로 둔다.
- force push는 하지 않는다. `main`에는 푸시하지 않는다. 게이트와 보안 감사가 끝난 뒤에만 `main`으로 fast-forward한다.
- 비밀 파일(`/workspace/kakao-gateway-secrets` 등)을 읽지 않고, 키·토큰·토큰 표 값을 문서와 로그에 적지 않는다.
- x402는 테스트넷 이름과 mock만 쓴다. 카카오 채널은 mock만 쓴다.
- 변이 검사는 `handoff/hr/mutlock2.sh`로만 하고 상한은 3이다.
- 전체 게이트(`scripts/ci_gate.sh`, `scripts/final4.sh`)는 박스 전체에서 한 번에 하나만 돌린다.
- 일꾼은 자기가 띄운 프로세스만 종료한다. `pkill`·`killall`는 쓰지 않는다.
- PR 병합으로 통합하지 않고, 통합 브랜치에 `--no-ff`로 병합한다.

## 7. 작업 방식

대기열은 `/workspace/kakao-gateway/handoff/queue/`다. 폴더는 `pending`, `running`, `done`, `hold`다. 실행기는 `handoff/queue/runner5.sh`다. 일꾼은 자기 브랜치에만 커밋하고 push하지 않는다.

브리프 이름: `q번호-짧은영문.{grok,codex,claude}.md`. 본문에 「즉시 커밋, 보고서 초안 먼저」를 넣고, 시험은 속성 ID에 묶는다. Grok 브리프에는 「공격」/「attack」을 쓰지 않는다. Codex 브리프에는 승인·바인딩·세션·유출과 그 영어 단어를 쓰지 않는다. Claude 브리프는 2026-12-06 10:00(Asia/Seoul) 이후에만 만든다. `handoff/queue/claude.limited`는 건드리지 않는다.

CLI 위치는 `/home/box/.local/bin/`이다. runner5는 Codex를 `codex exec --dangerously-bypass-approvals-and-sandbox`로, Grok을 `grok --no-auto-update --always-approve --output-format plain -p`로, Claude를 `claude -p --dangerously-skip-permissions`로 띄운다. 작업 사본은 브리프에 적힌 `git -C .../wt-int21 worktree add` 명령을 따른다. 기준 SHA는 `git -C .../wt-r21 rev-parse HEAD`를 보고서에 적는다.

다음 브리프 번호는 q907이다. 이 인수를 쓰는 동안에는 새 브리프를 만들지 않는다.

실행 중 상한은 3이다. 파일이 겹치는 브리프는 hold로 순서를 정한다. 병합 후 `git rev-parse HEAD:gateway`가 바뀌면 P23을 다시 고정하고 인수인계 색인(`python3 scripts/handoff_index.py`)을 재생성한다.

## 8. 관련 문서

- [아키텍처](../docs/ARCHITECTURE.md)
- [보안 속성](../security/properties.md)
- [코어 계약](../gateway/docs/contract.md)
- [심사위원 실행 안내](../gateway/docs/judge-runbook.md)
- [동결 현황](freeze-status-r22.md)
- [보안 감사 요청서](security-audit-r22-request.md)
