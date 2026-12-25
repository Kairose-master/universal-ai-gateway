# 세 컴퓨터에서 M2 18단계 실행

허브(게이트웨이+공용), 컴퓨터 A(개인 A+비서 A+주인 A), 컴퓨터 B(개인 B+비서 B+주인 B). 서로는 Tailscale 사설망의 MagicDNS 이름(예: `hub.tailxxxx.ts.net`)으로만 접속한다. 화면 녹화용 단일 기계 절차는 `demo-runbook.md`다. 그 루프백 실행의 `mesh-run.json`과 감사 루트는 호스트 이름·인증서를 레코드에 넣지 않으므로 바이트가 그대로다.

저장소 루트에서:

```sh
export PYTHONPATH=gateway:.
PY=/workspace/kakao-gateway/gateway/.venv/bin/python
```

다른 컴퓨터에는 그 기계의 Python으로 같은 모듈을 실행한다. `pkill`은 쓰지 않는다. 서버는 아래 `mesh.launch run` 프로세스의 PID만 종료한다.

## 1. 허브에서 묶음 만들기

게이트웨이와 공용 메모리가 같은 기계면 `--host-gateway`와 `--host-shared`는 생략한다. 생략하면 둘 다 `--host-hub`다.

```sh
OUT=/tmp/mesh-run
$PY -m mesh.launch init --out "$OUT" --scheme https \
    --host-hub hub.tailxxxx.ts.net \
    --host-a a.tailxxxx.ts.net \
    --host-b b.tailxxxx.ts.net
```

`init`은 이 실행만의 CA와, SAN이 그 호스트 이름인 서버 인증서를 openssl로 만든다. CA 개인 키는 `$OUT/ca/ca.key`(0600)에만 있다. 컴퓨터 묶음에는 자기 서버 인증서·키와 CA 인증서만 있다.

| 컴퓨터 | 가지고 갈 디렉터리 |
|---|---|
| 허브 | `hub/`, `viewer/` |
| A | `machine-A/`, `owner-A/` |
| B | `machine-B/`, `owner-B/` |

`ca/`는 허브에 남긴다. 묶음과 함께 복사하지 않는다.

## 2. 묶음 전달

채팅에 묶음·아카이브·암호를 붙여 넣지 않는다. 일회용 암호는 환경 변수나 런타임 파일로만 넘긴다. 목소리나 암호 관리자처럼 채팅이 아닌 경로로 한 번만 알려 주고, 실행이 끝나면 그 암호는 버린다.

허브에서:

```sh
read -rs MESH_BUNDLE_PASS
export MESH_BUNDLE_PASS
tar -C "$OUT" -cf - machine-A owner-A \
  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:MESH_BUNDLE_PASS -out "$OUT/machine-A.tar.enc"
tar -C "$OUT" -cf - machine-B owner-B \
  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:MESH_BUNDLE_PASS -out "$OUT/machine-B.tar.enc"
unset MESH_BUNDLE_PASS
```

암호를 파일로 두고 싶으면 `openssl enc ... -pass file:/run/mesh-bundle-pass`처럼 런타임 시크릿 파일을 쓴다. 그 파일도 0600이다.

암호화된 파일만 `scp` 또는 Tailscale로 보낸다. 컴퓨터 A에서:

```sh
read -rs MESH_BUNDLE_PASS
export MESH_BUNDLE_PASS
mkdir -p "$HOME/mesh-run"
openssl enc -d -aes-256-cbc -pbkdf2 -salt -pass env:MESH_BUNDLE_PASS -in machine-A.tar.enc \
  | tar -C "$HOME/mesh-run" -xf -
unset MESH_BUNDLE_PASS
rm -f machine-A.tar.enc
```

컴퓨터 B도 `machine-B.tar.enc`로 같은 꼴이다. 풀린 디렉터리 권한은 0600/0700이어야 한다. `ca.key`가 생겼으면 즉시 지운다.

## 3. 노드 띄우기

각 컴퓨터에서 한 터미널은 서버로 둔다. 이 프로세스를 끝내면 그 프로세스가 띄운 노드만 같이 끝난다. 종료는 이 PID에만 `kill`을 보낸다.

허브:

```sh
$PY -m mesh.launch run --role hub --bundle "$OUT/hub"
```

컴퓨터 A, 컴퓨터 B:

```sh
$PY -m mesh.launch run --role a --bundle "$HOME/mesh-run/machine-A"
$PY -m mesh.launch run --role b --bundle "$HOME/mesh-run/machine-B"
```

stderr에 `hub serving pid=...`처럼 PID가 나온다. https면 묶음 `tls/`의 인증서를 그대로 쓴다. 클라이언트는 이 CA만 검증하고 시스템 CA는 보지 않는다.

## 4. 18단계를 컴퓨터별로

다른 터미널에서, 표 순서대로 한 줄씩 실행한다. 각 단계 직후 허브가 `--snap`으로 taint를 남긴다. 이 순서가 루프백 시연과 같은 감사 체인이다.

| 순서 | 컴퓨터 | 명령 |
|---|---|---|
| 1 | A | `$PY -m mesh.launch run --role a --bundle "$HOME/mesh-run/machine-A" --step 1` |
| | 허브 | `$PY -m mesh.launch run --role hub --bundle "$OUT/hub" --snap 1` |
| 2–5 | A, 그 다음 허브 | `--step 2`부터 `--step 5`, 각각 뒤에 `--snap N` |
| 6–16 | B, 그 다음 허브 | `--role b --bundle "$HOME/mesh-run/machine-B" --step N`, 각각 뒤에 `--snap N` |
| 17–18 | A, 그 다음 허브 | `--step 17`, `--step 18`, 각각 뒤에 `--snap N` |

5·16단계는 같은 컴퓨터의 `owner-A`/`owner-B`(묶음 옆 디렉터리)로 주인 서명을 만든다. 승인 키는 그 묶음에만 있다.

18번 스냅샷 다음, 허브에서 한 번:

```sh
$PY -m mesh.launch run --role hub --bundle "$OUT/hub" --finalize
```

## 5. 허브에서 모으기

허브의 `$OUT`은 collect가 끝날 때까지 지우지 않는다. init을 허브에서 했으므로 그 디렉터리에 묶음이 남아 있고, collect가 그 자리의 감사 파일을 읽는다.

A·B는 감사 파일과 단계 JSON만 다시 암호화해서 허브로 보낸다. `secrets.json`, `tls/*.key`, 주인 묶음은 보내지 않는다.

컴퓨터 A:

```sh
read -rs MESH_BUNDLE_PASS
export MESH_BUNDLE_PASS
tar -C "$HOME/mesh-run/machine-A" -cf - scenario private-A/audit.jsonl \
  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:MESH_BUNDLE_PASS -out "$HOME/mesh-back.tar.enc"
unset MESH_BUNDLE_PASS
```

컴퓨터 B는 `private-B/audit.jsonl`로 같은 꼴이다. 허브에서 풀어 원래 묶음 자리에 덮어쓴 뒤:

```sh
$PY -m mesh.launch collect --root "$OUT"
$PY -m mesh.verify_audit "$OUT" --expect "$OUT/mesh-run.json"
```

`collect`가 `mesh-run.json`을 쓰고 체인과 18단계 판정을 확인한다. 종료 코드 0이고 `"ok": true`이면 된다. 출력에 토큰·키·인증서 PEM은 없다.

## 6. 끝난 뒤 정리

각 컴퓨터에서 서버 PID만 종료한다. 그 프로세스가 자기 노드 자식을 내린다.

```sh
kill "$SERVE_PID"
```

그 다음 실행 디렉터리를 지운다. 허브는 CA 키와 묶음 전체를, A·B는 자기 묶음과 암호 파일을 지운다.

```sh
rm -f "$OUT"/*.tar.enc "$HOME"/mesh-back.tar.enc "$HOME"/machine-A.tar.enc "$HOME"/machine-B.tar.enc
rm -rf "$OUT" "$HOME/mesh-run"
unset MESH_BUNDLE_PASS
```

`mesh-run.json`을 남기려면 지우기 전에 묶음 밖으로 복사한다. 그 파일에는 인증서와 호스트 이름이 없다.

## 7. 클라우드 VM 3대 자동 진행

2026-12-03 실행 기록은 `runs/kmesh-vm-20261203/`에 있다.

허브·A·B는 각기 다른 VM이다. 세 VM은 같은 Tailscale 사설망에 userspace 모드로 붙고, 셋 다 환경 변수 `TS_AUTHKEY`에 같은 값을 둔다. 키 값은 출력하지 않는다. `echo`, 로그, 채팅에 넣지 않는다. 사람이 4절의 단계를 한 줄씩 치지 않아도 `mesh.conductor`가 그 순서를 맞춘다. A는 1–5 다음 17–18, B는 6–16, 각 단계 뒤에 허브 `--snap N`, 18 뒤에 `--finalize`, 그 다음 회수본으로 `collect`와 `verify_audit`.

각 VM에서 tailscaled를 띄우고 자기 호스트 이름으로 붙는다. `--socks5-server`는 같은 tailscaled 프로세스의 플래그다.

```sh
tailscaled --tun=userspace-networking --state=mem: --socks5-server=localhost:1055 &
tailscale up --authkey=$TS_AUTHKEY --hostname=kmesh3-hub --ephemeral
```

A는 `--hostname=kmesh3-a`, B는 `--hostname=kmesh3-b`. `--authkey=$TS_AUTHKEY`는 셸이 값을 넘긴다. 명령 치환 결과를 찍지 않는다.

허브는 `tailscale status --json`에서 MagicDNS 접미사를 읽는다. 접미사 필드는 `CurrentTailnet.MagicDNSSuffix`이고, 없으면 예전 필드 `MagicDNSSuffix`다. 둘 다 앞뒤 점이 없다. `Self.DNSName`은 끝에 점이 있으니 호스트 이름에는 접미사를 붙인다.

```sh
SUFFIX=$($PY -c 'import json,subprocess
st=json.loads(subprocess.check_output(["tailscale","status","--json"]))
tail=st.get("CurrentTailnet") or {}
print(tail.get("MagicDNSSuffix") or st["MagicDNSSuffix"])')
OUT=/tmp/mesh-run
$PY -m mesh.launch init --out "$OUT" --scheme https \
    --host-hub "kmesh3-hub.${SUFFIX}" \
    --host-a "kmesh3-a.${SUFFIX}" \
    --host-b "kmesh3-b.${SUFFIX}"
```

userspace 모드에는 tun 장치가 없다. 밖으로 나가는 TCP는 tailscaled의 SOCKS5로 보낸다. 들어오는 TCP는 tailscaled가 같은 포트의 localhost로 넘긴다. 그래서 서버는 topology의 MagicDNS 이름에 묶지 않고 `MESH_BIND_HOST=127.0.0.1`에 연다. 인증서 SAN은 MagicDNS 이름 그대로이고, 클라이언트는 그 이름으로 검증한다.

```sh
export ALL_PROXY=socks5://localhost:1055
export MESH_BIND_HOST=127.0.0.1
```

`mesh.common.call`은 `ALL_PROXY`(또는 `all_proxy`)가 `socks5://` 또는 `socks5h://`이면 HTTP와 HTTPS 모두 SOCKS5 CONNECT를 쓴다. 목적지 이름은 로컬에서 풀지 않고 ATYP 0x03으로 프록시에 넘겨, MagicDNS가 tailscaled에서 풀리게 한다. HTTPS는 CONNECT가 끝난 소켓을 실행 CA로 감싼다. `NO_PROXY`에 있는 호스트는 프록시를 타지 않는다. `ALL_PROXY`가 없으면 예전처럼 직접 연결한다.

확인: 로컬 SOCKS5 스탠드인 뒤에서 `call()`로 `mesh.example.test`에 https `/healthz`를 호출했다. 프록시가 받은 CONNECT는 도메인 이름 `mesh.example.test`였고, 응답은 200이었다. 이름 해석과 TLS는 CONNECT 다음에 일어난다. 비서 B가 private-A를 읽는 8·9단계, 비서 A가 private-B를 읽는 18단계도 같은 `call()`이므로 노드 간 https도 이 프록시를 탄다. 이 환경에는 Tailscale 피어가 없어 실제 테일넷 hairpin은 실행하지 않았다.

허브에서 init이 끝난 뒤:

```sh
MESH_BIND_HOST=127.0.0.1 ALL_PROXY=socks5://localhost:1055 \
  $PY -m mesh.conductor hub --out "$OUT" --port 9190
```

진행기는 `machine-A`+`owner-A`, `machine-B`+`owner-B`를 tar로 묶고 `openssl enc -aes-256-cbc -pbkdf2`로 암호화한다. 암호는 `HKDF-SHA256(TS_AUTHKEY, info="kmesh-bundle-v1")`의 hex다. salt는 RFC 5869대로 SHA-256 길이의 0이다. 암호는 파일·로그·인자로 남기지 않고 openssl에는 `-pass fd`로만 넘긴다. `0.0.0.0:9190`이 요청을 받는다. 헤더 `X-Kmesh-Auth`는 HMAC-SHA256(같은 HKDF 키, role)의 hex다. 틀리면 403이다.

A와 B:

```sh
mkdir -p "$HOME/mesh-run"
MESH_BIND_HOST=127.0.0.1 ALL_PROXY=socks5://localhost:1055 \
  $PY -m mesh.conductor node --role a --hub "http://kmesh3-hub.${SUFFIX}:9190" --home "$HOME/mesh-run"
```

B는 `--role b`. 노드는 자기 역할의 암호화 파일만 한 번 받고, 풀린 권한이 0700/0600인지 확인한다. `ca.key`가 있으면 그 디렉터리를 지우고 바로 끝난다. 그 다음 `mesh.launch run` 서버를 자식으로 띄우고 `/turn`을 1초 간격으로 묻는다. 실행하는 단계 번호는 A `(1, 2, 3, 4, 5, 17, 18)`, B `(6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16)` 안에서 그 순서일 때만 받는다. 허브가 다른 번호를 줘도 실행하지 않는다. `{"done": true}`이면 5절과 같은 회수 아카이브(scenario와 자기 `audit.jsonl`만, 비밀 파일 없음)를 `/back`으로 보내고, 자기 자식 서버 PID만 종료한 뒤 묶음 디렉터리를 지운다.

허브는 `/done`마다 `--snap N`을 한 번만 실행하고, 18 다음에는 `--finalize`를 한 번만 실행한다. A·B의 `/back`이 둘 다 오면 `collect`와 `verify_audit`를 돌리고 `OUT/conductor-result.json`에 `ok`와 감사 루트 4개를 쓴 뒤 끝난다. 그 파일과 `mesh-run.json`을 남기려면 6절에서 지우기 전에 묶음 밖으로 복사한다.
