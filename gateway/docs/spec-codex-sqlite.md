# Codex 세션 — 메모리 저장소 SQLite 백엔드

작업 디렉터리: `/workspace/kakao-gateway/gateway`.
이 세션은 아래 파일만 만들고 고친다. 커밋·push·배포는 하지 않는다. `deploy/`, `demo-video/`는 건드리지 않는다.

## 쓸 수 있는 파일 (이 목록만)

- `gateway/memory.py`
- `gateway/memory_sqlite.py` (신규, 필요하면)
- `tests/test_memory_sqlite_properties.py` (신규)

`gateway/demo.py`, `gateway/enforce.py`, `gateway/api.py`, `pyproject.toml`은 수정하지 않는다. 기본 `/demo/run` 경로는 지금처럼 인메모리여야 하고, 그 `audit_root`는 바뀌지 않아야 한다.

## 할 일

서명된 청크·상태(ACTIVE/QUARANTINED/REVOKED)·`derived_from` 계보 철회를 SQLite로 저장하는 백엔드를 추가한다. DB는 로컬 파일 또는 메모리 URI(`file:mem?mode=memory&cache=shared` 등)이고, 네트워크 서버는 쓰지 않는다. 표준 라이브러리 `sqlite3`만 사용한다.

같은 시나리오(공식 S1·S2·S3, seed 42)를 인메모리 백엔드와 SQLite 백엔드로 각각 실행했을 때 `verdicts`와 `audit_root`가 같아야 한다. 이 동등성이 테스트의 전부다. 함수 이름에 시나리오와 재현/판정을 드러낸다. 예: `test_sqlite_s1_audit_root_matches_memory`.

SQLite 스키마 라운드트립, 인덱스, 연결 풀, SQL 문자열에 대한 테스트는 작성하지 않는다. 오너 승인 화면은 만들지 않는다.

완료 기준: 새 테스트 통과, 인메모리 `/demo/run`의 기존 `audit_root` 불변.
