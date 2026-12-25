# 고아 mesh.node 점검

## 사용

저장소 루트에서 실행한다.

```bash
python scripts/orphan_nodes.py
python scripts/orphan_nodes.py --min-age 60 --top 20
python scripts/orphan_nodes.py --json
python scripts/orphan_nodes.py --kill
python scripts/orphan_nodes.py --ps-file ps.txt --json
```

기본 실행은 총 개수, 번들별 개수, 오래된 순 상위 N, CPU 합을 출력한다. 기본 N은 20이다. 이 실행은 프로세스를 종료하지 않는다.

`--min-age`는 초 단위 나이 하한이다. 이 값보다 어린 프로세스는 보고와 종료 대상에서 빠진다.

`--json`은 같은 내용을 키를 정렬한 JSON으로 표준 출력에 쓴다.

`--kill`은 번들 경로가 디스크에 없는 프로세스만 SIGTERM으로 종료한다. 텍스트 모드에서는 대상 PID를 `SIGTERM <pid>` 줄로 표준 출력 맨 앞에 쓰고 그 다음 신호를 보낸다. JSON 모드에서는 같은 줄을 표준 오류에 먼저 쓰고 표준 출력은 JSON이다. JSON의 `kill_pids`가 그 PID다.

번들 경로가 디렉터리로 남아 있거나 파일로 남아 있으면 종료하지 않는다. 신호를 보내기 전에 `/proc/<pid>/cmdline`을 다시 읽어 `mesh.node`와 같은 `--bundle` 경로가 있을 때만 종료한다.

잘못된 옵션은 종료 코드 2다. `--help`는 종료 코드 0으로 사용법을 출력한다.

`--ps-file`은 `ps -eo pid,ppid,etimes,pcpu,args` 형식의 파일을 읽는다. 생략하면 `ps -ww -eo pid,ppid,etimes,pcpu,args`를 실행한다. 숫자 형식은 `LC_ALL=C`로 고정한다.

## 인자 해석

`mesh/node.py`는 `--bundle`과 `--role`을 받는다. 역할은 `gateway`, `shared`, `private`다.

`mesh/run_demo.py`의 노드 기동 인자는 `python -m mesh.node --bundle <묶음> --role <역할>`이다. `scripts/ci_gate.sh`의 pytest 단계와 `scripts/final4.sh`의 mesh 시험은 pytest를 호출하고, 그 시험이 위 기동을 실행한다.

도구는 인자 열을 공백으로 나눈다. `mesh.node` 토큰이 있고 `--bundle` 다음 값 또는 `--bundle=` 값이 있으면 그 경로를 묶음으로 본다. `--bundle`만 있는 `mesh.assistant` 같은 프로세스는 목록에 넣지 않는다. 경로 안의 공백은 복원하지 않는다.

## 측정

2026-12-04 22:07:28 KST에 저장소 루트에서 다음 명령을 실행했다.

```bash
python scripts/orphan_nodes.py --json --top 20
```

이 측정은 보고 전용이다. 프로세스를 종료하지 않았다.

| 항목 | 값 |
| --- | --- |
| 총 개수 | 121 |
| CPU 합 | 1.5 |
| 묶음 경로 수 | 97 |
| 경로가 있는 묶음 | 20 |
| 경로가 없는 묶음 | 77 |
| 경로가 있는 프로세스 | 25 |
| 경로가 없는 프로세스 | 96 |
| 경로가 있는 프로세스의 CPU 합 | 0.6 |
| 경로가 없는 프로세스의 CPU 합 | 0.9 |

같은 묶음 경로에 `gateway`와 `shared`가 함께 있으면 프로세스 수와 묶음 경로 수가 다르다. 가장 오래된 프로세스의 나이는 8708초이고 묶음 경로는 `/tmp/harness-plaza-qgkwlv73/run-1/hub`이며 그 경로는 남아 있다. 나이 2413초인 `/tmp/ui-snapshot-guard-h7__cguv/builder-plaza-kq6o9dqv/run-0/hub` 묶음은 경로가 없다.

속성 ID는 LIVE-P679다. 시험은 `gateway/tests/test_orphan_nodes.py`다.
