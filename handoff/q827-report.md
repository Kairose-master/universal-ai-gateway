보안 감사 대상

| 변경 파일 | 감사 지점 |
| --- | --- |
| `handoff/judge-qa-ui-additions.md` | 예상 질문 19개, 30초 답변, 소스와 실행 명령을 담았다. 실제 AI에는 재현 보장이 없고, 제공자 키는 환경 변수 이름으로 읽으며, 도구 제안 검사를 통과한 요청은 기존 게이트웨이 판정을 받는다. |
| `gateway/tests/test_judge_qa_ui_additions.py` | 질문 수, 답 길이, 인용 경로와 키 형태를 검사한다. 시드 42 자동 실행 두 회의 노드별 감사 루트를 비교한다. 채팅 접근성 실패 두 줄에는 각각 사유가 있는 엄격한 `xfail`을 쓴다. |
| `security/properties.md` | LIVE-P674 정의와 시험 노드를 연결한다. |
| `handoff/q827-report.md` | 시작점, 검증 명령과 결과, 재현 가능한 결함을 기록한다. |

## 기준과 커밋

작업 시작점은 `integration/r21`의 `c9193776cdd54fa5c064ff20e6fe76982ca6dd35`다. `f10a873`은 그 커밋의 조상이다. 작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 출력은 `6087928fabdaa2310eb5e28f18f1e5e2c08e635e`였다. 재개 때 같은 명령의 출력은 `cf42352905677055b44f25bbf110544fb8d7f45c`였다. 브랜치 `q827-judge-qa-ui-additions`에서 기존 시작점과 작업 사본을 이어 썼다. 동결일은 2026-12-09다.

| 변경 | SHA |
| --- | --- |
| 보고서 초안 | `bf70d1e42847f82c10cb3023c699d7483f16d163` |
| 질의 표 | `752720531bedbf6e3812355acd3a03162e30783a` |
| 속성과 시험 | `1e77b9f95b7ffc97c433af5aff8041cf59e1cbd2` |
| 채팅 접근성 실패 표시 | `75a35bc4555ab11a92294362872e5476293cd924` |
| 시연 재현 명령 | `2c452dc6c704f5191dcef1e38ccf93857cd72861` |
| 재시도 대기 배율 명시 | `fbcf773e986a9cbde4094d6c4b471ed67dbb9fe5` |

보고서 본문 커밋은 `ab5b12527ef75e04e3b7f4cb0ebacd4e6b1fb6f4`다.

## 검증

- `python -m pytest gateway/tests/test_judge_qa_ui_additions.py -q`는 5개 통과, 2개 예상 실패, 종료 코드 0이다. 인터프리터는 `/home/box/gate-venv-t/bin/python`이다.
- 문서 속성 정의·설계 참조 검사와 기존 M1 18단계 재현 시험을 새 시험과 함께 `-q -n 4 -o addopts=''`로 실행했다. 123개 통과, 2개 예상 실패다.
- `PYTHONPATH="$PWD/gateway:$PWD" python scripts/ci_audit_roots.py`는 공식 S1~S3 q94 핀 3개가 일치했다.
- M1 CLI의 시드 42 실행은 18단계와 체인 검증 성공을 기록했다. JSON SHA-256은 `a5b0a1c34251083961369640eb4e9f37ce4fbc78d77d20bcb9caf91abe84fd94`로 q801 기록과 일치했다.
- 기존 루프백 빌더 종단 간 시험, 하네스 UI, 광장 감사, SDK 연결 시험은 36개 통과했다.
- 시드 42 광장 CLI 두 회의 JSON이 13,878바이트로 일치했다. 감사 검증은 성공했고 교차 연결 17개, 감사 55행이었다. 15·17·18·19단계는 HTTP 403이며 사유는 각각 `missing_owner_signature`, `no_write_down`, `no_write_down`, `not_owner`다. 19단계 공개 감사 행의 actor는 `gateway`, op는 `shared.commit`, hash8은 `a7541534`다.
- 실제 `RunStore`와 `handle`에서 3단계의 다른 주인 확인을 거부하고 같은 단계에서 대기했다. 공용 메모리는 4건이었고 공용 메모리와 단계 기록에서 개인 원문을 찾은 횟수는 각각 0이었다. 실제 빌더의 `/plaza/`와 `/plaza/api/state`는 demo에서 각각 200, mcp에서 각각 404였다.
- 실제 AI 환경 변수를 해제한 뒤 실행 생성 API의 409와 CLI 종료 코드 3을 확인했다. 제공자 호출 결과는 `plaza-live-ai-smoke-1204.md`의 기록을 인용했다.
- 아바타 연출은 20개이며 같은 입력으로 렌더링 명령을 다시 만들면 JSON이 같다. 19단계의 발신과 거부 표시 대상은 모두 주인 B였다. 광장 영상 길이는 18.7초였다.
- 하네스는 대비 40건을 포함한 총 50건 통과, 메시 지도는 27건 통과, 채팅은 72건 통과와 2건 실패였다.
- 전체 `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_JOBS=4 bash scripts/ci_gate.sh --only pytest`는 1,833개 통과, 1개 건너뜀, 38개 예상 실패로 통과했다. 첫 실행 중 인용 경로 검사가 코드 블록의 임시 파일을 인용으로 읽었다. 인라인 백틱을 같은 줄로 제한한 뒤 전체 검사를 다시 실행했다. 최종 로그는 `/tmp/q827-gate-final.qlo9B8/pytest.log`에 있다.

## 결함 재현

```bash
cd /workspace/kakao-gateway/wt-q827
/home/box/gate-venv-t/bin/python scripts/ui_a11y_check.py --screen chat
```

종료 코드 1이다. `web/chat/static/index.html:78`의 `#jump-latest`는 접근 가능한 이름이 없고, 33행의 첫 제목은 h2다.

## 변이 검사

변경 범위는 문서와 시험이다. 변이 검사는 필요하지 않다.
