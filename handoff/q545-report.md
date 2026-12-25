보안 감사 대상

변경 파일

- `handoff/memory-split/x402-demo-script.md`
- `handoff/q545-report.md`

감사자가 볼 지점

- 대본 표는 8행이다. 열은 순서, 장면, 명령, 화면에 보일 문자, 읽을 문장, 루트 접두사다.
- 5행과 7행의 읽을 문장에 모의 결제, 테스트넷 이름만 사용, 실제 Base Sepolia 지갑 키와 외부 퍼실리테이터는 연결하지 않았다는 문장이 있다.
- 저장소 루트에서 시드 42로 읽은 v2 루트 접두사는 `ef43fa5b`이고 전체 값은 `sha256:ef43fa5b12df6e89668b670502e90c74ea7c82292c5b1ba3457402a24978e7d0`이다. `scripts/scenario_roots.json`의 B3, B3-x402와 같다. 모의 KRW도 같은 값이다.
- v1 `--x402-network eip155:84532`의 루트 접두사는 `9bafb381`이고 전체 값은 `sha256:9bafb38144f0007fc9952b26d745915e4ac0d2e98815c8b7137afb2488b72858`이다. B3-x402-v1, B3-x402-sepolia와 같다. 수취인은 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550`이다.
- v2 `--json`과 HTTP 로그 실행의 JSON을 `cmp`로 비교했고 바이트가 같다. 같은 시드 두 번의 감사 루트가 같다.
- 화면 서버 PID `1524758`의 `GET /`는 `HTTP/1.0 200`, 본문 1857바이트다. 확인 뒤 그 PID만 종료했다. 종료 뒤 `kill -0`은 실패했다. v1 결과로 같은 서버를 실행하면 종료 코드 2이고 HTTP 응답은 없다.
- 코드, 시험, `scripts/scenario_roots.json`, M1 18단계 감사 루트, 공식 S1~S3 핀은 그대로다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `09068e308e6a749feb67c44861b6fcb45cd580e0`이다. 같은 시점의 `integration/r21`(`wt-int21`)도 이 커밋이다. 작업 사본은 `/workspace/kakao-gateway/wt-q545`, 브랜치는 `q545-x402-demo-script`이다. push하지 않았다.

명령은 저장소 루트에서 한 번 실행했다. 2행 로그의 판매 서버 포트는 그 실행에서 `42989`였고 대본에는 고정값으로 적지 않았다. 시크릿 디렉터리는 읽지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 재현 확인은 위 v2 JSON 두 파일이다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. `gateway/gateway` 제품 코드 변경이 없다. 변이 검사는 필요하지 않아 `handoff/hr/mutlock2.sh`를 실행하지 않았다. 코드와 시험 변경이 없어 `pytest`와 `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

대본 커밋은 `5f06a3940e41a1af79a61c86bb3b75b86d578f03`이다.
