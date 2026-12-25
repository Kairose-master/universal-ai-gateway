# xfail 목록

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `66c7e54a4c80e57707c178f7e061e537c75725c4`이다. `scripts/xfail_inventory.py`가 `gateway/tests`, `mesh/tests`, `web`, `deploy`, `sdk`에 적용된 `pytest.mark.xfail`을 AST로 모았다. `deploy`와 `sdk`는 0건이다.

건수: 47

2026-12-04에 아래 47개 노드를 pytest로 실행했다. 결과는 모두 XFAIL이다. XPASS와 실패는 0건이다. 19단계 공개 감사 행은 `handoff/q827-report.md`가 행위자 `gateway`를 적은 뒤에도 시험 기대값 `assistant-B`에서 실패해 XFAIL로 남았다.

## 현재 목록

건수: 47

| 노드 | 줄 | strict | raises | 사유 |
| --- | --- | --- | --- | --- |
| gateway/tests/test_image_tree_smoke.py::test_live_p599_image_smoke | 53 | true | PlazaImageOmission | 광장 COPY와 재포함 규칙이 빠져 /plaza 요청이 모두 404를 반환한다. |
| gateway/tests/test_judge_qa_ui_additions.py::test_live_p674_chat_accessibility_finding[jump-latest] | 146 | true | AssertionError | 채팅 아래로 이동 버튼의 접근 가능한 이름이 없다. |
| gateway/tests/test_judge_qa_ui_additions.py::test_live_p674_chat_accessibility_finding[first-heading] | 153 | true | AssertionError | 채팅 화면의 첫 제목이 h2다. |
| gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[initialize-observation0] | 106 | true | KnownCompatibilityDefect | 초기화 응답의 서버 버전이 비어 있다. |
| gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[tool_names-observation1] | 111 | true | KnownCompatibilityDefect | 기본 도구 이름에 점이 있다. |
| gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[trailing_slash-observation2] | 116 | true | KnownCompatibilityDefect | 끝 슬래시를 붙인 초기화가 404로 끝난다. |
| gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[options-observation3] | 121 | true | KnownCompatibilityDefect | 브라우저 OPTIONS 선요청에 CORS 허용 응답이 없다. |
| gateway/tests/test_recording_script_v3.py::test_live_p649_syncplaza_publish_input | 174 | true | AssertionError | web/harness/static/harness.js의 syncPlaza는 PlazaGame.update에 실행 상태만 넘긴다. 상태 단계에는 decision과 op가 없어 공용 게시 연출이 0건으로 남는다. 이 파일은 이 브리프에서 고치지 않는다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:11:c572c4657539373565932422432df97fe6352d72] | 160 | true | AssertionError | gateway/docs/reviews/code-review-2.md:11의 c572c4657539373565932422432df97fe6352d72를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/code-review-2.md:11이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:13:e81b7e2] | 160 | true | AssertionError | gateway/docs/reviews/code-review-2.md:13의 e81b7e2를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/code-review-2.md:13이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:13:e81b7e2e] | 160 | true | AssertionError | gateway/docs/reviews/code-review-2.md:13의 e81b7e2e를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/code-review-2.md:13이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:4:e81b7e2e888ec4824e12ce8298618e46862a8021] | 160 | true | AssertionError | gateway/docs/reviews/code-review-2.md:4의 e81b7e2e888ec4824e12ce8298618e46862a8021를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/code-review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:9:e81b7e2e888ec4824e12ce8298618e46862a8021] | 160 | true | AssertionError | gateway/docs/reviews/code-review-2.md:9의 e81b7e2e888ec4824e12ce8298618e46862a8021를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/code-review-2.md:9이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-1.md:14:287e765] | 160 | true | AssertionError | gateway/docs/reviews/review-1.md:14의 287e765를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-1.md:14이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-1.md:3:287e765] | 160 | true | AssertionError | gateway/docs/reviews/review-1.md:3의 287e765를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-1.md:3이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-1.md:8:287e765] | 160 | true | AssertionError | gateway/docs/reviews/review-1.md:8의 287e765를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-1.md:8이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:10:2b0a460] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:10의 2b0a460를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:10이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:0982fb5] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 0982fb5를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:1a5c7db] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 1a5c7db를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:1d666c5] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 1d666c5를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:2260a85] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 2260a85를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:2b0a460] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 2b0a460를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:324c17e] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 324c17e를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:79f17ae] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 79f17ae를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:85c3fd6] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 85c3fd6를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:8809a95] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 8809a95를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:90749e7] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 90749e7를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:a277d50] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 a277d50를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:d4a9a7e] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:4의 d4a9a7e를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:3eb0777] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:5의 3eb0777를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:5이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:7651dff] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:5의 7651dff를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:5이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:8d37a97] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:5의 8d37a97를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:5이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:b1aeaa2] | 160 | true | AssertionError | gateway/docs/reviews/review-2.md:5의 b1aeaa2를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-2.md:5이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:12:c572c46] | 160 | true | AssertionError | gateway/docs/reviews/review-3.md:12의 c572c46를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-3.md:12이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:4:e81b7e2] | 160 | true | AssertionError | gateway/docs/reviews/review-3.md:4의 e81b7e2를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-3.md:4이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:7:e81b7e2] | 160 | true | AssertionError | gateway/docs/reviews/review-3.md:7의 e81b7e2를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-3.md:7이다. |
| gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:8:c572c46] | 160 | true | AssertionError | gateway/docs/reviews/review-3.md:8의 c572c46를 git cat-file -e가 확인하지 못한다. 수정 위치는 gateway/docs/reviews/review-3.md:8이다. |
| mesh/tests/test_harness_fault.py::test_live_p612_advance_private_dead_error | 331 | true | AssertionError | private-B 종료 뒤 POST /plaza/api/advance가 RuntimeError 'M9 4단계 노드 요청 실패'를 handle 밖으로 낸다. |
| mesh/tests/test_harness_fault.py::test_live_p612_advance_shared_dead_error | 342 | true | AssertionError | shared 종료 뒤 POST /plaza/api/advance가 RuntimeError 'M9 10단계 노드 요청 실패'를 handle 밖으로 낸다. |
| mesh/tests/test_harness_fault.py::test_live_p612_confirm_private_dead_error | 353 | true | AssertionError | private-A 종료 뒤 POST /plaza/api/confirm이 RuntimeError 'M9 3단계 노드 요청 실패'를 handle 밖으로 낸다. |
| web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained | 269 | true | AttributeError | 본문이 str이면 handle이 AttributeError를 호출자에게 전달한다. |
| web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained | 286 | true | TypeError | 본문이 None이면 handle이 TypeError를 호출자에게 전달한다. |
| web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16 | 310 | true |  | q750 결함 2: mesh.harness_audit.summary의 nodes 값이 'sha256:' 접두사를 포함한 앞 16자라 harness.js root16의 16진수 16자 규칙에 맞지 않아 화면에 노드 루트가 하나도 보이지 않는다. |
| web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots | 411 | true |  | mesh/harness_audit.summary의 nodes 값이 'sha256:' 접두사를 포함한 앞 16자라 harness.js root16의 16진수 16~64자 규칙을 통과하지 못해 화면에 노드 루트가 보이지 않는다. q749 보고서 결함 2 |
| web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys | 327 | true | KnownProfileKeyExposure | 2·5·8단계의 label과 summary_ko에 공용 프로필 키가 포함된다. |
| web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts | 116 | true | AssertionError | RunStore 공개 조회는 단계의 AI 시도 횟수를 내보내지 않는다 |
| web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor | 151 | true |  | 19단계 공개 감사 행은 철회 요청자의 비서 대신 gateway를 기록한다 |

## 결함 묶음

| 건수 | 묶음 | 실행 | 보고서 | 결함 |
| --- | --- | --- | --- | --- |
| 29 | 심사 문서 머리말 SHA | XFAIL | `gateway/tests/test_reviews_dir_format.py` 31행 주석의 q385. `handoff/q385-report.md`는 이 브랜치에 없다. | `git cat-file -e`가 머리말 SHA를 확인하지 못한다. |
| 4 | MCP 호환 | XFAIL | `handoff/q770-report.md` | 서버 버전이 비어 있다. 기본 도구 이름에 점이 있다. 끝 슬래시 초기화가 404다. OPTIONS 선요청에 CORS 허용 응답이 없다. |
| 3 | 노드 종료 뒤 하네스 오류 | XFAIL | `handoff/q765-report.md` | advance와 confirm이 RuntimeError를 handle 밖으로 낸다. |
| 2 | 채팅 접근성 | XFAIL | `handoff/q825-report.md` 발견 사항 1·2, `handoff/q827-report.md`, `handoff/q828-report.md` | `#jump-latest`의 접근 가능한 이름이 없고 첫 제목이 h2다. |
| 2 | 비정상 본문 | XFAIL | `handoff/q756-report.md` 결함 1·2 | 본문 str은 AttributeError, 본문 None은 TypeError다. |
| 2 | 노드 루트 요약 형식 | XFAIL | `handoff/q749-report.md` 결함 2, `handoff/q750-report.md` 결함 2 | `sha256:` 접두사를 포함한 앞 16자라 화면의 16진수 규칙에 맞지 않는다. |
| 1 | 이미지 트리 광장 COPY | XFAIL | `handoff/q751-report.md` | 광장 COPY와 재포함 규칙이 빠져 /plaza 요청이 404다. |
| 1 | 공용 게시 연출 | XFAIL | `handoff/q802-report.md`, `handoff/q819-report.md` | syncPlaza가 실행 상태만 넘겨 공용 게시 연출이 0건이다. |
| 1 | 단계 문구의 프로필 키 | XFAIL | `handoff/q810-report.md`, `handoff/q823-report.md` | 2·5·8단계 label과 summary_ko에 공용 프로필 키가 있다. |
| 1 | 19단계 공개 행위자 | XFAIL | `handoff/q815-report.md`, `handoff/q817-report.md`, `handoff/q823-report.md`, `handoff/q827-report.md` | 공개 감사 행의 행위자가 gateway로 기록된다. 시험 기대값은 assistant-B다. |
| 1 | 공개 시도 횟수 | XFAIL | `handoff/q829-report.md` | RunStore 공개 조회에 단계의 AI 시도 횟수가 없다. |

## 항목별 연결

| 노드 | 실행 | 보고서 | 결함 |
| --- | --- | --- | --- |
| `gateway/tests/test_image_tree_smoke.py::test_live_p599_image_smoke` | XFAIL | handoff/q751-report.md | 광장 COPY와 ignore 재포함에 광장 모듈이 없어 /plaza 요청이 404다. |
| `gateway/tests/test_judge_qa_ui_additions.py::test_live_p674_chat_accessibility_finding[jump-latest]` | XFAIL | handoff/q825-report.md 발견 사항 1, handoff/q827-report.md, handoff/q828-report.md | 채팅 #jump-latest 버튼의 접근 가능한 이름이 없다. |
| `gateway/tests/test_judge_qa_ui_additions.py::test_live_p674_chat_accessibility_finding[first-heading]` | XFAIL | handoff/q825-report.md 발견 사항 2, handoff/q827-report.md, handoff/q828-report.md | 채팅 화면의 첫 제목이 h2다. |
| `gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[initialize-observation0]` | XFAIL | handoff/q770-report.md | 초기화 응답의 serverInfo.version이 빈 문자열이다. |
| `gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[tool_names-observation1]` | XFAIL | handoff/q770-report.md | 기본 도구 이름 13개에 점이 있다. |
| `gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[trailing_slash-observation2]` | XFAIL | handoff/q770-report.md | 끝 슬래시 /mcp/ 초기화가 404로 끝난다. |
| `gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects[options-observation3]` | XFAIL | handoff/q770-report.md | 브라우저 OPTIONS 선요청이 401이고 CORS 허용 헤더가 없다. |
| `gateway/tests/test_recording_script_v3.py::test_live_p649_syncplaza_publish_input` | XFAIL | handoff/q802-report.md, handoff/q819-report.md | syncPlaza가 PlazaGame.update에 실행 상태만 넘겨 공용 게시 연출이 0건이다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:11:c572c4657539373565932422432df97fe6352d72]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:13:e81b7e2]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:13:e81b7e2e]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:4:e81b7e2e888ec4824e12ce8298618e46862a8021]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/code-review-2.md:9:e81b7e2e888ec4824e12ce8298618e46862a8021]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-1.md:14:287e765]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-1.md:3:287e765]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-1.md:8:287e765]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:10:2b0a460]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:0982fb5]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:1a5c7db]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:1d666c5]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:2260a85]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:2b0a460]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:324c17e]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:79f17ae]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:85c3fd6]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:8809a95]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:90749e7]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:a277d50]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:4:d4a9a7e]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:3eb0777]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:7651dff]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:8d37a97]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-2.md:5:b1aeaa2]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:12:c572c46]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:4:e81b7e2]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:7:e81b7e2]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves[gateway/docs/reviews/review-3.md:8:c572c46]` | XFAIL | gateway/tests/test_reviews_dir_format.py 31행 주석의 q385. handoff/q385-report.md는 이 브랜치에 없다. | 머리말 SHA를 git cat-file -e가 확인하지 못한다. |
| `mesh/tests/test_harness_fault.py::test_live_p612_advance_private_dead_error` | XFAIL | handoff/q765-report.md | private-B 종료 뒤 advance가 RuntimeError M9 4단계 노드 요청 실패를 handle 밖으로 낸다. |
| `mesh/tests/test_harness_fault.py::test_live_p612_advance_shared_dead_error` | XFAIL | handoff/q765-report.md | shared 종료 뒤 advance가 RuntimeError M9 10단계 노드 요청 실패를 handle 밖으로 낸다. |
| `mesh/tests/test_harness_fault.py::test_live_p612_confirm_private_dead_error` | XFAIL | handoff/q765-report.md | private-A 종료 뒤 confirm이 RuntimeError M9 3단계 노드 요청 실패를 handle 밖으로 낸다. |
| `web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained` | XFAIL | handoff/q756-report.md 결함 1 | 본문 str에서 handle이 AttributeError를 호출자에게 전달한다. |
| `web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained` | XFAIL | handoff/q756-report.md 결함 2 | 본문 None에서 handle이 TypeError를 호출자에게 전달한다. |
| `web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16` | XFAIL | handoff/q750-report.md 결함 2, handoff/q788-report.md, handoff/q812-report.md, handoff/q817-report.md, handoff/q823-report.md | 감사 요약 nodes가 sha256: 접두사를 포함한 앞 16자라 화면의 16진수 규칙에 맞지 않는다. |
| `web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots` | XFAIL | handoff/q749-report.md 결함 2, handoff/q812-report.md, handoff/q817-report.md, handoff/q823-report.md | 안내가 가리키는 노드 루트 요약이 16진수 16자 이상 규칙을 통과하지 못한다. |
| `web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys` | XFAIL | handoff/q810-report.md, handoff/q823-report.md | 2·5·8단계 label과 summary_ko에 공용 프로필 키가 포함된다. |
| `web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts` | XFAIL | handoff/q829-report.md | RunStore 공개 조회는 단계의 AI 시도 횟수를 내보내지 않는다. |
| `web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor` | XFAIL | handoff/q815-report.md, handoff/q817-report.md, handoff/q823-report.md, handoff/q827-report.md | 19단계 공개 감사 행의 행위자가 gateway로 기록된다. 시험 기대값은 assistant-B다. |

## 적용되지 않은 호출

`mesh/tests/test_harness_integration.py`의 `strict_xfail`은 109행에서 `pytest.xfail(reason)`을 호출한다. 이 함수를 부르는 시험이 없고 `strict` 키워드가 없다. 적용 목록 47건에는 들어가지 않는다. LIVE-P680 시험은 이 호출의 사유가 비어 있지 않음을 확인한다.

## 목록에서 빠진 과거 표시

`handoff/q749-report.md` 결함 1의 `test_live_p597_done_points_to_passing_chain`과 `handoff/q750-report.md` 결함 1의 `test_live_p598_full_run_chain_ok`에는 현재 `pytest.mark.xfail` 데코레이터가 없다.

## 실행 명령

해석기는 `/home/box/gate-venv-t/bin/python`이다. 작업 디렉터리는 이 브랜치 작업 사본이다. 병렬 옵션은 쓰지 않았다. 각 명령의 종료 코드는 0이고 short test summary의 해당 행은 XFAIL이다.

머리말 SHA 29건, 채팅 접근성 2건, 공용 게시 연출 1건:

```
python -m pytest -q -rxX --tb=line \
  gateway/tests/test_reviews_dir_format.py::test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves \
  gateway/tests/test_judge_qa_ui_additions.py::test_live_p674_chat_accessibility_finding \
  gateway/tests/test_recording_script_v3.py::test_live_p649_syncplaza_publish_input
```

비정상 본문 2건:

```
python -m pytest -q -rxX --tb=line \
  web/harness/tests/test_api_robust.py::test_live_p604_str_body_contained \
  web/harness/tests/test_api_robust.py::test_live_p604_none_body_contained
```

노드 루트, 안내 루트, 프로필 키, 19단계 행위자는 노드마다 한 프로세스다.

```
python -m pytest -q -rxX --tb=line web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16
python -m pytest -q -rxX --tb=line web/harness/tests/test_guide.py::test_live_p597_done_points_to_visible_roots
python -m pytest -q -rxX --tb=line web/harness/tests/test_plaza_api_contract.py::test_live_p657_step_text_excludes_profile_keys
python -m pytest -q -rxX --tb=line web/harness/tests/test_plaza_game_polish.py::test_live_p650_step_19_public_actor
```

공개 시도 횟수, 노드 종료 3건, MCP 4건, 이미지 트리 1건도 한 프로세스씩이다.

```
python -m pytest -q -rxX --tb=line web/harness/tests/test_plaza_game_live_bubbles.py::test_live_p676_public_attempts
python -m pytest -q -rxX --tb=line \
  mesh/tests/test_harness_fault.py::test_live_p612_advance_private_dead_error \
  mesh/tests/test_harness_fault.py::test_live_p612_advance_shared_dead_error \
  mesh/tests/test_harness_fault.py::test_live_p612_confirm_private_dead_error
python -m pytest -q -rxX --tb=line gateway/tests/test_mcp_conformance_check.py::test_known_compatibility_defects
python -m pytest -q -rxX --tb=line gateway/tests/test_image_tree_smoke.py::test_live_p599_image_smoke
```

관측된 소요는 비정상 본문 0.61초, 감사 노드 루트 3.64초, 안내 루트 3.54초, 프로필 키 1.12초, 19단계 행위자 3.64초, 공개 시도 횟수 1.95초, 노드 종료 3건 5.33초다. 나머지 명령은 종료 코드와 XFAIL 행으로 기록했다.
