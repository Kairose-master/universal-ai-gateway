보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| handoff/builder-deploy-prep.md | 두 표면의 배포 계약과 로컬 점검 절차 |
| scripts/builder_prep_check.py | 루프백 기동, 자식 PID 정리, 결정적 출력 |
| gateway/tests/test_builder_prep_check.py | 명령 계약, 출력 재현성, 환경 변수 값 비노출 |
| security/properties.md | LIVE-P609 정의와 시험 노드 |
| handoff/q761-report.md | 기준 커밋과 실행 기록 |

- 작업 시작 시 integration/r21 기준은 `8dd0d3390c64545b80f149837003278c94bf0f83`이다.
- 작업 시작 시 wt-r21 HEAD는 `32f2e5394171363611e4b89356d4b598bc509375`이다.
- 동결일은 2026-12-09다.

## 로컬 실행 기록

정상 실행 세 번의 종료 코드는 모두 0이고 표준 오류는 모두 0바이트다. 소요 시간은 호출 직전부터 종료 직후까지 단조 시계로 측정했다.

| 실행 | 출력 형식 | 소요 시간 | 판정 |
| --- | --- | ---: | --- |
| 1 | 기본 텍스트 | 4.247초 | 12개 통과, 0개 실패 |
| 2 | JSON | 3.601초 | 12개 통과, 0개 실패 |
| 3 | JSON | 3.423초 | 12개 통과, 0개 실패 |

실행 1의 표준 출력이다.

```text
environment OK
startup OK
demo-start OK
demo-health OK
demo-endpoints OK
demo-replay OK
demo-stop OK
mcp-start OK
mcp-health OK
mcp-endpoints OK
mcp-initialize OK
mcp-stop OK
passed=12 failed=0
```

실행 2와 3의 표준 출력은 줄바꿈까지 바이트 단위로 일치했다. 아래 한 줄이 두 실행의 출력이다.

```json
{"ok":true,"checks":[{"name":"environment","ok":true},{"name":"startup","ok":true},{"name":"demo-start","ok":true},{"name":"demo-health","ok":true},{"name":"demo-endpoints","ok":true},{"name":"demo-replay","ok":true},{"name":"demo-stop","ok":true},{"name":"mcp-start","ok":true},{"name":"mcp-health","ok":true},{"name":"mcp-endpoints","ok":true},{"name":"mcp-initialize","ok":true},{"name":"mcp-stop","ok":true}],"summary":{"passed":12,"failed":0}}
```

도움말은 종료 코드 0으로 다음을 출력했다.

```text
Usage: builder_prep_check.py [--json] [--help]

빌더의 두 표면을 루프백에서 기동하고 배포 준비를 점검한다.

options:
  --help  사용법을 출력한다.
  --json  점검 결과를 JSON으로 출력한다.
```

초기 실행에서는 자식의 소스 검색 경로와 토큰 표 행이 부족해 두 표면이 기동하지 않았다. 검색 경로를 명시하고 기존 합성 토큰 표 생성기를 사용한 뒤 위 결과를 얻었다. 점검 중 토큰 표와 SQLite 및 로그는 임시 디렉터리를 사용한다. 빈 포트를 고른 뒤 다른 프로세스가 먼저 바인드하면 준비 로그 확인에서 실패하며, 그 프로세스에 종료 신호를 보내지 않는다.

소스 데모의 광장 점검은 통과했다. 현재 Dockerfile의 광장 관련 COPY 누락은 배포 준비 문서에 결정 사항으로 기록했다.

## 회귀 시험

- 수용 명령의 새 시험 2개와 기존 도움말 시험 1개가 모두 통과했다.
- 속성 정의 및 설계 참조 검사를 추가한 병렬 실행은 120개가 통과했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`는 97초에 통과했다. 1644개 통과, 1개 건너뜀, 실패와 오류는 각각 0개다.
- 루프백만 열린 사용자·네트워크 이름공간에서 수용 시험 3개, 배포 시험, 하네스 광장 핀과 공식 데모 루트 시험이 통과했다. 같은 이름공간의 전체 게이트는 1571개 통과, 26개 실패, 35개 오류, 13개 건너뜀, 30개 예상 실패로 끝났다. 외부 MCP 관련 기존 시험의 주요 오류는 이름공간에서 루트 경로의 소유권 검증이 실패한 것이다.
- 공식 S1~S3 q94 루트 검사는 `ROOTS 3/3 match`를 출력했다. M1 18단계 샘플 검증은 노드 4개와 연결 14개에서 오류가 0개였다.
- 부모 인터프리터의 사이트 패키지를 끈 실패 확인에서 점검기는 `local-check` 실패를 출력하고 종료 코드 1을 반환했다.
- `gateway/gateway` 제품 코드 변경이 없어 변이 검사가 필요하지 않다. 변이 단계는 실행 범위에서 제외했다.

## 변경 커밋

| SHA | 내용 |
| --- | --- |
| `c1dd72be3e8a4adb6b923999b945687c3b7ef8c5` | 감사 보고서 초안 |
| `07b00bd9862b0776f9ea9796168384c8539fed97` | 로컬 점검기 |
| `42a5a5004fe6a70bdfdc08e9a643bab170fe9c33` | 소스 검색 경로와 합성 토큰 표 |
| `ab8c75788f00005b6372d32b6bf167541ad1822f` | 회귀 시험과 LIVE-P609 정의 |
| `44b5fcb820a856e55c4d77e66a6f2a4c6e63fc54` | 배포 준비 문서 |
| `73e009337959b13466f531384fd2a2c74230a718` | 세 번의 로컬 실행과 수용 시험 기록 |
