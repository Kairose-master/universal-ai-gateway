# r23-w5 게이트 실패 정리

기준 커밋은 `5af6c08d`이고 gateway 트리는 `2ede608b`다.

## 작업 범위

- 이미지 빌드 점검을 잠금 파일, Python 3.13, 이미지 파일 목록에 맞춘다.
- MCP 스모크와 적합성 점검에서 공식 도구 13개의 계약을 유지한다.
- 런북의 주소 인용을 맞추고 `pinned_env.sh`의 도움말 종료 코드를 고친다.
- 대상 시험, gateway 전체 시험, 관련 배포·메시·웹·SDK 시험 결과를 기록한다.

## 변경과 커밋

| 커밋 | 파일 | 변경 |
| --- | --- | --- |
| `aea704d4` | `handoff/r23-w5-gate-report.md` | 보고서 초안 |
| `980733df` | `scripts/builder_git_build_check.py` | Dockerfile의 COPY 배치를 임시 트리에 재현했다. 버전 핀과 SHA-256 해시 형식을 검사하고 읽기 전용 트리에서 서버를 기동했다. |
| `f148a21b` | `scripts/builder_mcp_smoke.py`, `deploy/local_support.py` | 로컬 서버용 합성 토큰 표를 별도 프로세스에서 생성했다. 도구 이름, 중복 여부와 목록 크기를 확인했다. |
| `b71e55fe` | `scripts/mcp_conformance_check.py` | 로컬 서버에서 `BUILDER_MESH_MESSAGING=0`을 설정하고 공식 도구 13개의 이름과 설명을 검사했다. |
| `982f596a` | `docs/builder-endpoint-runbook.md` | 79행의 MCP 루프백 주소 인용을 맞췄다. |
| `a47f670d` | `scripts/pinned_env.sh` | `--help`와 `-h`의 종료 코드를 0으로 처리했다. |

## 검증

`/tmp/r23-gatevenv/bin/python`의 Python 3.13.5로 실행했다. 시험의 네트워크는 루프백 인터페이스만 켠 별도 네임스페이스에 두었다.

- 빌더 Git 이미지 점검은 10개 모두 통과했다. MCP 스모크의 기본 모드와 별칭 모드에서 각각 공식 도구 13개, 메시징 도구 3개, 전체 16개를 확인했다.
- `pinned_env.sh`는 `--help`와 `-h`에서 0, 인자 없는 실행에서 2를 반환했다.
- 지정 시험 파일 5개는 14건 통과, 4건 예상 실패, 1건 실패였다. 도움말 통합 시험에서 `deploy/session_isolation.py`만 사용법 출력 검사를 통과하지 못했다.
- `gateway/tests` 전체를 `-n 2`로 실행했다. 1,891건 통과, 41건 건너뜀, 39건 예상 실패, 32건 실패, 32건 오류였다. 첫 실행의 사용자 네임스페이스에서 홈 디렉터리가 `/root`로 해석되는 등 실행 환경 차이가 있었다.
- gateway 실패·오류 64건을 실제 워크트리 사용자와 기존 도구 경로로 재실행했다. 60건이 통과했다. 남은 4건 중 LIVE-P743은 홈 디렉터리와 저장소 모듈 경로를 설정한 별도 실행에서 1건 통과했다.
- `deploy/tests`는 167건 통과했다. `mesh/tests`는 195건 통과, 4건 예상 실패였다.
- `sdk`는 183건 통과했다. `web/tests`는 LIVE-P492 한 건을 실행하던 중 69.55초에 인터럽트로 종료했다. 완료된 시험은 0건이었다.

## 남은 문제

- LIVE-P504 도움말 통합 시험에서 `deploy/session_isolation.py`가 사용법을 출력하지 않는다. 담당 작업자가 처리한다.
- LIVE-P682 두 건은 새 보고서가 `handoff/index.md`에 없어 실패한다. 색인 파일은 허용 변경 범위에 포함되지 않아 그대로 두었다.
- LIVE-P492 시험은 `uvicorn.run`을 대체한다. 빌더 진입점은 `uvicorn.Server.run()`으로 로컬 서버를 실행해 시험이 종료되지 않았다. 관련 진입점은 담당 파일에 있다.

gateway 트리 해시는 `2ede608b`다. `origin/main`과 비교한 gateway 변경과 회귀 JSON 작업 사본 변경은 없었다.
