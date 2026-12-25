보안 감사 대상

- `web/mesh/server.py`에서 IPv6 루프백에 바인드하고 `MESH_MAP_ALLOWED_HOSTS`가 없을 때만 기본 목록에 `[::1]`을 추가한다. 환경 변수가 있으면 기존 공용 파서가 그 목록을 처리한다. Host 검사 실패 응답에 공용 `INVALID_HOST_BODY` 바이트를 사용한다.
- `web/mesh/tests/test_host_check.py`에서 IPv6 바인드 시 `[::1]`의 포트 유무와 목록 밖 Host를 검사한다. 환경 변수 우선순위, IPv4 바인드 시 `[::1]` 거부, 400 응답 본문도 확인한다. IPv6 루프백에 바인드할 수 없는 환경은 IPv6 시험을 건너뛴다.
- `web/mesh/README.md`에 `--host ::1`의 기본 허용 동작을 한 줄로 적었다.

## 검증

- 기준은 r22 묶음 2가 반영된 `integration/r21`의 `716bcf8`이다.
- 지도·채팅 시험 112개가 통과했다. IPv6 시험을 실행했다.
- 변경 범위는 지도 서버와 해당 시험·문서다. `gateway/gateway` 제품 코드 변경이 없어 변이 검사가 필요하지 않다.
- `scripts/ci_gate.sh --only pytest`에서 1464개가 통과했고 1개를 건너뛰었다.

## 커밋

- 변경 커밋 SHA는 `4a3431c61f3f0613d1e6a6de2fcb024ae0eb798c`다.
