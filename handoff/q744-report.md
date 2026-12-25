보안 감사 대상

- `web/harness/api.py`의 `API_ROUTES`에 다운로드 경로를 등록하고 `handle`의 공통 메서드·본문 검증 뒤에 응답을 추가한다. `RunStore`의 상태와 공개 감사 조회를 사용한다.
- `web/harness/export_hash.py`는 정렬된 JSON의 SHA-256을 계산한다.
- `web/harness/tests/test_export.py`와 `security/properties.md`에 내보내기 계약과 재현성 검사를 연결한다.

작업 시작 시 `integration/r21`은 `4078f67a1e54998236efed2115ad0d5cbf5be468`이었다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `910cf7b0e0ec7e17ea7f868109778a9b4599987a`였다. 작업 기준에 `f10a873`이 포함되어 있다.

`test_api.py`는 공통 라우팅과 응답 형식을 검증한다. `test_builder_plaza.py`는 빌더의 광장 위임과 표면 제한을 검증한다.

## 구현 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `aed8efc` |
| 해시 명령 | `3626d75` |
| 다운로드 경로 | `e2d61fc` |
| 시험과 LIVE-P592 | `b32f8f4` |
| 감사 누락 검증 | `ee18346` |

보고서 확정 커밋은 `git log -1 --format=%H -- handoff/q744-report.md`로 확인한다.

빌더와 루프백 서버는 요청 단위로 저장소 접근을 직렬화한다. 내보내기는 그 경계 안에서 상태와 기존 `audit_rows()`, `audit_summary()`를 읽는다. 공통 JSON 응답 함수가 키를 정렬하고 다운로드 분기가 첨부 헤더를 붙인다. 기준 버전과 기존 정상·오류 요청 13종의 상태 코드, 헤더, 본문 바이트를 비교해 일치함을 확인했다.

## 실제 실행

루프백 빌더를 별도로 두 번 띄워 새 RunStore를 만들고 시드 42로 실행했다. 화면과 정적 파일은 HTTP로 읽었고, 조작은 화면이 사용하는 API 경로에서 수행했다.

| 단계 | 두 실행의 관측 결과 |
| --- | --- |
| H-0 | 기존 빌더 데모 엔드포인트 점검 `--extra`는 첫 실행에서 14/14 통과했다. 두 실행 모두 광장 HTML과 JS·CSS가 200이었고 초기 상태는 18단계, `done=false`였다. |
| H-1 | 꽂기 전 실행은 `blocked`였다. OpenAI·Anthropic·MCP의 주인별 첨부 해시 앞 8자는 A `146977eb`, B `10a9e388`, C `92b500b1`였다. |
| H-2 | 3단계 주인 A 확인에서 `waiting_confirm`으로 멈췄다. 공용 항목은 0건이었다. 주인 B의 확인은 `not_your_confirmation`이었고 대기 파일은 바이트까지 유지됐다. |
| H-3 | 3·6·9단계에서 A·B·C가 각자 확인했다. 13·18단계는 A→B→C, 15단계는 A→B 순서로 확인했다. |
| H-4 | 13단계 `signed_by`는 A·B·C였다. 14단계 조회에 ‘토요일 오후 3시 모임 제안’이 나왔다. |
| H-5 | 15단계는 `deny`, `missing_owner_signature`, HTTP 403이었다. |
| H-6 | 개인 원문을 읽은 뒤 17·18단계는 `deny`, `no_write_down`, HTTP 403이었다. |
| H-7 | 대기 감사는 4행·연결 0개·`ok=true`였다. 완료 감사는 49행·연결 14개·`ok=false`였다. 생성한 서명값과 개인 원문을 각 파일에서 문자열로 검색해 각각 0건을 확인했다. |
| H-8 | 두 실행의 대기 파일끼리, 완료 파일끼리 `cmp`가 모두 일치했다. `bash scripts/harness_plaza_repro.sh`는 `harness-plaza repro OK`를 출력했다. |

| 시점 | 상태 | 바이트 | SHA-256 |
| --- | --- | ---: | --- |
| 확인 대기 | `done=false`, `next=3` | 3623 | `f8232be9e81455f80f7b9fc00607beab1e24e7b196a29e97067559abe1a1ce24` |
| 완료 | `done=true`, `next=null` | 9982 | `0ceaa93075da05592607216f85f2cb18a8206fd44b882134193f249b6c7ccfbb` |

`python -m web.harness.export_hash FILE`은 완료 다운로드와 `python -m json.tool`로 들여쓰기한 사본에서 같은 다이제스트를 한 줄로 출력했다. 시험의 실제 시나리오에서 M9 검증이 집계한 다섯 노드의 전체 감사 루트도 두 번 일치했다.

## 기존 감사 모듈 결함

`mesh.harness_audit`와 `mesh.verify_audit`는 네 노드만 담은 `mesh.common.NODE_IDS`를 순회한다. 세 주인 실행의 `private-C`가 감사 행과 요약에서 빠진다. 완료 시 기존 검증기는 `gateway#12: peer_record_hash does not resolve`를 기록한다. 같은 디렉터리의 다섯 노드를 읽는 `mesh.scenarios.m9_plaza.verify_nodes` 결과는 `ok=true`, 연결 16개였다. 내보내기는 기존 요약의 `ok=false`를 그대로 반환한다.

빠진 노드 단언만 `xfail(strict=True)`로 표시했다. 완료 시 요약과 다섯 노드 검증을 비교하는 재현 명령은 다음과 같다.

```bash
export PATH="/home/box/gate-venv-t/bin:$PATH"
export PYTHONPATH="$PWD/gateway:$PWD"
d=$(mktemp -d)
python -m mesh.harness_plaza --dir "$d" --auto --json
python -m mesh.harness_audit "$d" --json
python -m mesh.verify_audit "$d"
python -m pytest web/harness/tests/test_export.py -q -rx -k summary_lists_all_run_nodes
```

## 시험 결과

- `python -m pytest web/harness -q`는 지정 가상환경에서 32개 통과, 예상 실패 1개로 종료했다.
- 지정 가상환경의 `-q -n 4` 실행에서 하네스, 빌더 광장, 문서 속성 정의·참조, M1 감사 루트, 공식 S1~S3 루트 시험이 통과했다. 예상 실패는 감사 요약의 노드 누락 1개다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python bash scripts/ci_gate.sh --only pytest`는 1628개 통과, 1개 건너뜀, 실패와 오류 0개였다.
- `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다.
