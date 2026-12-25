보안 감사 대상

## 변경 파일과 감사 지점

| 파일 | 감사할 지점 |
| --- | --- |
| `scripts/rerecord_scan.py` | 시나리오 핀과 M1 샘플 노드의 `audit_root`를 합쳐 현재 집합을 만든다. 일치하지 않는 표기를 파일과 줄 번호로 출력한다. |
| `gateway/tests/test_rerecord_scan.py` | 임시 대본의 옛 전체 루트와 축약 루트가 출력되고 1로 끝나는지 확인한다. 현재 핀과 M1 루트로 바꾸면 출력 없이 0으로 끝나는지 확인한다. |
| `security/properties.md` | 기존 LIVE-P 최대값 420 다음에 점검 동작을 LIVE-P421로 정의했다. 시험 표기는 (속성 ID 없음)이다. |
| `handoff/q532-report.md` | 저장소 실행 결과와 q513 재녹화 파일 목록의 대조를 기록한다. |

작업 시작 때 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD`는 `a7c24fa4e024c438f91a59334acb2e8505cf83e5`다. 이 커밋은 `89f9662`를 포함한다. 작업 사본은 `/workspace/kakao-gateway/wt-q532`이고 브랜치는 `q532-rerecord-scan-script`다.

## 실제 점검과 q513 대조

- `scripts/rerecord_scan.py`의 종료 코드는 1이다. Git 추적 텍스트 77개 파일에서 현재 집합에 없는 표기 1,238건을 출력했다. 기본 범위는 Markdown과 일반 텍스트, 자막, HTML, JSON이다. `sha256:` 뒤 8~64자리 16진수를 대조하며, 줄임표 뒤에 끝자리가 있으면 접두사와 끝자리가 같은 현재 루트에 속하는지 확인한다.
- `scripts/rerecord_scan.py --scan-dir media/explainer`의 종료 코드는 0이고 출력은 비어 있다. 현재 녹화 대본, 자막, 장면 HTML에서 범위에 해당하는 옛 루트 표기가 검출되지 않았다.
- q513과 파일 목록은 일치하지 않는다. q513이 재녹화 대상으로 기록한 장면 09~11은 저장소 밖 MP4에 있고, `mesh-term-1.png`, `mesh-term-2.png`, `mesh-term-3.png`, `mesh-compare.png`도 저장소 밖 화면이다. 이 점검은 텍스트를 읽는다. q513이 화면에서 확인한 옛 접두사 `91cb169e`, `8ac8b937`, `0c749ace`의 전체 표기는 `runs/kmesh-vm-20261203/conductor-result.json`, `runs/kmesh-vm-20261203/mesh-run.json`, `handoff/q470-report.md`에서 모두 검출됐다.
- 저장소 전체 출력에는 공식 S1~S3 핀, 레코드 해시, 서명용 다이제스트도 들어간다. 비교 집합은 요청한 시나리오 핀과 M1 샘플 노드 루트다. 텍스트 점검은 같은 형식의 해시 표기를 모두 대조하므로 전체 검출 수를 재녹화 건수로 쓰려면 판독이 필요하다.

## 검증

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_rerecord_scan.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_doc_roots_are_pinned.py -q -n 4`는 종료 코드 0이다. 기존 M1 시험은 시드 42로 두 번 실행해 핀을 대조한다.
- `scripts/ci_gate.sh --only pytest`는 지정 가상 환경에서 전체 통과다. 1,479건 통과, 1건 건너뜀, 29건 기대 실패를 기록했다.
- 변이 검사는 필요 없다. 변경 범위는 점검 스크립트, 시험, 문서다.

변경 커밋은 `0b8997d6b15bf43ef73cb41c99c0aecf9ced35a2`다. 이 SHA를 기록하는 후속 커밋은 보고서만 갱신한다.
