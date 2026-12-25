보안 감사 대상

- `mesh/owner_cli.py`에서 주인 CLI의 네 오류에 대한 원인과 조치를 확인한다.
- `mesh/tests/test_owner_cli_errors.py`에서 종료 코드와 조치 문구, 동일 입력의 출력 재현성을 확인한다.
- `mesh/README.md`에서 녹화 담당자용 오류 안내를 확인한다.
- `security/properties.md`에서 LIVE-P532 정의와 시험 연결을 확인한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `87865ee453875cc7c7924bb0855f91fc6b3374b4`였다. 이 기준은 `f10a873`을 포함한다. 동결일은 2026-12-09다.

구현 커밋은 `f15b894b02c89dc4dc65e56b2339d49e133105fd`다.

## 실행 결과

`/home/box/gate-venv-t/bin/python -m mesh.owner_cli`에 표의 인자를 붙여 변경 전후에 각 입력을 두 번씩 실행했다. `$bundle`은 임시 주인 묶음이다. 묶음에 테스트용 `topology.json`만 만들었다. 각 시점에서 두 실행의 종료 코드와 stdout·stderr가 일치했다. 표에 표시한 스트림 외에는 출력이 없었다.

| 경우 | 인자 | 변경 전 종료 코드와 출력 | 변경 후 종료 코드와 출력 |
| --- | --- | --- | --- |
| 인자 없음 | 없음 | 2, stderr<br><code>usage: mesh.owner_cli [-h] {sign-declass,sign-meetup} ...</code><br><code>mesh.owner_cli: error: the following arguments are required: cmd</code> | 2, stderr<br><code>하위 명령이 빠졌다. sign-declass 또는 sign-meetup을 지정한다.</code> |
| 묶음 디렉터리 없음 | `sign-declass --bundle "$bundle/missing" --proposal proposal.json` | 1, stderr<br><code>FileNotFoundError: [Errno 2] No such file or directory: &#x27;/tmp/q684-i8ze9abw/owner-A/missing/topology.json&#x27;</code> (전체 traceback은 아래에 기록했다.) | 1, stderr<br><code>주인 묶음 디렉터리를 찾을 수 없다. --bundle에 생성된 owner-A 같은 주인 묶음 디렉터리를 지정한다.</code> |
| 토큰 표 없음 | `sign-declass --bundle "$bundle" --proposal proposal.json` | 2, stdout<br><code>{&quot;ok&quot;: false, &quot;reason_code&quot;: &quot;no_approval_key&quot;}</code> | 2, stdout<br><code>{&quot;ok&quot;: false, &quot;reason_code&quot;: &quot;no_approval_key&quot;, &quot;message&quot;: &quot;주인 묶음에 토큰 표 secrets.json이 없다. 묶음을 다시 생성하고 --bundle에 완성된 주인 묶음을 지정한다.&quot;}</code> |
| 알 수 없는 하위 명령 | `unknown` | 2, stderr<br><code>usage: mesh.owner_cli [-h] {sign-declass,sign-meetup} ...</code><br><code>mesh.owner_cli: error: argument cmd: invalid choice: &#x27;unknown&#x27; (choose from sign-declass, sign-meetup)</code> | 2, stderr<br><code>알 수 없는 하위 명령이다. sign-declass 또는 sign-meetup을 지정한다.</code> |

<details>
<summary>변경 전 묶음 디렉터리 없음의 stderr 전체 출력</summary>

```text
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "/workspace/kakao-gateway/wt-q684/mesh/owner_cli.py", line 85, in <module>
    raise SystemExit(main())
                     ~~~~^^
  File "/workspace/kakao-gateway/wt-q684/mesh/owner_cli.py", line 34, in main
    topo, secrets = load_bundle(Path(args.bundle))
                    ~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
  File "/workspace/kakao-gateway/wt-q684/mesh/common.py", line 290, in load_bundle
    topo = read_json(bundle / "topology.json")
  File "/workspace/kakao-gateway/wt-q684/mesh/common.py", line 285, in read_json
    return json.loads(Path(path).read_text("utf-8"))
                      ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
  File "/usr/lib/python3.13/pathlib/_local.py", line 548, in read_text
    return PathBase.read_text(self, encoding, errors, newline)
           ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.13/pathlib/_abc.py", line 632, in read_text
    with self.open(mode='r', encoding=encoding, errors=errors, newline=newline) as f:
         ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.13/pathlib/_local.py", line 539, in open
    return io.open(self, mode, buffering, encoding, errors, newline)
           ~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: '/tmp/q684-i8ze9abw/owner-A/missing/topology.json'
```

</details>

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4`는 105건 통과했다.
- LIVE-P532 시험과 `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`를 함께 실행해 종료 코드 0을 확인했다.
- `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest`는 통과했다. 게이트 집계는 1609건 통과, 1건 건너뜀, 실패와 오류 0건이다.
- 기준 커밋과 대조해 `mesh/tests/test_rules_registry.py`를 포함한 기존 시험의 기대값, M1 18단계 감사 루트와 공식 S1~S3 핀(q94 루트)이 그대로임을 확인했다.
- 변이 검사는 필요하지 않다. 제품 코드 변경은 `mesh/owner_cli.py`의 오류 안내에 한정된다.
- 실행 결과 표를 기록한 커밋은 `cfee6708adf8039896c29892ad20eab94fca267f`다.
