보안 감사 대상

- 변경 파일은 `handoff/doc-commands-audit.md`, `handoff/q631-report.md`, `docs/README.md`, `docs/builder.md`, `mesh/README.md`, `web/chat/README.md`, `web/mesh/README.md`다.
- 감사자는 [명령 감사표](doc-commands-audit.md)의 실행 불가 사유, 원문 대비 결과, 문서 수정 줄을 확인한다. 표에 기준 커밋의 펜스 55개를 한 행씩 기록했다. 셸 블록 33개의 명령 82개 중 73개를 실행했다. 9개는 패키지 인덱스, Docker, 또는 OmniRoute 자격 증명과 상류 서비스가 필요해 실행 불가로 기록했다. 실서비스 모델 명령은 셸에서 모델 미설정 처리까지 확인했다.
- 작업 시작 시점의 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 둘 다 `6f5673869daf7a0b9786d98f471bdb377bcbace1`이었다. 감사표와 최종 문서 변경을 담은 커밋은 `6a9c9369db2aabeeb7e5722d3d9610ea24c98a13`이다. 동결일은 2026-12-09다.
- `docs/README.md` 65–72행의 S1 판정 구조, `docs/builder.md` 46·49·56·69행의 PATH 전달, `mesh/README.md` 10–16·19행의 Python 선택과 병렬 시험, `web/chat/README.md` 57·60행의 모델 환경변수, `web/mesh/README.md` 3·19행의 서버 기동 전제를 수정했다.
- 지정 시험 파일 네 개는 130건 통과했다. `scripts/ci_gate.sh --only pytest`는 1,513건 통과, 1건 건너뜀, 0건 실패였다. 원문의 직렬 mesh 시험은 60초 제한에 걸렸고, 수정한 4워커 명령은 48.64초에 99건을 통과했다.
- M1 18단계는 로컬 HTTP 실행과 루프백 HTTPS 멀티호스트 역할의 노드별 감사 루트가 픽스처와 일치했다. M1 및 공식 S1~S3 핀 보호 시험도 통과했다. HTTPS 검증에는 실행별 CA를 썼으며 MagicDNS와 원격 통신에는 접근하지 않았다.
- 제품 코드 변경이 없어 변이 검사는 불필요하다. (속성 ID 없음)
- 변경은 `q631-doc-commands-audit`에 커밋했으며 원격으로 전송하지 않았다.
