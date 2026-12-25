# 러너 exit=143·137 되돌림 개선안 (q626, 적용하지 않음)

대상: `/workspace/kakao-gateway/handoff/queue/runner5.sh` (저장소 밖 파일, 작성 시점 sha256 앞 16자 `e9a73f3043d3ff55`, 78행). 이 문서는 설계와 모의 실행 기록만 담는다. 실행 중인 runner5.sh, stager.sh, refill.sh는 고치지 않았다.

기준: integration/r21 `a446cfd06874b270bad229b4073913faa5695639`.

## 1. 현재 동작

완료 판정 블록(43~44행)은 두 갈래다.

- `limited $base.log`가 참이면(마지막 exit 줄이 exit=0이 아니고 로그 끝 15줄에 한도 문구가 있음) `running/$b.md`를 `pending/`으로 옮기고 `$cli.limited`를 만든다.
- 그 밖은 모두 `done/`으로 옮긴다. exit=143도 여기에 들어간다.

2026-12-04 05:00·05:15의 외부 SIGTERM 7건(q589·q591·q592·q593·q594·q595·q596)은 runner.log에 `done ... exit_line=1(exit=143)`으로 남았다.

## 2. 설계

새 함수 `killed_clean <로그> <qid>`는 다음이 모두 맞을 때만 참이다.

1. 로그의 마지막 `exit=` 줄이 `exit=143` 또는 `exit=137`이다.
2. `/workspace/kakao-gateway/handoff/<qid>-report.md`가 없다(기존 `has_rep`와 같은 경로).
3. 작업 사본 `/workspace/kakao-gateway/wt-<qid>`, `wt-<qid>-*` 각각에 대해
   - `handoff/<qid>-report.md`가 없다. 작업 사본 안의 보고서는 기존 `has_rep`가 보지 않던 경로다.
   - 현재 브랜치의 reflog에 `commit`으로 시작하는 항목이 없다. `worktree add -b`로 만든 브랜치는 `branch: Created from ...` 한 줄만 있고, 커밋·amend·병합 커밋은 `commit`, `commit (amend)`, `commit (merge)`로 남는다. 기준 브랜치와 비교하지 않으므로 브리프마다 다른 기준 브랜치를 알 필요가 없다.
   - `git status --porcelain` 출력이 없다(미커밋 변경 없음).
   - 분리된 HEAD 등으로 브랜치 이름을 못 얻으면 거짓으로 본다.
4. 작업 사본이 아직 없으면(시작 직후 종료) 3은 통과한다.

과제 문구의 조건(보고서 없음, 커밋 없음)에 미커밋 변경 없음을 더했다. 12-04의 q596처럼 커밋 없이 미커밋 변경만 있던 작업을 되돌리면 새 실행이 같은 사본을 덮거나 `worktree add`에서 실패하므로, 이 경우는 기존처럼 done으로 두고 사람이 이어받는다.

분기 순서는 `limited` 다음, done 앞이다. 횟수는 `running/$b.retry`에 센다. 값이 2 미만이면 1을 더하고 pending으로 되돌린다. 2이면 done으로 보내고 retry 파일도 done/으로 옮긴다. 따라서 같은 작업은 최대 2번 되돌아가고 세 번째 외부 종료는 done이다. 한도 분기로 pending에 간 작업은 retry 파일을 running/에 남겨 둔다(다음 외부 종료 때 이어서 센다).

`running/$b.retry`는 `*.pid`로 끝나지 않으므로 runner5.sh의 정리 루프와 슬롯 계산(`running/*.$c.pid`), stager.sh의 슬롯 계산(8행)에 잡히지 않는다. refill.sh와 release_holds.sh는 running/을 보지 않는다(`grep -n running`으로 확인).

12-04 사례에 대입하면(2026-12-04 배치 9 보고서 2절의 상태 기준) q592(보고서 있음)·q594(커밋 2390c8c)·q596(미커밋 변경)은 done, q589·q591·q593·q595(변경 없음)는 pending으로 되돌아간다. 사람이 손으로 나눈 결과와 같다.

## 3. diff

```diff
--- a/handoff/queue/runner5.sh
+++ b/handoff/queue/runner5.sh
@@ -10,6 +10,18 @@
 LIMIT_RE="hit your (usage )?limit|usage limit (reached|exceeded)|you.ve hit your|resets [0-9]|rate limit (exceeded|reached)|insufficient credit|out of credit|quota exceeded|resource exhausted|429 Too Many|free quota|token quota|limit_exceeded|rpm exceeded|tpm exceeded|all providers failed|requires more credits|HTTP 402|status 402|payment required"
 limited(){ local code; code=$(grep '^exit=' "$1" 2>/dev/null | tail -1); [ "$code" = "exit=0" ] && return 1
   grep -v '^exit=' "$1" 2>/dev/null | tail -15 | grep -qiE "$LIMIT_RE"; }
+# 외부 종료 판정: 마지막 exit 줄이 143(SIGTERM) 또는 137(SIGKILL)이고, 보고서가 없고, 작업 사본(wt-<qid>, wt-<qid>-*)에
+# 커밋도 미커밋 변경도 없을 때만 참이다. 사본 판정은 브랜치 reflog의 commit 항목과 git status로 한다.
+killed_clean(){ # $1=log $2=qid
+  local code w br; code=$(grep '^exit=' "$1" 2>/dev/null | tail -1)
+  case $code in exit=143|exit=137) ;; *) return 1;; esac
+  [ -f /workspace/kakao-gateway/handoff/$2-report.md ] && return 1
+  for w in /workspace/kakao-gateway/wt-$2 /workspace/kakao-gateway/wt-$2-*; do [ -d "$w" ] || continue
+    [ -f "$w/handoff/$2-report.md" ] && return 1
+    br=$(git -C "$w" symbolic-ref --short HEAD 2>/dev/null) || return 1
+    git -C "$w" reflog show --format=%gs "$br" 2>/dev/null | grep -q '^commit' && return 1
+    [ -n "$(git -C "$w" status --porcelain 2>/dev/null)" ] && return 1
+  done; return 0; }
 start(){ # $1=cli $2=brief
   b=$(basename "$2" .md); mv "$2" $Q/running/; f=$Q/running/$b.md; l=$Q/running/$b.$1.log
   log "start $1 $b"
@@ -41,7 +53,11 @@
       elif [ $age -lt 1800 ]; then continue; fi
     fi
     if limited $base.log; then log "limit $cli $b -> requeue"; touch $Q/$cli.limited; mv $Q/running/$b.md $Q/pending/
-    else log "done $cli $b exit_line=$has_exit($(grep "^exit=" $base.log 2>/dev/null | tail -1)) report=$has_rep age=${age}s"; mv $Q/running/$b.md $Q/done/ 2>/dev/null; fi
+    elif killed_clean $base.log $qid && [ "$(cat $Q/running/$b.retry 2>/dev/null || echo 0)" -lt 2 ]; then
+      n_retry=$(( $(cat $Q/running/$b.retry 2>/dev/null || echo 0) + 1 )); echo $n_retry > $Q/running/$b.retry
+      log "killed $cli $b $(grep '^exit=' $base.log | tail -1) -> requeue retry=$n_retry"; mv $Q/running/$b.md $Q/pending/
+    else [ -e $Q/running/$b.retry ] && mv $Q/running/$b.retry $Q/done/
+      log "done $cli $b exit_line=$has_exit($(grep "^exit=" $base.log 2>/dev/null | tail -1)) report=$has_rep age=${age}s"; mv $Q/running/$b.md $Q/done/ 2>/dev/null; fi
     mv $base.log $Q/done/ 2>/dev/null; rm -f $p
   done
   # 한도 표시는 3시간 뒤 해제
```

적용 방법(정비 때, 러너를 멈춘 뒤): `cd /workspace/kakao-gateway && patch -b handoff/queue/runner5.sh < <(sed -n '/^```diff$/,/^```$/p' <이 문서> | sed '1d;$d')`. 적용 뒤 `bash -n handoff/queue/runner5.sh`로 확인하고 러너를 다시 띄운다. 실행 중인 bash는 스크립트를 읽어 가며 실행하므로 적용 전에 반드시 러너를 멈춘다.

## 4. 남는 문제

- 되돌린 브리프를 다시 실행하면 브리프의 `git worktree add ... -b <브랜치>`가 이미 있는 사본·브랜치 때문에 실패한다. 이 diff는 사본을 지우지 않는다(브랜치 삭제 금지 규칙). 재실행이 이어지게 하려면 브리프 서식에 '작업 사본과 브랜치가 이미 있고 커밋이 없으면 그 사본을 쓴다' 한 줄을 넣어야 한다. 이 문구는 refill·브리프 생성기 쪽 일이고 이번 범위 밖이다.
- 외부 종료가 같은 원인으로 반복되면 같은 작업이 2번까지 다시 죽는다. 상한 2는 이 비용의 상한이다.
- 137은 OOM으로도 난다. OOM이면 되돌린 작업이 다시 죽을 수 있고, 이것도 상한 2에서 멈춘다.

## 5. 모의 실행

복제 디렉터리: `/tmp/q626-sim`. `orig/runner5.sh`는 원본 사본, `new/runner5.sh`는 diff 적용본이다.

### 5.1 문법·적용 확인

```
$ bash -n new/runner5.sh && echo "bash -n new: OK"
bash -n new: OK
$ bash -n orig/runner5.sh && echo "bash -n orig: OK"
bash -n orig: OK
$ cp orig/runner5.sh applytest.sh; patch -s applytest.sh runner5-143.diff && cmp applytest.sh new/runner5.sh && echo "patch apply: identical"
patch apply: identical
```

### 5.2 모의 도구

`sim.sh <orig|new> <시나리오>`는 시나리오마다 새 모의 루트를 만들고 러너 사본을 한 바퀴만 돌린다. 두 사본에 같은 변환을 한다: 경로 `/workspace/kakao-gateway`를 모의 루트로, `BIN`을 빈 디렉터리로, `start $c "$next"`를 `would-start` 로그 한 줄로, `sleep 60`을 `break`로 바꾼다. 따라서 CLI는 실행되지 않는다. 가짜 작업은 이미 끝난 PID(`sh -c true`의 PID), 지정한 exit 줄로 끝나는 로그, 필요하면 가짜 작업 사본(`git worktree add -b q901-x`)을 가진다. `would-start`는 stub가 브리프를 옮기지 않아 codex 슬롯 수만큼 반복되므로 `uniq`로 줄였다. 이 줄은 pending으로 간 브리프를 다음 바퀴의 슬롯 루프가 집는다는 뜻이다.

```bash
#!/bin/bash
# 사용: sim.sh <orig|new> <시나리오>. 러너 사본을 한 바퀴만 돌리고 결과 상태를 출력한다. 실제 CLI는 띄우지 않는다.
set -u
S=/tmp/q626-sim; V=$1; SC=$2; R=$S/run-$V-$SC; rm -rf $R; mkdir -p $R/nobin
Q=$R/handoff/queue; mkdir -p $Q/pending $Q/running $Q/done
# 러너 사본 변환(두 사본에 같게): 경로를 모의 루트로, BIN을 빈 디렉터리로, start 호출을 로그 한 줄로, 한 바퀴 뒤 종료.
sed -e "s#/workspace/kakao-gateway#$R#g" -e "s#^BIN=.*#BIN=$R/nobin#" \
    -e 's#^    start \$c "\$next"$#    log "would-start $c $(basename $next)"#' -e 's#^  sleep 60$#  break#' \
    $S/$V/runner5.sh > $R/runner5.sh
grep -q 'would-start' $R/runner5.sh && grep -q '^  break$' $R/runner5.sh || { echo "변환 실패"; exit 2; }
git -c init.defaultBranch=base init -q $R/repo; git -C $R/repo -c user.name=t -c user.email=t@t commit -q --allow-empty -m base
mkwt(){ git -C $R/repo worktree add -q $R/wt-$1 -b $1-x base 2>/dev/null; }
b=q901-sim.codex
job(){ # $1=exit 줄 $2=로그 본문
  echo "brief q901" > $Q/running/$b.md
  printf '%s\n' "$2" > $Q/running/$b.codex.log; echo "$1" >> $Q/running/$b.codex.log
  sh -c true & pid=$!; wait $pid; echo $pid > $Q/running/$b.codex.pid; }
case $SC in
  143-clean)   job exit=143 "Terminated"; mkwt q901;;
  137-clean)   job exit=137 "Killed"; mkwt q901;;
  143-nowt)    job exit=143 "Terminated";;
  143-retry1)  job exit=143 "Terminated"; mkwt q901; echo 1 > $Q/running/$b.retry;;
  143-retry2)  job exit=143 "Terminated"; mkwt q901; echo 2 > $Q/running/$b.retry;;
  143-commit)  job exit=143 "Terminated"; mkwt q901; git -C $R/wt-q901 -c user.name=t -c user.email=t@t commit -q --allow-empty -m wip;;
  143-dirty)   job exit=143 "Terminated"; mkwt q901; echo x > $R/wt-q901/f.txt;;
  143-wtrep)   job exit=143 "Terminated"; mkwt q901; mkdir -p $R/wt-q901/handoff; echo r > $R/wt-q901/handoff/q901-report.md;;
  143-mainrep) job exit=143 "Terminated"; echo r > $R/handoff/q901-report.md;;
  exit0)       job exit=0 "작업 끝"; mkwt q901;;
  exit0-limit) job exit=0 "You've hit your usage limit"; mkwt q901;;
  limit)       job exit=1 "You've hit your usage limit. resets 3pm"; mkwt q901;;
  exit1)       job exit=1 "error"; mkwt q901;;
  *) echo "모름: $SC"; exit 2;;
esac
bash $R/runner5.sh
st(){ ls $1 2>/dev/null | tr '\n' ' '; }
echo "[$V $SC] pending: $(st $Q/pending)| running: $(st $Q/running)| done: $(st $Q/done)| limited: $(cd $Q; ls *.limited 2>/dev/null | tr '\n' ' ')| retry: $(cat $Q/running/$b.retry $Q/done/$b.retry 2>/dev/null | tr '\n' ' ')"
grep -v 'loop start' $Q/runner.log | cut -d' ' -f3- | uniq | sed "s#^#  log: #"
```

### 5.3 결과

시나리오: 143-clean(사본 있음·변경 없음), 137-clean, 143-nowt(사본 없음), 143-retry1·143-retry2(이전 되돌림 1·2회), 143-commit(사본에 커밋), 143-dirty(미커밋 변경), 143-wtrep(사본 안 보고서), 143-mainrep(handoff 보고서), exit0, exit0-limit(exit=0인데 한도 문구), limit(exit=1, 한도 문구), exit1.

```
$ for sc in 143-clean 137-clean 143-nowt 143-retry1 143-retry2 143-commit 143-dirty 143-wtrep 143-mainrep exit0 exit0-limit limit exit1; do for v in orig new; do ./sim.sh $v $sc; done; done
[orig 143-clean] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-clean] pending: q901-sim.codex.md | running: q901-sim.codex.retry | done: q901-sim.codex.codex.log | limited: | retry: 1
  log: killed codex q901-sim.codex exit=143 -> requeue retry=1
  log: would-start codex q901-sim.codex.md
[orig 137-clean] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=137) report=0 age=0s
[new 137-clean] pending: q901-sim.codex.md | running: q901-sim.codex.retry | done: q901-sim.codex.codex.log | limited: | retry: 1
  log: killed codex q901-sim.codex exit=137 -> requeue retry=1
  log: would-start codex q901-sim.codex.md
[orig 143-nowt] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-nowt] pending: q901-sim.codex.md | running: q901-sim.codex.retry | done: q901-sim.codex.codex.log | limited: | retry: 1
  log: killed codex q901-sim.codex exit=143 -> requeue retry=1
  log: would-start codex q901-sim.codex.md
[orig 143-retry1] pending: | running: q901-sim.codex.retry | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry: 1
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-retry1] pending: q901-sim.codex.md | running: q901-sim.codex.retry | done: q901-sim.codex.codex.log | limited: | retry: 2
  log: killed codex q901-sim.codex exit=143 -> requeue retry=2
  log: would-start codex q901-sim.codex.md
[orig 143-retry2] pending: | running: q901-sim.codex.retry | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry: 2
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-retry2] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md q901-sim.codex.retry | limited: | retry: 2
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[orig 143-commit] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-commit] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[orig 143-dirty] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-dirty] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[orig 143-wtrep] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[new 143-wtrep] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=0 age=0s
[orig 143-mainrep] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=1 age=0s
[new 143-mainrep] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=143) report=1 age=0s
[orig exit0] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=0) report=0 age=0s
[new exit0] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=0) report=0 age=0s
[orig exit0-limit] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=0) report=0 age=0s
[new exit0-limit] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=0) report=0 age=0s
[orig limit] pending: q901-sim.codex.md | running: | done: q901-sim.codex.codex.log | limited: codex.limited | retry:
  log: limit codex q901-sim.codex -> requeue
[new limit] pending: q901-sim.codex.md | running: | done: q901-sim.codex.codex.log | limited: codex.limited | retry:
  log: limit codex q901-sim.codex -> requeue
[orig exit1] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=1) report=0 age=0s
[new exit1] pending: | running: | done: q901-sim.codex.codex.log q901-sim.codex.md | limited: | retry:
  log: done codex q901-sim.codex exit_line=1(exit=1) report=0 age=0s
```

판독:

- 143: `new 143-clean`, `137-clean`, `143-nowt`는 brief가 pending으로 가고 retry=1이 된다. `143-retry1`은 retry=2로 되돌린다. `143-retry2`는 done으로 가고 retry 파일도 done/으로 옮긴다. `143-commit`, `143-dirty`, `143-wtrep`, `143-mainrep`는 orig와 같은 done이다.
- exit=0: `exit0`, `exit0-limit`은 orig와 new의 상태와 로그가 같다(done).
- 한도: `limit`은 orig와 new 모두 pending과 `codex.limited`다. `exit1`(한도 문구 없는 비정상 종료)도 orig와 같은 done이다.
- `143-retry1`·`143-retry2`의 orig 줄에서 retry 파일이 running/에 남는 것은 원본에 retry 처리가 없어서이고, 실제 운용에서는 원본이 retry 파일을 만들지 않으므로 생기지 않는다.
