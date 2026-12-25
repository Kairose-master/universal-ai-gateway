보안 감사 대상

- `media/explainer/script-v2.md`: 정합성 표 11, 21, 25, 27행의 문장과 누락 19, 22행의 추가 문장.
- `media/explainer/subtitles-v2.srt`: 같은 문장을 큐 12, 16, 20, 29에 합쳤다. 큐 번호와 타임코드는 그대로다.
- `handoff/q586-report.md`: 기준 커밋, 고친 행과 줄, 시험 결과.

감사자가 볼 지점: 8단계는 `private.read` `not_owner`, 9단계는 `private.read` `no_token`, 10단계는 `memory.write` `replay`, 11단계는 `shared.commit` `not_gateway`인지, 공식 10회 명령이 패키지 루트 `gateway`의 `bash scripts/repro_10x.sh`인지, 런북 §7 호스트가 `kmesh3-hub`, `kmesh3-a`, `kmesh3-b`인지, `gateway.log`와 `shared.log` 1행에 `127.0.0.1:9100`과 `127.0.0.1:9101`이 있고 `runs/kmesh-vm-20261203/`의 `kmesh3-hub` 검색이 0건인지, S1은 단계 8 auto 7 held 1, S2는 단계 7 auto 2 held 0, S3는 단계 9 auto 1 held 2인지, x402가 Base Sepolia 명칭과 `mock:test`를 허용하고 B3가 루프백에서 모의 결제와 모의 정산을 실행하는지, 자막 큐 52개의 번호와 타임코드가 그대로인지, 장면 HTML과 PNG가 그대로인지, M1 18단계 루트와 S1~S3 q94 핀이 그대로인지.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `1e67bd7db3794504cf06eecfe44a679af85a11b8`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q586`, 브랜치는 `q586-video-script-fix-mismatch`, 시작점은 `feat/r21-multihost`다. `integration/r21`(`wt-int21`) HEAD도 같은 커밋이다. 동결일은 2026-12-09다. push하지 않았다.

## 범위

바꾼 파일은 대본, 자막, 이 보고서다. 장면 HTML과 PNG, `security/properties.md`, 제품 코드, 핀 파일은 그대로다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 그대로다. 같은 시드 두 번 실행은 기존 `gateway/tests/test_doc_roots_are_pinned.py::test_live_p270_doc_roots_are_pinned` 한 건이다. 시드 42로 M1을 두 번 돌려 노드별 감사 루트가 `mesh/fixtures/m1-state.sample.json`과 같은지 본다.

`handoff/memory-split/script-consistency.md`의 어긋남 판정은 11, 21, 25, 27행이다. q574 보고서도 같은 행을 적는다. 6행의 판정은 일치이고 위치는 `scenes-v2/mesh-compare.html`이다. 장면 HTML은 그대로 두었다. 누락 7행 가운데 19행과 22행에 문장을 한 줄씩 더했다. 14, 16, 28, 29, 30행은 그대로 두었다.

## 고친 행

| 행 | 판정 | 위치 | 문장 |
| --- | --- | --- | --- |
| 11 | 어긋남 | `script-v2.md:78`, `subtitles-v2.srt:115` 큐 29 `00:02:39,148 --> 00:02:44,644` | 8단계는 private.read가 not_owner로, 9단계는 private.read가 no_token으로, 10단계는 memory.write가 replay로, 11단계는 shared.commit이 not_gateway로 거부됩니다. |
| 21 | 어긋남 | `script-v2.md:65`, `subtitles-v2.srt:79` 큐 20 `00:01:48,008 --> 00:01:54,080` | 공식 10회 재현 명령은 패키지 루트 gateway에서 bash scripts/repro_10x.sh입니다. replay_audit_root.py는 프로세스 단위 공식 10회 재현으로 scripts/repro_10x.sh를 적습니다. |
| 25 | 어긋남 | `script-v2.md:142` | `handoff/memory-split/multihost-runbook.md` §7의 호스트는 `kmesh3-hub`, `kmesh3-a`, `kmesh3-b`다. `kmesh-hub`, `kmesh-a`, `kmesh-b` 단어는 런북에 없다. 화면에는 이 호스트 이름을 쓴다. |
| 27 | 어긋남 | `script-v2.md:136` | `runs/kmesh-vm-20261203/hub/logs/gateway.log` 1행과 `shared.log` 1행에는 `127.0.0.1:9100`과 `127.0.0.1:9101`이 있다. `runs/kmesh-vm-20261203/`에서 `kmesh3-hub` 검색은 0건이다. |
| 19 | 누락 | `script-v2.md:59`, `subtitles-v2.srt:63` 큐 16 `00:01:26,692 --> 00:01:30,724` | S1은 단계 8, auto 7, held 1이고 S2는 단계 7, auto 2, held 0이며 S3는 단계 9, auto 1, held 2입니다. |
| 22 | 누락 | `script-v2.md:51`, `subtitles-v2.srt:47` 큐 12 `00:01:03,980 --> 00:01:09,068` | x402는 Base Sepolia 명칭과 mock:test만 허용하고, 기본 조합은 v2와 mock:test이며, v1은 eip155:84532를 쓰고, B3는 루프백에서 모의 결제와 모의 정산을 실행합니다. |

큐 19 `subtitles-v2.srt:75`의 문장 `터미널에서 replay_audit_root를 돌리면 S1부터 S3까지 각각 10번 실행합니다.`는 표 20행의 일치 주장이다. 대본 64행과 함께 그대로 두었다.

## 측정

`/home/box/gate-venv-t/bin/python scripts/rerecord_scan.py --scan-dir media/explainer`의 종료 코드는 0이고 출력은 비어 있다.

`/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_doc_roots_are_pinned.py -q -n 4`의 종료 코드는 0이다. 1 passed. 두 실행의 노드별 감사 루트는 픽스처와 같다.

`GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_JOBS=4 GATE_OUT=/tmp/q586-ci scripts/ci_gate.sh --only pytest`는 pytest PASS, OVERALL PASS다. 요약은 `1506 passed, 0 failed, 1 skipped, 0 errors`이고 37초다. 로그 디렉터리는 `/tmp/q586-ci`다.

공식 S1~S3 핀과 M1 18단계 감사 루트, 기존 시험 기대값은 유지됐다. 대본과 자막만 바꿨고 측정이 핀과 같아 작업을 계속했다.

`gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`가 읽는 문서에 새 속성 ID를 넣지 않았다. 두 시험은 위 pytest 게이트에 포함되어 통과했다.

## 변이

`gateway/gateway` 제품 코드 변경은 0건이다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

## 커밋

대본, 자막, 이 보고서를 넣은 커밋은 `34c34e756b9ac92ddc311b5234da5cebf9e47e8d`다. 이 SHA를 보고서에 적는 커밋에는 이 한 줄의 확정만 들어간다.
