보안 감사 대상

- `scripts/doc_command_check.py`의 경로·옵션·환경 변수 이름 검사와 종료 코드
- `gateway/tests/test_doc_command_check.py`와 `security/properties.md`의 LIVE-P689 연결
- `README.md`, `mesh/README.md`, `deploy/` 안내 문서, `handoff/builder-open-guide.md`의 명령 정합성
- `handoff/q843-report.md`의 수정 근거와 실제 하네스·광장 재현 결과

기준은 작업 시작 시점의 integration/r21 `66c7e54a4c80e57707c178f7e061e537c75725c4`다. wt-r21 HEAD는 `0e4c0f281d850a711c37a7abd4390c014c2a6c6d`다. 동결일은 2026-12-09다.

## 수정 근거

| 문서 | 확인한 불일치 | 수정 |
| --- | --- | --- |
| README.md | `scripts/judge_setup.py`와 `scripts/repro_10x.sh`는 저장소 루트에서 해당 경로에 없다. 실제 파일은 `gateway/scripts/`에 있다. | 저장소 루트에서 실행하도록 작업 디렉터리, 가상환경, 설치 대상, 스크립트 경로를 맞췄다. |
| mesh/README.md | 시나리오 모듈 자리에 템플릿을 넣은 명령은 그대로 실행할 수 없다. 병렬 시험 예시는 현재 작업의 자원 한도보다 큰 값이었다. | M3 실행 명령을 예시로 넣고 시험 예시를 `-n 2`로 맞췄다. |
| deploy/BUILDER.md | 두 기동 점검 스크립트는 `--strict`를 처리하며 도움말에는 표시하지 않는다. 빌더의 설정 표는 실제 `plaza` 표면을 빠뜨렸다. | `mcp`·`demo` 기동 전 점검은 동일한 엄격 검사를 호출하는 `deploy/day_of.py`의 `env`·`startup` 단계로 안내했다. 표에 `plaza`를 추가했다. |
| handoff/builder-open-guide.md | 셸의 `--base <빌더 주소>`는 리디렉션 기호를 포함한다. | 운영자가 지정한 `"$base"`를 인자로 전달하도록 고쳤다. |

검사기는 코드 블록과 인라인 코드의 저장소 경로를 확인한다. 실행 대상과 옵션이 같은 명령에 있을 때 해당 도움말을 조회한다. 별도 인라인 조각에 적힌 옵션은 연결할 명령을 추정하지 않는다. 환경 변수 이름은 명령에 적힌 할당과 프로젝트에서 쓰는 접두사를 찾아 추적되는 실행 소스와 대조한다. 메시 MCP 주소 변수 세 개는 `mesh/mcp_adapter.py`의 노드 목록과 이름 조합 규칙으로 확인했다. 도움말 실행에는 호출자의 환경 변수 값을 전달하지 않는다.

## 실행 결과

표와 JSON 모두 종료 코드 0이었다. 아래 수치는 두 출력에서 검사 행 수를 대조한 결과다.

| 대상 | 경로 | 옵션 | 환경 변수 이름 | 실패 |
| --- | ---: | ---: | ---: | ---: |
| README.md | 11 | 32 | 9 | 0 |
| mesh/README.md | 0 | 67 | 17 | 0 |
| deploy/BUILDER.md | 9 | 6 | 32 | 0 |
| handoff/builder-open-guide.md | 14 | 17 | 0 | 0 |
| 합계 | 34 | 122 | 58 | 0 |

아래 명령은 저장소 루트에서 `PYTHONPATH="$PWD/gateway:$PWD"`를 설정한 뒤 실행했다.

```sh
/home/box/gate-venv-t/bin/python scripts/doc_command_check.py
/home/box/gate-venv-t/bin/python scripts/doc_command_check.py --json
/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_doc_command_check.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py gateway/tests/test_builder_open_guide.py deploy/tests/test_check_strict.py -q -n 2 -r x
/home/box/gate-venv-t/bin/python -m pytest mesh/tests/test_harness_integration.py::test_live_p590_harness_integration deploy/tests/test_plaza_e2e.py::test_live_p590_plaza_e2e -q -n 0
```

- 문서 검사와 속성 ID 참조, 기존 빌더 안내, 엄격 점검 동작 시험은 통과했다. 도움말 누락 단언 두 건은 사유를 달아 `xfail(strict=True)`로 표시했다.
- 실제 하네스와 빌더 통합 시험 두 건이 통과했다. 시드 42의 하네스 실행 두 회에서 API 응답과 노드별 감사 루트가 일치했다. 빌더 시험은 데모 표면의 광장 HTML·JS·CSS 연결, 확인 순서, 감사 검증, MCP 표면의 광장 요청 404와 공식 S1~S3 핀을 확인했다.
- 두 도움말 누락은 `python deploy/env_check.py --help`와 `python deploy/startup_check.py --help`로 재현된다. 실제 옵션 동작은 `deploy/tests/test_check_strict.py`에서 파일 존재와 권한 조건을 바꿔 확인했다. 두 스크립트의 도움말 수정은 후속 판단으로 남긴다.
- `deploy/env_check.py`와 빌더 앱은 `BUILDER_SURFACE` 허용 목록이 다르다. 환경 점검의 허용 목록은 `mcp`·`demo`이며 앱에는 `plaza`도 있다. 배포 안내는 점검 명령의 적용 표면을 명시한다. 광장 MCP 표면에 별도 환경 점검이 필요한지는 후속 판단으로 남긴다.
- M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값을 유지했다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다. 전체 게이트와 변이 검사는 실행하지 않았다. 작업에서 기동한 메시 노드가 남지 않았음을 확인했다.

## 커밋

| 커밋 | 내용 |
| --- | --- |
| `f8da17ee` | 보고서 초안 |
| `34ff3ff0`, `0f2d6241`, `a5eceabe` | 문서 검사기 |
| `f336ba65`, `b363a0e` | README와 운영 안내 수정 |
| `a94992af` | LIVE-P689 정의와 시험 |
| `1824780bccc622f0225f7476e95a308e3787b7b1` | 실행 결과 보고서 |
