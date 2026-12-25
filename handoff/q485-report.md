# q485 12월 10일 녹화 순서표 작업 보고서

기준은 `integration/r21`의 `836d72a668ce359df4e3e73101d8a0460459baab`다. `70d0f1e`가 조상이며 q470 공용 항목 보호, q471 `mesh/mcp_adapter.py`, q474와 q476~q482 통합 기록이 있다. 작업 사본은 `/workspace/kakao-gateway/wt-q485`이고 브랜치는 `q485-video-script-scenes`다. 원격에는 전송하지 않았다.

[녹화 순서표](memory-split/recording-order-r22.md)에 M1 18단계, A1 실비서, A2 양쪽 서명, A4 덮어쓰기 거절, B4 돌봄 일정, B3와 x402, 감사 루트 대조를 담았다. A2와 B4 실행 판정은 기준에 포함된 q489와 q491 보고서를 사용했다. B4는 10단계이며 B2 보고서는 13단계까지 기록한다. 355초는 편집 예상치다. 부록으로 55초를 옮기면 본편은 300초다. x402는 `mock:test`이므로 화면에 ‘모의’를 표시한다. 저장 기록이 나오는 화면에는 ‘실행 기록 재생’을 표시한다.

## 확인 결과

| 확인 | 결과 |
|---|---|
| M1 시드 42, 실행 ID `m1`로 재현 후 기준 픽스처 대조 | 노드 감사 루트 4개 일치, 교차 연결 14건, 검증 오류 0건. |
| A2, A4, B4 명령 실행 | 생성한 상태 JSON 3개가 각 지도 픽스처와 바이트 단위로 일치했다. |
| B3 모의 KRW와 x402 실행 | 판매 서버의 `402 Payment Required` 상태 줄을 확인했다. x402 최종 HTTP 200과 두 실행의 감사 루트 일치를 확인했다. |
| `pytest mesh/tests/test_conductor.py gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 통과했다. |
| `scripts/ci_gate.sh --only pytest,roots` | 1471건 통과, 1건 건너뜀. 공식 S1~S3 핀 3개 일치. 로그는 `/tmp/q485-ci.2VF7QV`에 있다. |

리허설 명령 출력은 `/tmp/q485-scenes.6PsPn7`에 저장했다. A1의 두 컴퓨터 실제 촬영과 영상 길이 실측은 진행하지 않았다. 기존 시험의 기대값과 감사 핀은 그대로다. 제품 코드 변경이 없어 변이 검사는 필요하지 않다. 새 시험과 속성 ID는 추가하지 않았다.

순서표 커밋은 `4c252c53c320283b028002445f32da5b3985a99f`다. 순서표와 작업 보고서는 각각 별도 커밋에 담았다.
