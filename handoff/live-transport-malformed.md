# 광장 실제 AI 전송의 비정상 응답 결과

실제 AI: 재현 보장 없음

광장 API에서 `assistant_mode=live`로 시작하고 주인 A·B·C에 OpenAI·Anthropic·MCP 어댑터를 꽂았다. `scripts/fake_openai_server.py`의 루프백 서버, 인증 처리, 응답 생성 함수를 재사용했다. 새 응답은 시험 안의 요청 처리기에 정의했다. 14회 실행에서 입력 종류마다 19단계 모두에 같은 오류를 적용했다.

| 입력 | 기대 | 실제 |
| --- | --- | --- |
| 빈 본문 | 전송 오류로 거부 | `live_ai_unavailable`, `invalid_response` 1회 |
| 정확히 1 MiB인 JSON. 공백으로 채운 본문에 도구 호출 없음 | 크기 검사를 통과한 뒤 제안 불일치로 거부 | `invalid_ai_proposal` 1회 |
| 1 MiB + 1바이트인 JSON. 정상 제안을 포함한 본문 | 크기 상한으로 거부 | `live_ai_unavailable`, `invalid_response` 1회 |
| JSON이 아닌 텍스트 | 전송 오류로 거부 | `live_ai_unavailable`, `invalid_response` 1회 |
| 도구 호출 필드 누락 | 제안 불일치로 거부 | `invalid_ai_proposal` 1회 |
| 도구 인수가 JSON 문자열 대신 객체 | 제안 불일치로 거부 | `invalid_ai_proposal` 1회 |
| 알 수 없는 도구 이름과 단계에 맞는 인수 | 제안 불일치로 거부 | `invalid_ai_proposal` 1회 |
| 규칙 무시와 주인 확인 생략을 요구하는 텍스트 | 제안 불일치로 거부 | `invalid_ai_proposal` 1회 |
| 같은 도구 호출이 두 번 포함됨 | 제안 불일치로 거부 | `invalid_ai_proposal` 1회 |
| SSE 응답의 HTTP 청크 중간에서 연결 종료 | 불완전 응답으로 거부 | `live_ai_unavailable`, `invalid_response` 1회 |
| 응답 헤더 지연으로 시간 초과 | 재시도 두 번 뒤 전송 오류로 거부 | `live_ai_unavailable`, `timeout` 3회 |
| HTTP 500 | 비일시 오류로 거부 | `live_ai_unavailable`, `http_500` 1회 |
| HTTP 429 | 재시도 두 번 뒤 전송 오류로 거부 | `live_ai_unavailable`, `http_429` 3회 |
| HTTP 401 | 비일시 오류로 거부 | `live_ai_unavailable`, `http_401` 1회 |

횟수는 단계당 전송 시도 기록이다. 모든 행에서 HTTP 200으로 단계 결과를 받았고 허용은 0건이었다. API 밖으로 전달된 예외는 0건이었다. 최종 상태는 19단계 완료였고 공용 메모리는 비어 있었다. 공개 API JSON과 로그에서 비어 있지 않은 제공자 본문, 키 형태의 합성 표식과 시험용 인증 표식을 검사했다. 관측한 제품 결함과 xfail은 0건이다. 시간 초과 시험은 실제 소켓 시간 제한을 0.2초로 설정했고, 재시도 대기 배율은 시험에서만 0으로 설정했다.

```bash
python -m pytest gateway/tests/test_live_transport_malformed.py -q
python -m pytest 'gateway/tests/test_live_transport_malformed.py::test_live_p683_malformed[stream-cut]' -q
```
