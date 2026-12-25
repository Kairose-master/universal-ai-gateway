보안 감사 대상

변경 파일

- `handoff/x402-status-1206.md`
- `handoff/q597-report.md`

감사자가 볼 지점

- 상태표의 구성요소 표는 13행이다. 상태 값은 끝남 12행, 일부 1행이다. 일부는 `web/x402view`이다.
- `web/x402view`는 수취인 `mock-merchant-01` 기록의 재생과 Host 검사, 허용 밖 네트워크의 기동 거부가 시험으로 통과했다. `index.html`의 네트워크 문구는 `mock:test`이다. `base-mainnet` 기록과 수취인 `0x519d13cb124f6c1bf5a88b725009e8d4ba8e9550` 기록은 종료 코드 2이다.
- LIVE-P360, LIVE-P361, LIVE-P362는 `web/x402view/README.md`와 `test_view.py`에 있고 `security/properties.md` 정의 행은 없다. 상태표의 대본 행 속성 ID는 (속성 ID 없음)이다.
- 연결 안 함 표는 실제 Base Sepolia, 지갑 키, 외부 퍼실리테이터 3행이다. 각 행에 외부 입력 종류가 한 줄 있다. 범위 판단 문장은 없다.
- 명령 출력은 9행이다. pytest 묶음은 종료 0이고 진행 줄은 `.......s........................ [100%]`이다. junitxml 집계는 passed 31, skipped 1, failures 0이다. 건너뛴 시험은 `test_x402_p1_header_names_match_the_installed_package`이다. `scripts/ci_scenario_roots.py B3-x402 B3-x402-v1 B3-x402-sepolia`는 세 줄 모두 `감사 루트 일치`이고 종료 0이다. x402view 기동 거부 두 건은 종료 2이다.
- 제품 코드, 시험, `security/properties.md`, `scripts/scenario_roots.json`, M1 18단계 감사 루트, 공식 S1~S3 핀의 변경은 0건이다. 기존 시험 기대값은 바꾸지 않았다.
- 새 시험은 0건이다. 같은 시드로 두 번 돌려 감사 루트를 비교하는 기존 시험은 `test_p904_same_seed_repeats_the_audit_root`이다. v1 변형의 기존 시험 `test_p909_v1_sepolia_same_seed_repeats_the_audit_root`도 같은 방식이다. `scripts/ci_scenario_roots.py`는 런마다 두 번 실행한다.
- `security/properties.md`에 정의 행을 추가하지 않았다. 상태표는 `handoff/`에 있고, 속성 ID 검사는 `gateway/docs`와 `docs`의 md를 읽는다.
- 변이 검사는 필요하지 않다. `gateway/gateway` 변경이 0건이라 `handoff/hr/mutlock2.sh`를 실행하지 않았다. `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `07ce750ff58a013b1134726c1ad4b3c0a2a5db3b`이다. 같은 시점의 `integration/r21`과 `feat/r21-multihost`도 이 커밋이다. `b2f8c56`은 이 커밋의 조상이다. 작업 사본은 `/workspace/kakao-gateway/wt-q597`, 브랜치는 `q597-x402-status-sheet`이다. push하지 않았다. 시크릿 디렉터리는 읽지 않았다.

상태표 커밋은 `adb55159a805f9e51dd8ed047109b761e15edb04`이다. 이 SHA를 보고서에 적는 커밋은 그 다음이다.
