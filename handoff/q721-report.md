보안 감사 대상

- `mesh/topology_check.py`의 JSON 중복 키 검출, 포트·소유자·연결 판정, 토큰 표 파일 메타데이터 조회와 출력 경로를 감사한다.
- `mesh/tests/test_topology_check.py`의 정상·결함 입력, 종료 코드, 출력 재현성과 토큰 값 비노출 검증을 감사한다.
- `security/properties.md`의 속성 정의와 시험 연결을 감사한다.
- `handoff/mesh-topology-check.md`의 기동 전 실행 절차와 `handoff/q721-report.md`의 재현 기록을 확인한다.

## 기준

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 모두 `6e4bccb7b0ad8a8d3d319647c96d90e3ed9482e9`다. 이 기준에 `f10a873`이 포함된다. 동결일은 2026-12-09다.

## init과 기존 preflight

- `init`은 루트와 `hub`, `machine-A`, `machine-B`, `owner-A`, `owner-B`, `viewer`에 같은 공개 `topology.json`을 쓴다. M9 또는 C 옵션을 쓰면 `machine-C`와 `owner-C`도 만든다. 역할별 `secrets.json`은 토큰 또는 개인 키를 담고, 실행 CA와 TLS 인증서는 별도 경로에 생성한다.
- 공개 JSON은 `version`, `run_id`, `seed`, `nodes`, `actors`, `keys`를 담는다. `nodes`는 이름을 키로 쓰며 각 노드는 종류·역할 디렉터리·머신·호스트·포트·스킴을 갖는다. 사설 노드에는 `owner`가 있다. 연결 대상은 노드에 연결된 actor의 `node` 필드와 `keys.node`의 키에 나타난다. 토큰 표 파일 경로는 역할 디렉터리와 고정 파일명 `secrets.json`으로 결정된다.
- 기존 LIVE-P523 preflight는 `files`에서 필수 파일과 HTTPS용 TLS 파일을 확인하고, `token-mode`에서 토큰·키 일반 파일의 0600 권한을 확인한다. `ports`에서 TCP 바인드 가능 여부를 확인하고, `owners`에서 공개 키의 주인 목록과 노드의 종류·머신·역할 디렉터리·주인을 대조한다.
- init 기본 포트는 9100, 9101, 9111, 9112이며 C는 9113이다. q721의 정상 재현에는 init 포트 옵션으로 19000번대를 지정한다.

## 명령 실행 결과

`mesh.launch init --out DIR --port-gateway 19000 --port-shared 19001 --port-private-a 19011 --port-private-b 19012`로 정상 묶음을 생성했다. 결함별로 원본을 복사했다. 루트 JSON에 `gateway` 키를 같은 값으로 한 번 더 쓰고, `private-A`의 포트를 19000 또는 20000으로 바꾸고, `private-A.owner`를 지우고, `node-private-A` actor의 대상을 `absent-node`로 바꾸거나, `viewer/secrets.json`을 지웠다. 각 복사본에 이 중 한 가지 수정만 적용했다.

각 행에서 텍스트와 JSON 명령을 각각 두 번 실행했다. JSON을 파싱해 텍스트의 항목·판정·조치와 순서까지 일치함을 확인했다.

| 입력 | 텍스트 출력 | 종료 코드 (텍스트 / JSON) | 두 번의 출력 일치 (텍스트 / JSON) |
| --- | --- | --- | --- |
| normal | `node-names  PASS`<br>`duplicate-ports  PASS`<br>`port-range  PASS`<br>`node-owners  PASS`<br>`node-links  PASS`<br>`token-file-refs  PASS` | 0 / 0 | 일치 / 일치 |
| duplicate-name | `node-names  FAIL  topology.json의 nodes를 확인하고 노드 이름을 한 번씩만 정의한다.`<br>`duplicate-ports  PASS`<br>`port-range  PASS`<br>`node-owners  PASS`<br>`node-links  PASS`<br>`token-file-refs  PASS` | 1 / 1 | 일치 / 일치 |
| duplicate-port | `node-names  PASS`<br>`duplicate-ports  FAIL  노드마다 서로 다른 포트를 지정한다.`<br>`port-range  PASS`<br>`node-owners  PASS`<br>`node-links  PASS`<br>`token-file-refs  PASS` | 1 / 1 | 일치 / 일치 |
| outside-range | `node-names  PASS`<br>`duplicate-ports  PASS`<br>`port-range  FAIL  모든 노드에 루프백 IP와 19000~19999 사이의 정수 포트를 지정한다.`<br>`node-owners  PASS`<br>`node-links  PASS`<br>`token-file-refs  PASS` | 1 / 1 | 일치 / 일치 |
| missing-owner | `node-names  PASS`<br>`duplicate-ports  PASS`<br>`port-range  PASS`<br>`node-owners  FAIL  각 사설 노드에 두 공개 키 목록에 등록된 주인을 지정한다.`<br>`node-links  PASS`<br>`token-file-refs  PASS` | 1 / 1 | 일치 / 일치 |
| dangling-link | `node-names  PASS`<br>`duplicate-ports  PASS`<br>`port-range  PASS`<br>`node-owners  PASS`<br>`node-links  FAIL  actor의 node와 keys.node의 키를 nodes에 정의된 이름으로 수정한다.`<br>`token-file-refs  PASS` | 1 / 1 | 일치 / 일치 |
| missing-token-file | `node-names  PASS`<br>`duplicate-ports  PASS`<br>`port-range  PASS`<br>`node-owners  PASS`<br>`node-links  PASS`<br>`token-file-refs  FAIL  노드의 역할 디렉터리 참조를 확인하고 역할별 secrets.json 파일을 복구한다.` | 1 / 1 | 일치 / 일치 |

M9 init에 `--run-id m9 --port-private-c 19013`을 추가해 생성한 묶음은 JSON에서 여섯 항목이 모두 PASS였고 종료 코드 0이었다. 같은 묶음에 포트 중복, 주인 누락, 연결 대상 누락, 토큰 표 파일 누락을 함께 적용하자 여섯 항목이 모두 출력됐고 해당 네 항목이 FAIL로 나타났으며 종료 코드 1이었다.

## 시험과 변경 범위

- `/home/box/gate-venv-t/bin/python -m pytest mesh -q -n 4`는 118개가 통과했다. 기존 규칙 레지스트리 시험과 M1 18단계·S1~S3 핀 확인 시험을 포함한다.
- `gateway`에서 같은 파이썬과 `-q -n 4`로 `tests/test_docs_property_ids_defined.py`와 `tests/test_design_docs_property_refs.py`를 실행했고 종료 코드 0을 확인했다.
- 기존 mesh 파일, 시나리오, 감사 루트 핀과 기존 시험 기대값은 기준 커밋과 일치한다. 새 시험은 토폴로지 점검 명령의 속성을 검증하며 mesh 시나리오를 기동하지 않는다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 1611개 통과, 1개 건너뜀, 실패와 오류 0개로 종료 코드 0을 반환했다.
- 제품 코드 `gateway/gateway`의 변경이 없어 변이 검사는 필요 없다.

## 작업 커밋

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `ffafa85feaae72a677867b12ca5d080312e7972a` |
| 점검기 | `a6f0439aa247d7c6116de71a8cefa47f2028b704` |
| 시험 | `1e73a33abca99da64355f062ce76166eca0edade` |
| 속성 정의 | `bc34f3dd3fe60a50c567975af3f6b363ca13157c` |
| 사용법 | `6439d13b555c47d87a999087d222d02681733021` |
| 일곱 묶음 실행 기록 | `3a59d2660f4cd106acedd3d0df34cd37d4d19b93` |
| mesh 검증 결과와 커밋 목록 | `04847c0ef0e256274e413348858bf1abada634ae` |
