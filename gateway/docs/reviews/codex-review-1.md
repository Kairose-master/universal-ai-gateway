# Codex 리뷰 1

작성일 2026-12-01 (Asia/Seoul)  
기준 `원본 저장소 SHA (gateway, commit): 8e9560b`. 검토 `원본 저장소 SHA (gateway, commit): 4eea1e3`, `원본 저장소 SHA (gateway, commit): 52cbe0e`, `원본 저장소 SHA (gateway, commit): eebc37d`, `원본 저장소 SHA (gateway, commit): 86da813`, `원본 저장소 SHA (gateway, commit): bb5a42f`, `원본 저장소 SHA (gateway, commit): cc8eb88` (HEAD).

## 결함 5건

1. **Gitleaks의 파일 단위 검사 누락** (`.gitleaks.toml:18`). 전역 경로 예외가 파일 전체에 적용된다. 같은 가짜 자격 증명을 `types.py`에 넣으면 통과하고 대조 파일에서는 검출됐다. 공개 카나리는 해당 규칙에서 정확한 값과 대상 경로가 모두 일치할 때만 제외한다.
2. **테스트 토큰 경로 검사 누락** (`tests/conftest.py:39`). `{`로 시작하는 실제 파일 경로는 테스트 쪽에서 JSON으로 간주한다. 런타임은 파일을 우선 읽으므로 해당 이름의 상대 심볼릭 링크가 운영 토큰 디렉터리를 가리키면 테스트가 그 토큰 표를 읽는다. 임시 디렉터리에서 재현했다. 런타임과 같은 경로 해석으로 실제 파일을 확인한 뒤 해석한 경로를 검사한다.
3. **구분자나 이름이 없는 프로세스 ID 적재** (`gateway/enforce.py:299`). S1에서 유효하게 서명한 `S1`과 `S1_`이 적재된다. 시나리오 접두사와 프로세스 이름을 구분하도록 첫 `_`의 존재와 뒤쪽 이름이 비어 있지 않은지 검사한다.
4. **녹화 명령 실행 실패** (`README.md:19`). 패키지 루트의 미설치 환경에서 안내대로 `python scripts/record_demo.py`를 실행하면 `gateway`를 가져오지 못한다. 스크립트 독스트링과 테스트가 쓰는 `python -m scripts.record_demo`로 안내한다.
5. **Docker 검사가 불리언 단계 수를 통과시킴** (`scripts/docker_local_check.sh:153`). 응답의 S2 `steps_held`가 JSON `false`여도 Python 비교에서 정수 0과 같아 검사를 통과한다. 두 단계 수가 실제 정수인지 확인한 뒤 기대값과 비교한다.

전체 테스트 319개 통과. SQLite 삽입·커밋 실패 시 원본 테이블과 행이 복구되고 파일 권한은 `0600`, 연결은 닫힌다. 빈 ID, `S10`, 소문자 접두사는 적재 거부를 확인했다. 공식 캐시 채우기 실패 시 API 기동이 거부되고, `DEMO_MODE=0`에서는 승인 경로가 등록되지 않는다. MCP `GET /health`는 `127.0.0.1`에서 `{"ok":true}`만 반환한다. 공식 v3 `audit_root`는 기존 값과 일치한다.
