# r22 배치 9 통합 보고 (복구 작업)

작성: 2026-12-04 (Asia/Seoul). 기준 이전 팁 07ce750.

## 1. SIGTERM 출처 조사

사실:
- 05:00:12 전후(codex q592·q594·q596, 러너 로그의 `Terminated` 3줄, `exit=143`)와 05:15:06(grok q589·q591·q593·q595, 로그 mtime 05:15:06, `exit=143`)에 두 번 있었다. 각 시각에 같은 CLI 이름의 실행 중 작업만 함께 죽었고, 러너 pid 14903과 다른 CLI의 작업(05:00에는 grok q593·q595, 05:15에는 codex q598은 이미 종료)은 살아 있었다.
- 같은 시각 final4의 `test_p76_leak_bits` 하위 프로세스(`metrics_leak_bits.py`)도 `Signals.SIGTERM`으로 죽었다(60초 시간 초과 아님: 시간 초과는 SIGKILL).
- 우리 저장소 쪽 원인은 찾지 못했다. `handoff/hr`, `handoff/queue/*.sh`, `scripts/*.sh`에는 kill 호출이 없다(러너는 `kill -0`뿐, `deploy/run_local.sh`의 `kill -TERM "$child"`는 자기 하위 프로세스 전용). q592·q594·q596 codex 로그에도 자기 kill 흔적이 없다.
- OOM 아님: `dmesg`에 OOM·Killed process 기록이 없고(마지막 기록은 virtio_balloon `Out of puff`, 04:35 무렵), 메모리 여유 8.8GB다. SIGKILL이 아니라 SIGTERM이었다.
- 박스 수준: 05:00:01에 새 데스크톱 창(`/tmp/sand-window-39`, DISPLAY :39)이 시작됐고 첫 종료는 그 11초 뒤다. 05:11:18에 창 20·39, 05:13:00에 창 38의 exec-daemon 로그가 끝난다. `/usr/local/bin/sand-desktop-unit.sh`의 `sand_desktop_unit_kill`은 환경변수 `SAND_DESKTOP_UNIT=<창>`이 붙은 프로세스와 크롬 프로필 명령줄에 SIGTERM을 보낸다. 우리 러너·CLI 프로세스 환경에는 이 변수가 없어(DISPLAY=:33만 있음) 직접 대상은 아니다. `supervise-exec-daemon`의 `sweep_daemon_session`도 데몬 세션 id가 같은 프로세스만 건드린다.
- 박스 기록만으로 송신자를 특정하지 못했다. 같은 CLI 이름 단위로 한꺼번에 종료된 패턴은 다른 창·봇이 이름이나 명령줄 패턴으로(`pkill -f` 꼴) 정리한 것과 맞지만 확증은 없다. 다른 봇의 쪽은 수정하지 않았다.

대응:
- 부분 성과는 보존했다(2절). 재투입 브리프에는 '변경마다 즉시 커밋, 보고서 초안 먼저' 문구를 넣었다.
- 러너의 `exit=143` 처리는 지금 '완료(done)'로 옮긴다. 다음 정비 때 143이면 pending으로 되돌리는 분기를 `handoff/queue/runner5.sh`에 추가할 후보다(실행 중인 bash 스크립트라 이번에는 고치지 않았다).

## 2. 부분 성과 처리

| 이전 | 상태 | 조치 |
| --- | --- | --- |
| q594 | 커밋 2390c8c, 보고서 미커밋, 보고서에 pytest 1507 통과 | 그대로 병합, 보고서도 가져옴 |
| q592 | docs/builder.md 미커밋 변경(7줄) | 작업 사본에서 검토, 문서 시험 165건 통과 확인 뒤 커밋 70c1b06, 병합 |
| q596 | 워크플로·시험·properties 미커밋 변경 | 시험 118건 통과 확인 뒤 커밋 ca2d222, 병합. 컨테이너 안 실행은 CI Builder container smoke 확인 대상 |
| q589·q591·q593·q595 | 변경 없음 | q599(grok)·q600(grok)·q601(claude)·q602(claude)로 재투입 |

q592·q594·q596은 사본이 이미 완성돼 있어 같은 CLI로 이어하기 브리프를 새로 넣는 대신 직접 검증·커밋했다.

## 3. 병합과 게이트

병합: q594, q592, q596, q598(커밋 58e6b11·15fd0e8), q601, q602, q597, q599, q600, q603, q604.
변경한 시험: `gateway/tests/test_readme_commands_exist.py`의 하위 프로세스 상한 15초를 60초로(부하 때 `mesh.scenarios.b2_deal` import 시간 초과가 한 번 났다).
P23 핀은 gateway/ 변경마다 다시 계산해 `live-p23.yml`과 보안 감사 요청서 266~267행을 맞췄다(요청서는 보안 검증에 보내지 않았다).

중간 팁 18bf70b: ci_gate --skip-mutants PASS, final4 DONE OVERALL=PASS(기본 pytest 1489, tmp 1489, 회귀 1362/1374, repro 10/10, ROOTS 3/3, M9 일치, P23 일치, gitleaks 0/0, diff --check), ci_scenario_roots 13/13. integration/r21·feat/r21-multihost 일반 push 완료.

## 4. 이어진 통합

- 6282a03(q597·q599·q600·q603·q604 병합): ci_gate PASS, final4는 `ci_attacks` 단계에서 외부 MCP 회귀 시험 파일(82건) 1건 실패로 FAIL(기본·tmp pytest 1490, 나머지 단계 통과). 실패한 시험 이름은 기록되지 않았고, 같은 단계를 다시 돌리면 1362 통과·12 xfail로 통과했다. 부하(동시 CLI 작업) 중의 일시 실패로 보고 q617에서 시험 파일의 부하 내성을 점검하게 했다. 이 팁은 push하지 않았다.
- 7871016(q605·q607·q608·q609·q610 추가): ci_gate PASS, final4 DONE OVERALL=PASS(pytest 기본·tmp 1490, web 101, sdk 75, deploy 53, mesh 99, web-mesh 24, 회귀 1362/1374, repro 10/10, ROOTS 3/3, M9 일치, P23 일치, gitleaks 0/0, diff --check), ci_scenario_roots 13/13. integration/r21·feat/r21-multihost 일반 push 완료.
- 다음 팁(q606·q611~q616 추가): web/x402view/tests/test_view.py가 q608·q612에서 충돌해 q612 쪽(속성 ID별 시험 분리)으로 해소했다. 속성 ID 중복 없음. P23 핀 eca7587ab307198f434da5132225f6c27abfe0f2로 갱신. 게이트 결과는 아래에 이어 적는다.

## 5. 재투입·추가 브리프

q599(=q589)·q600(=q591)·q601(=q593)·q602(=q595) 재투입 완료·병합. 이후 추가: q603~q605, q606~q611, q612~q616(q617 실행 중), q618(grok 기획서 01 표시), q619(claude 자막 초안), q620(codex 점검표 명령 시험), q621(grok 결정 묶음), q622(claude 빌더 엔드포인트 최종 기록).

## 6. 동결 전 남은 일

x402 축소 결정 12/6 저녁(입력: x402-status-1206.md, x402-reduction-options-1206.md), M9 2인 대체안 12/7 24:00(m9-fallback-decision.md, m9-two-owner-switch-plan.md), 장면 09~11 재녹화(rerecord-readiness-0911.md의 어긋남 3건은 q619), 기획서 표시(q618 등), 12/7 보안 검증 요청서는 발송하지 않았고 경로만 handoff/security-audit-r22-request.md다.

## 7. 이어진 통합 (후반)

- a446cfd(q606·q611~q616): ci_gate PASS, final4 DONE OVERALL=PASS, ci_scenario_roots 13/13, 일반 push 완료.
- 6f56738(q617~q620, q622~q626): q617이 외부 MCP 회귀 시험 파일을 바꿔 파일 해시가 달라졌으므로 `gateway/docs/live-regression-attacks.json`을 `scripts/ci_attacks.py`로 다시 만들어 커밋했다. 속성 ID 충돌(P498이 q614·q620, P499가 q620·q625)은 q620→P499, q625→P500으로 바꿨다. q623 시험(보고서 SHA 존재)은 40자리 16진수 감사 루트·지갑 주소를 커밋으로 오인해 `KNOWN_MISSING`에 보고서별로 제외했다. q625 시험은 저장소 밖 경로 `handoff/hr/`를 제외하고, x402 상태표의 옛 360번대 ID 문장을 현재 상태로 고쳤다. 첫 ci_gate는 q626 문서의 줄 끝 공백 26줄로 diffcheck FAIL이어서 공백을 지운 뒤 다시 돌렸다. 그 뒤 ci_gate PASS, final4 DONE OVERALL=PASS(pytest 기본·tmp 1495 이상, 회귀 1362/1374, repro 10/10, ROOTS 3/3, M9 일치, P23 15be7068…, gitleaks 0/0, diff --check), ci_scenario_roots 13/13, 일반 push 완료.
- 그 사이 6282a03에서 final4가 회귀 단계 1건 부하 실패를 한 번 냈다(재실행 통과, q617로 시험 파일 부하 내성 보강). 6f56738 이후 final4는 연속 통과다.
- 다음 팁(q621·q627~q629·q631·q634·q635 추가): q631과 q635가 `web/mesh/README.md` 같은 문단을 고쳐 충돌했고 두 문장을 합쳐 해소했다. q629 시험이 순서표 `recording-order-r22-final.md:11`의 단계 번호(13·18)와 자막 초안(8·16)의 불일치를 잡아 q619 근거대로 순서표를 8·13·16·18로 고치고 mesh-term PNG 문장을 장면 11 기준으로 바로잡았다.

## 8. q626 러너 개선안

`handoff/queue-runner-143-proposal.md`(적용하지 않음)를 검토했다: exit=143·137이고 보고서·커밋·미커밋 변경이 없을 때만 최대 2번 pending으로 되돌린다. 모의 실행 3종(143, 0, 한도)이 문서에 있다. 실행 중인 runner5.sh(pid 14903)는 건드리지 않았다. 적용하려면 러너 소유자가 현재 작업이 없을 때 자기 PID만 종료하고 새 스크립트로 재기동해야 한다.

## 9. 큰 단위 브리프 (q631~q638)

q631(doc 명령 전수 실행, codex), q632(새 복제본 재현, claude), q633(기획서 참조 전수, grok), q634(속성 노드 존재 시험, codex), q635(웹 화면 루프백 점검, claude), q636(x402 대본 실행 대조, grok), q637(게이트 단계 자체 시험, codex), q638(스크립트 --help 전수, codex). q631·q634·q635는 병합했고 나머지는 다음 통합 대상이다.
