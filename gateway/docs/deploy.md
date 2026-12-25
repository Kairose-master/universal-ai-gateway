# 배포 안내

## 로컬 MCP 빌드와 스모크

`gateway/`에서 실행한다.

```sh
docker build --target mcp -t kakao-gateway-mcp:local .
docker run --rm --network none kakao-gateway-mcp:local bash scripts/smoke_container.sh
```

스모크는 임시 토큰 표와 SQLite 파일로 S1~S3의 Streamable HTTP 서버를 하나씩 띄운다. 각 서버에서 공식 도구 13개와 MCP로 관찰 가능한 판정을 확인한다. 같은 이미지에서 seed 42로 공식 데모를 실행해 S3 승인 단계를 포함한 결과와 v3 root를 대조한다. Docker를 사용할 수 없으면 의존성이 설치된 로컬 환경에서 `PYTHON=.venv/bin/python bash scripts/smoke_container.sh`를 실행한다.

### I11 컨테이너 바인딩과 호스트 포트

`gateway/Dockerfile`의 `mcp` 타깃은 `python -m adapters.mcp_server --http`를 실행한다. 이미지의 `GATEWAY_MCP_HTTP_HOST=0.0.0.0` 설정으로 컨테이너 내 모든 인터페이스에서 수신한다. `gateway/adapters/mcp_server.py`는 호스트 설정이 없거나 비어 있으면 `127.0.0.1`을 사용한다. `GATEWAY_MCP_HTTP_PORT`의 기본값은 8765이고 MCP 경로는 `/mcp`다.

호스트에서 로컬로 연결할 때는 `-p 127.0.0.1:8765:8765`로 호스트 루프백에만 포트를 공개한다. 예시의 `TOKEN_TABLE`에는 호스트 토큰 표의 절대 경로를 지정한다. 토큰 표는 읽기 전용으로 마운트하고 UID 10001에 읽기 권한을 준다. 공식 데모는 `DEMO_MODE=1`과 `GATEWAY_SCENARIO`의 `S1`, `S2`, `S3` 중 하나를 사용한다.

```sh
docker run --rm -p 127.0.0.1:8765:8765 \
  --mount "type=bind,source=${TOKEN_TABLE},target=/run/gateway/tokens.json,readonly" \
  -e GATEWAY_CONNECTION_TOKEN=/run/gateway/tokens.json \
  -e DEMO_MODE=1 -e GATEWAY_SCENARIO=S1 \
  kakao-gateway-mcp:local
```

## 카카오 빌더 배포

빌더용 이미지(`deploy/Dockerfile`)와 `BUILDER_*` 변수는 [deploy/BUILDER.md](../../deploy/BUILDER.md)에 적는다.

빌더 기동, 환경변수, 상태 점검과 배포 스크립트 사용법은 [docs/builder.md](../../docs/builder.md)에 적는다.

- 개인 환경에서 에이전트를 개발할 수 있다. 최종 작품은 빌더에 배포하고, 발급된 운영 엔드포인트 주소를 제출란에 입력한다. 심사위원은 이 주소로 에이전트를 직접 실행한다. [공모전 페이지](https://aifactory.space/ko/competitions/9323) · [공모전 규칙](https://aifactory.space/ko/competitions/9323/rules)
- 제출 마감은 2026년 12월 11일 15시이며 마감 전까지 재제출할 수 있다. 심사는 12월 15~18일에 진행한다. 제출 마감부터 결과 발표일인 12월 21일까지 엔드포인트를 실행 가능한 상태로 유지하고 에이전트 수정을 중단한다. 빌더는 제출 후에도 12월 31일까지 이용할 수 있다. [공모전 규칙](https://aifactory.space/ko/competitions/9323/rules) · [공모전 안내](https://arena.aifactory.space/bemyagent)
- 실행 완성도 30점에는 테스트 시나리오를 다시 실행했을 때 결과가 일치하는지 보는 항목이 포함된다. [공모전 페이지](https://aifactory.space/ko/competitions/9323)
- 외부 API·모델·도구를 연계할 수 있으며 사용한 기술과 구성을 제출 자료에 명시한다. 심사에 필요한 접근 정보는 별도 안내에 따라 제출한다. 기획서와 영상에서 비밀번호·API 키·토큰을 제외한다. [공모전 규칙](https://aifactory.space/ko/competitions/9323/rules)

### 배포 방식 선택

12/4 개발·배포 가이드를 확인한 뒤 [plan.md](../../plan.md) 7.2의 A/B/C 중 하나를 선택한다. 현재 저장소의 MCP 타깃은 Bearer 인증을 적용한 Streamable HTTP `/mcp`를 제공한다. REST 데모가 필요한 경우에는 `demo-api` 타깃의 `POST /demo/run`으로 S1~S3을 seed 42에서 재현할 수 있다. [게이트웨이 배포 체크리스트](deployment.md)

| 경우 | 산출물 사용 |
| --- | --- |
| A | 컨테이너 또는 서버 배포가 허용되면 게이트웨이를 배포한다. MCP 연결을 선택할 때 `mcp` 타깃을 쓰고 배포 전 스모크를 실행한다. |
| B | 빌더 에이전트를 외부 도구에 연결한다. MCP 연결이 허용되면 `mcp` 타깃으로 게이트웨이를 실행하고 빌더에 연결 정보를 등록한다. |
| C | 내부 도구 제약에 맞춰 레이블·등급·plan·모의 실행을 이식한다. 스모크 결과를 S1·S2의 비교 기준으로 쓰고 S3는 직접 접속 거부와 모의 결제로 줄인다. 브라우저 런타임은 영상과 로그로 보완한다. [Case C 이식 안내](case-c-port.md) |

### 12/4 빌더 오픈 후 확인

- 운영 엔드포인트의 프로토콜과 MCP Streamable HTTP 지원 여부, 요청·응답 형식을 확인한다.
- 컨테이너 이미지나 Git 소스 빌드, 독자 서버 배포, 외부 MCP·API URL 등록, 내부 도구 사용의 허용 범위를 확인하고 A/B/C를 선택한다.
- 엔드포인트 인증 방식과 심사위원 접근 정보 제출 절차를 확인한다.
- 지원 MCP 버전, 서버명·도구명 문자 규칙, 도구 수와 annotations 요구 사항을 확인한다.
- 요청·응답 크기, 응답 시간 제한과 MCP 세션 허용 여부를 확인한다.
- 12/21까지 엔드포인트를 유지하는 방법과 장애 시 재배포 허용 범위를 확인한다.

## LIVE-P19 운영 배포

Linux에서 제안자 `gw-proposer`, 오케스트레이터 `gw-orchestrator`, 승인 CLI 사용자
`gw-owner`, 서명 서비스 `gw-signer`, 게이트웨이 `gw-runtime`을 서로 다른 전용 UID로 실행한다.
서비스 관리자에서 각 서비스의 `User=`를 지정한다. 오너가 여러 명이면 오너별 서명 서비스,
소켓 디렉터리, 승인 UID와 그룹을 사용한다.

- 오너 개인키는 `gw-signer` 소유의 0700 디렉터리에 0600으로 보관한다.
  토큰 표는 `gw-runtime` 소유의 0700 디렉터리에 0600으로 보관한다.
  오케스트레이터에는 전용 연결 토큰만 지급한다. 제안자는 표준 입출력으로 초안 입력과
  출력을 주고받고, 토큰을 쓰는 MCP 요청은 오케스트레이터가 보낸다.
- 전용 소켓 그룹에는 `gw-signer`와 해당 `gw-owner`만 넣는다.
  `/run/gw-signer`를 서명자 소유 및 전용 소켓 그룹으로 만들고 모드를 2750으로 둔다.
  setgid로 소켓에 그룹이 상속된다. 서명자는 소켓에 0660을 적용하고
  연결마다 `SO_PEERCRED`의 UID를 승인 CLI의 UID와 대조한다.
- 승인 UID는 서명 요청 권한을 가진다. 해당 계정에서 오너가 검토하고 확인한 다음
  승인 CLI를 실행한다. 운영 승인 계정의 자격 증명과 소켓 그룹은 서비스 관리자에서 관리한다.
- 설치 코드와 실행 파일은 관리자 소유로 둔다. 제안자의 작업 디렉터리, 명령 인자,
  표준 입출력에는 공개 입력과 출력만 둔다. 제안자에게 비밀 디렉터리 ACL,
  승인 그룹, 서비스 관리 권한을 부여하지 않는다.

게이트웨이 패키지 디렉터리에서 서명 서비스를 `gw-signer`로 시작한다.
`OWNER_UID`에는 `id -u gw-owner`의 결과를 지정한다.

```sh
.venv/bin/python -m scripts.signer_server --socket /run/gw-signer/owner.sock \
  --key /var/lib/gw-signer/owner.json --allow-uid "$OWNER_UID"
```

`gw-owner`로 계획 또는 T2 승인을 실행한다. 출력은 기존 오너 CLI 서명 형식을 사용한다.

```sh
.venv/bin/python scripts/owner_approve.py plan --ir ir.json --prepare prepared.json \
  --socket /run/gw-signer/owner.sock --out owner.json
.venv/bin/python scripts/owner_approve.py t2 --ir ir.json --pending pending.json \
  --call call.json --socket /run/gw-signer/owner.sock --out approval.json
```

제안자는 `gw-proposer`로 실행한다. 실행기는 환경을 `PATH`와 `DEMO_MODE=0`으로
구성하고 표준 입출력 이외의 파일 디스크립터를 닫는다.

```sh
.venv/bin/python -I scripts/run_proposer.py -- /opt/gateway/bin/propose
```

공유 UID 박스에서는 제안자 환경과 서명 RPC를 검증하고, 다른 UID 거부는 peer UID
검사 함수에서 검증한다. 동일 UID의 파일 읽기 및 소켓 연결 권한은 공유된다.
운영 배포 검사에서는 제안자 UID로 키 파일 열기, 토큰 파일 열기, 서명 소켓 연결을 시도하여
각각 권한 오류를 확인하고, 제안자 프로세스의 `/proc/self/environ`에서 키 경로와 토큰이
없는지 확인한다.

### C6 감사 체크포인트 소켓

감사 파일을 켤 때는 P19 서명 서비스를 별도 소켓에서 `--audit-only`로 실행한다. 이 모드는 체크포인트 서명만 허용한다. `--allow-uid`에 `gw-runtime`의 UID를 지정하고 소켓 그룹에 런타임을 넣는다. 승인 CLI의 소켓과 UID 구성은 위의 P19 설정을 따른다. 감사 파일의 부모 디렉터리는 런타임이 관리한다.

```bash
.venv/bin/python -m scripts.signer_server --audit-only \
  --socket /run/gw-audit-signer/checkpoint.sock \
  --key /var/lib/gw-signer/audit-owner.json --allow-uid "$RUNTIME_UID"
```

런타임의 `GATEWAY_AUDIT_SIGNER_SOCKET`에 이 소켓을 지정하고, `GATEWAY_AUDIT_PUBLIC_KEY_HEX`에 해당 오너의 공개키를 설정한다. 파일과 검증 명령은 계약서 12절을 따른다.

### LIVE 외부 MCP 등록

`GATEWAY_EXTERNAL_TOOLS`에 등록 JSON의 경로를 설정한다. 기본 경로는 `policies/external_tools.json`이다. 형식은 `policies/external_tools.schema.json`에 있다. 파일이 없으면 등록 목록은 비어 있다.

```json
{
  "servers": [{
    "transport": "stdio",
    "command": ["/opt/mcp/bin/lookup-server", "--stdio"],
    "tools": [{
      "name": "gw.external.lookup",
      "upstream_name": "lookup",
      "tier": "T0",
      "conf": "L1_TEAM",
      "integ": "HIGH",
      "cedar_action": "external.lookup",
      "definition_hash": "sha256:0000000000000000000000000000000000000000000000000000000000000000"
    }]
  }]
}
```

예시 해시는 운영자가 검토한 `tools/list` 응답의 개별 도구 객체와 등록할 명령 배열을 `gateway.external_mcp.definition_hash(tool, command)`에 넘겨 얻는다. 해시 입력은 설명·입출력 스키마·확장 필드를 포함한 원본 객체, 실행 파일 경로와 인수, 실행 파일 바이트의 SHA-256이다. 기존 등록의 해시는 이 방식으로 다시 계산한다. `command`에는 게이트웨이 계정에서 실행할 검토된 절대 경로와 인수를 최대 32개까지 적는다. 자격증명은 등록 파일과 명령 인수에서 제외한다.

T1에는 운영자가 검토한 보상 절차나 런북을 가리키는 `compensation` 문자열을 적는다. 보상 필드가 빠지면 등록을 거부한다. 보상 절차를 쓸 수 없는 변경 도구는 T2로 명시한다. 보상 문자열은 서명된 바인딩에 포함되는 등록 정보이며, 게이트웨이는 실패를 감사하고 운영자가 상류 처리를 확인한다.

LIVE를 재시작하면 `tools/list`의 등록 도구 메타데이터에 `external_binding`과 `risk_tier`가 나온다. 서명할 IR의 `userTask`에 도구 이름, 두 메타데이터 필드 및 실행 인자를 넣는다. `conf`와 `integ`는 인자 전송 대상의 레이블이다. 결과는 등록 기밀 수준과 EXTERNAL/LOW로 저장한다. 정의나 등록 정책을 갱신할 때는 재검토한 해시로 등록하고 새 지문이 포함된 계획에 서명한다.

프로세스를 열기 전에 멱등 SQLite에 런 ID와 전이 ID를 기록한다. 이 시점에 포함된 승인 nonce도 소비된다. 정의 불일치나 응답 실패 뒤에는 같은 런 ID로 상류 세션을 다시 열 수 없다. 상류 응답 읽기는 세션당 64 KiB의 원시 stdout과 10초 실행 예산을 적용하며, 시간 예산은 메모리 저장까지 이어진다. 새 런에서 실행하기 전에 상류 처리 결과를 확인한다.

실행 경로와 파일을 게이트웨이 운영 계정의 쓰기 범위 밖에 둔다. 파일 해시 확인과 프로세스 시작 사이에는 경로를 다시 찾는 구간이 있다. 인터프리터·라이브러리·인수로 지정한 파일은 별도로 배포 무결성을 관리한다. 결과는 상류 동작에 대한 서명 없이 수신하므로 호출 동작의 검증은 상류 구현과 배포 검토에 의존한다.

파이썬으로 등록한 서버는 적재 때 정적 검사를 거친다. 검사는 서버 모듈이 import하는 표준 라이브러리 최상위 이름을 허용 목록과 대조하고, 호출하는 내장 함수를 허용 목록과 대조한다. 해시 범위 무결성은 신뢰 파일 검사와 해시 고정이 지킨다. 정적 검사는 보조 수단으로 가능한 한 많이 거른다. 정적 검사 통과가 서버 코드의 안전을 보증하지 않는다. 정적 검사는 실패 닫힘이라 평범한 코드도 거부할 수 있다. 주요 거부 이름: `typing.get_type_hints`, `functools.singledispatch`·`singledispatchmethod`, `typing.ForwardRef`, 속성·호출 이름 `find_spec`·`import_module`·`load_module`·`run_path`·`run_module`·`exec_module`·`spec_from_file_location`·`spec_from_loader`, `sys`와 `sys`에 묶인 이름의 속성 `modules`(`from sys import modules` 포함), 어떤 수신자에서든 `getattr`의 문자열 `"modules"`, `__self__`, `__globals__`, `f_builtins`, `f_globals`, `_getframe`, `getattr_static`, `_setoption`, `_getcategory`, `breakpointhook`, `__breakpointhook__`, 내장 `help`·`breakpoint`. 지역 클래스의 같은 이름 메서드도 거부된다. 거부되면 해당 호출을 서버 코드에서 다른 형태로 바꾸거나 별도 프로세스로 옮긴다. 정적 검사의 속성 ID는 해시 고정 LIVE-P55와 등록 로드 LIVE-P58이다. 우회 범주는 상수가 아닌 이름 인자, dir 훑기, inspect.getmembers, string.Formatter.get_field, 상수가 아닌 attrgetter·methodcaller 문자열, f_locals, __subclasses__ 경유 로더, warnings._processoptions이다. 알려진 우회가 있다. 정적 검사는 최선 노력이고 경계는 프로세스 격리다.

외부 T2에는 `GATEWAY_APPROVAL_MAX_PENDING`, `GATEWAY_APPROVAL_TTL_SECONDS`, `GATEWAY_APPROVAL_RATE`를 내장 T2와 같은 오너별 기준으로 적용한다. C6를 켜면 정의 불일치, 도구 오류, 응답 크기·시간 초과가 감사 파일에 기록된다. 저장소 루트에서 `C11_METRICS=1 python scripts/metrics.py`로 외부 도구가 포함된 미중재 경로 수를 확인할 수 있다. 지표는 자체 합성 등록을 사용한다.

## LIVE 메일 커넥터

기본값은 모의 발신이다. LIVE 서버 시작 전에 `GATEWAY_SEND_CONNECTOR=mail`과
`GATEWAY_MAIL_RECIPIENTS=qa@example.com,ops@example.com`을 설정하면 메일 커넥터를 선택한다.
허용 목록은 주소 전체를 대소문자까지 비교한다. 서명된 계획의 `gw.message.send` 수신처와
호출 수신처가 목록에 있어야 한다. 오너가 행동 해시에 서명하면 기본 동작으로
`dry_run`을 반환한다.

`GATEWAY_MAIL_LIVE_SEND=1`은 오너 승인 후 제공자 연결 지점을 호출한다. 현재 연결
지점은 오류로 중단한다. 제공자 연동 시 런타임에서 `GATEWAY_MAIL_API_KEY` 환경변수를
참조한다.
