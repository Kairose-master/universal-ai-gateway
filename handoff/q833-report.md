보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `scripts/xfail_inventory.py` | AST로 모은 xfail의 노드, 사유, strict, raises. 같은 입력의 출력 일치. 잘못된 옵션의 종료 코드 2. strict 생략은 거짓으로 남는다. |
| `gateway/tests/test_xfail_inventory.py` | 적용 마커의 strict=True와 비어 있지 않은 사유. `pytest.xfail`의 사유. 도구 출력의 결정성. 옵션 오류의 종료 코드 2와 빈 표준 출력. |
| `security/properties.md` | LIVE-P680 정의와 시험 노드 연결. 행은 세 열이고 끝 공백이 없다. |
| `handoff/xfail-inventory.md` | 건수 47, 도구 표, 보고서 연결, 47건 실행 결과. |
| `handoff/q833-report.md` | 기준 SHA, 검증 명령, 커밋 SHA. |

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`와 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. 작업 사본은 그 커밋에서 `q833-xfail-inventory`로 갈라졌다. `f10a873`은 그 커밋의 조상이다. 동결일은 2026-12-09다. 보고서 작성 시 같은 wt-r21 명령의 출력은 `0d27175ed6220c7295760a92040410558d62e36a`이다. 작업 사본은 시작 커밋에 둔다.

시험 파일과 제품 코드는 수정하지 않는다. `gateway/gateway`는 수정하지 않는다. 보안 판정은 기존 코드의 값을 그대로 둔다. 모듈 결함은 고치지 않고 실행 결과와 재현 명령을 `handoff/xfail-inventory.md`에 적는다. 새 시드 재현 시험은 추가하지 않는다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않는다.

변이 검사는 제품 코드 `gateway/gateway`를 바꾸지 않으므로 필요하지 않다. 실행은 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다. `scripts/ci_gate.sh`와 `scripts/final4.sh`, 변이 단계는 실행하지 않았다.

## 확인

- `scripts/xfail_inventory.py`는 `gateway/tests`, `mesh/tests`, `web`, `deploy`, `sdk`의 적용된 `pytest.mark.xfail`을 AST로 모아 마크다운 표 또는 `--json`으로 출력한다. `deploy`와 `sdk`는 0건이다. 정의되지 않은 옵션은 종료 코드 2이고 표준 출력은 비어 있다.
- 적용 목록은 47건이다. 47건 모두 strict=True와 비어 있지 않은 사유를 가진다. 2026-12-04 실행에서 47건은 XFAIL이고 XPASS와 실패는 0건이다. 19단계 공개 행위자 시험도 기대값 `assistant-B`에서 실패해 XFAIL로 남았다.
- `mesh/tests/test_harness_integration.py`의 `strict_xfail`은 109행에서 `pytest.xfail(reason)`을 호출한다. 호출자가 없고 `strict` 키워드가 없다. 적용 목록에는 넣지 않는다. 시험은 이 호출의 사유가 비어 있지 않음을 고정한다.
- `handoff/q749-report.md` 결함 1과 `handoff/q750-report.md` 결함 1의 xfail 데코레이터는 현재 소스에 없다.
- 머리말 SHA 29건의 연결 보고서는 시험 파일 31행 주석의 q385다. `handoff/q385-report.md`는 이 브랜치에 없다.

## 검증 명령

작업 디렉터리는 `/workspace/kakao-gateway/wt-q833`이다. 해석기는 `/home/box/gate-venv-t/bin/python`이다. 자원 규칙에 따라 pytest 병렬은 쓰지 않았고 대상 시험만 실행했다.

`python -m pytest gateway/tests/test_xfail_inventory.py -q`는 6건 통과, 종료 코드 0이다. 목록 문서 커밋 `0b6c9eeac1f9a5452012c528b77969a39c11f4ae` 위에서 다시 실행해도 같다.

`python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_properties_table_format.py gateway/tests/test_properties_nodes_exist.py gateway/tests/test_properties_test_paths.py -q -n 2`는 종료 코드 0이다.

47개 xfail 노드의 명령과 소요는 `handoff/xfail-inventory.md`의 실행 명령 절에 있다. 각 명령의 종료 코드는 0이다. 이 실행이 띄운 `mesh.node`는 명령이 끝난 뒤 작업 임시 경로에 남아 있지 않았다.

## 커밋

| 커밋 | 내용 |
| --- | --- |
| `2445a8453255b8330145820f36ddc025e3f77209` | 보고서 초안 |
| `8d4607adcdf2e6512a62c947c1e54e9d46f9430e` | xfail 목록 도구 |
| `626fd9a1e3d76ce45bc7621ad825db5883f0cf0a` | LIVE-P680 시험, strict 생략 표시, 속성 행 |
| `0b6c9eeac1f9a5452012c528b77969a39c11f4ae` | 목록 문서와 47건 실행 연결 |

보고서 본문 커밋은 `1623bdcdd033fd7323a22df32fac7092d5adb4df`이다.
