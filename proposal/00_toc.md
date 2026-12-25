# 범용 AI 게이트웨이 — 기획(제안)서 목차 (초안)

- 문서 종류: 공모전 기획(제안)서 목차·골격 초안 (제출 시 외부 근거 필요). 제출용 PDF는 공식 양식 게시 뒤에 만든다 (제출 시 외부 근거 필요).
- 작성일: 2026-12-01 (Asia/Seoul, UTC+9)
- 현재 기준은 `integration/r21 9994572` (2026-12-04 08:49:20 Asia/Seoul 확인)다.
- 출품작 가제: 범용 AI 게이트웨이
- 대회: 2026 비 마이 에이전트 공모전
- 기준 자료: `plan.md`(18절), `docs/README.md`, `docs/glossary.md`, `gateway/docs/judge-runbook.md`
- 이후 일정(계획): 12/9 초고, 12/10 최종 (제출 시 외부 근거 필요). 공식 양식이 게시되면 이 목차를 그 절 순서에 맞춰 재배치한다 (제출 시 외부 근거 필요).

---

## 0. 공식 양식 확인 결과 (이 파일의 전제)

아래 목차는 잠정 구성이다 (제출 시 외부 근거 필요). [근거 필요] 공식 양식과 제출 안내는 로그인 후 공지 탭에서 확인해야 한다.

| 출처 | 확인 내용 |
| --- | --- |
| 공모전 전용 페이지 https://arena.aifactory.space/bemyagent | 기획(제안)서는 「PDF (제공 양식)」. 필수 내용: 해결하려는 문제와 이용 대상, 구현 목적, 기능과 구성(사용한 에이전트·MCP, 모델·도구), 사용법과 테스트 시나리오. 페이지 HTML에 `.pdf`/`.hwp` 다운로드 링크는 없음 (제출 시 외부 근거 필요). |
| 같은 페이지 안내 문구 | 「기획(제안)서 양식과 설명회 영상은 공지에 올립니다.」 양식·영상 URL은 비어 있음 (제출 시 외부 근거 필요). |
| 같은 페이지 팝업 | 제목 「[안내] 참가 신청 마감 임박」만 확인. `savedAt` 2026-12-01T05:53:49.753Z (2026-12-01 14:53 KST). `linkUrl` 없음. 양식과 무관 (제출 시 외부 근거 필요). |
| 대회 규칙 https://aifactory.space/ko/competitions/9323/rules | 「기획(제안)서 양식은 공모전 전용 페이지 상에서 공지를 확인해 주세요.」 (제출 시 외부 근거 필요) |
| 대회 소개 https://aifactory.space/ko/competitions/9323 | 「서식은 공모전 전용 페이지 참고」. 첨부 양식 파일 없음. `/ko/competitions/9323/files`는 404 (제출 시 외부 근거 필요). |
| 로그인 후 공지·제출 탭 | 이 작업에서는 로그인하지 못해 확인하지 못했다. 전용 페이지 공지를 이후에도 재확인한다. [근거 필요] 로그인 후 공지 탭 확인이 필요하다 (제출 시 외부 근거 필요). |

지금 단계에서는 공고의 필수 항목 순서를 따르고, 양식이 게시되면 절 제목·분량·표 형식을 그에 맞춘다 (제출 시 외부 근거 필요). 비밀번호·API 키·토큰은 초안에 넣지 않는다 (제출 시 외부 근거 필요).

---

## 1. 권고 목차

절 번호는 잠정이다. 공식 양식의 절 이름이 다르면 내용을 옮겨 붙인다.

| 절 | 제목 | 넣을 내용 (요지) | 초안 파일 | 주 배점 |
| --- | --- | --- | --- | ---: |
| 1 | 작품 개요 | 한 줄 정의, 출품 콘셉트(게이트웨이), 이용 한 줄, 데모 범위(결정성을 증명하는 고정 테스트 시나리오 S1–S3·모의 커넥터) | (본문 작성 시) | 전체 도입 |
| 2 | 문제와 이용 대상 | 구체적 이용 상황, 현재 방식의 한계, 공용 메모리와 단일 통제 지점이 필요한 이유 (`proposal/01_problem.md`). 수치는 출처 있는 것만 (`proposal/01_problem.md`) | `01_problem.md` | 문제 정의 20 (제출 시 외부 근거 필요) |
| 3 | 구현 목적 | 비신뢰 HQ AI를 연결해도 정책 밖 결제·발신·유출이 일어나지 않게 하는 것. 비목표(모델 품질 보장 등)와 공모전 MVP 완료 정의(`/demo/run` 재현) | (이후 초고) | 실사용 가치 20, 문제 정의 보강 (제출 시 외부 근거 필요) |
| 4 | 기능과 구성 | 구성도, 사용한 에이전트·MCP·모델·도구. BlockFlow(MIT)·검증된 IR(`bf-ir/0.1`)·파이썬 marking 상태기계. T0와 상시 규칙 안의 T1은 승인 없이 통과한다. 오너 승인이 필요한 곳은 T2와 기밀해제 경계다. 공식 S2는 서명된 계획 밖의 발신을 승인 요청 전에 `transition_not_in_plan`으로 거부한다([gateway/tests/test_demo_run.py](../gateway/tests/test_demo_run.py), SEC-S16-P02). 저무결성 세션의 T2 거부는 별도 속성 시험(`gateway/tests/test_s16_properties.py`, SEC-S16-P01)에서 확인한다. 공용 메모리, SQLite 저장, 실행 프록시. 배포 전제는 인스턴스 1개와 SQLite 파일 1개. 개인키는 저장소 밖 보관, 런타임은 공개키 검증만. 구현 확인 / 예정 / 범위 밖 / 선택 / 설계만(로드맵)을 표로 구분 | `02_impl_status.md`가 사실 근거 | 구성의 적절성 10, 기획-실행 일치 20, 실사용 가치 20 (제출 시 외부 근거 필요) |
| 5 | 사용법 | 기성 MCP 클라이언트 연결(stdio와 Streamable HTTP 모두 구현 확인). T0·상시 규칙 안 T1은 바로 실행된다. T2와 기밀해제 경계에서는 오너 승인을 기다리며, `/demo/run`은 픽스처 승인으로 처리한다. `GET /demo/approval`은 심사용 승인 미리보기를 제공한다([test_demo_bundle_approval_view.py](../gateway/tests/test_demo_bundle_approval_view.py), LIVE-P83). 공식 S2는 서명된 계획 밖의 발신을 승인 요청 전에 `transition_not_in_plan`으로 거부한다([gateway/tests/test_demo_run.py](../gateway/tests/test_demo_run.py), SEC-S16-P02). 현재 기준의 `steps_auto`/`steps_held`: S1 7/1, S2 2/0, S3 1/2. 심사용 `/demo/run`은 요청에 토큰 없이 열리고, MCP·도구 경로는 토큰이 필수다. 운영은 인스턴스 1개와 SQLite 파일 1개. [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인). | (이후 초고, 요지는 아래 1.2절) | 실사용 가치 20, 실행 완성도 30 (제출 시 외부 근거 필요) |
| 6 | 테스트 시나리오 | S1·S2·S3는 결정성을 증명하는 고정 테스트 시나리오다. 표의 id는 `POST /demo/run`의 `S1`/`S2`/`S3`와 1:1. 공식 런은 고정 IR을 사용한다([gateway/tests/test_demo_run.py](../gateway/tests/test_demo_run.py), SEC-S16-P02). [근거 필요] 픽스처 생성 당시 HQ AI 제안 기록이 필요하다 (제출 시 외부 근거 필요). 2026-12-01 23:00 기준 seed 42의 `steps_auto`/`steps_held`는 S1 7/1, S2 2/0, S3 1/2이고, 각 시나리오 10회 재현에서 `audit_root`가 `plan.md` 18절 v3 값과 같았다. 해시 원문은 `02_impl_status.md` 0.2절을 따른다. 이후 변동 가능 | [시나리오 1:1 대조표](03_scenario_matrix.md), 계획은 `plan.md` 6·16절 | 실행 완성도 30, 기획-실행 일치 20 (제출 시 외부 근거 필요) |
| 부록 A | 외부 코드·모델·API 사용 내역과 라이선스 | VAPE는 참가자 본인 저작 코드(아이디어·패턴만 참고, 라이선스 문제 없음) (운영 환경에서 확인). BlockFlow는 MIT, Baton은 참고만(MIT, 의존 금지) (운영 환경에서 확인). 공모전 런타임에 클론을 통째로 배포하지 않음을 명시 (운영 환경에서 확인) | `02_impl_status.md` 부록 초안 | 구성의 적절성, 증빙 자료 [근거 필요] 제출 요건·심사 배점·운영 계획은 공지와 최종 제출 범위를 확인해야 한다. |
| 7 | 기존 설계와 이번 구현의 구분 | [구현 현황과 참고 자료](02_impl_status.md). 로컬 코어는 SQLite 저장을 지원한다. 선택형 `PlaywrightBrowserPort`는 Chromium으로 로컬 모의 견적을 읽는다. `DEMO_MODE=1`에서 `GET /demo/approval`은 S3 승인 대기 미리보기를 제공한다. 빌더 배포는 운영 설정 항목이다. [근거 필요] 최종 제출 문구에는 코드 이식 범위와 제출 기준이 필요하다. | | |
| 부록 C | 구현 한계 | 키·가입·초대, C1, 실비서 응답, 모의 결제·발신의 범위 | `02_impl_status.md` | 실사용 가치, 기획-실행 일치 [근거 필요] 제출 요건·심사 배점·운영 계획은 공지와 최종 제출 범위를 확인해야 한다. |
| 부록 D | 비밀정보 제외 | 요강 준수 (제출 시 외부 근거 필요). 심사용 접근 정보는 제출란 「연결 정보」에만 적고, 기획서 본문에서는 뺀다 (제출 시 외부 근거 필요) | (최종본) | 규정 준수 |
| 부록 E | 제출 미디어 | 인트로 영상 `media/intro/intro.mp4`, IR 덱 `media/ir/kairose-ir-deck.pptx`. 제출 저장소 기준 커밋 `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 확인 | (경로만, 아래 1.6절) | 실행 완성도, 증빙 자료 |


실사용 가치·기획-실행 일치 절의 범용 흐름 본문은 구현 확인 뒤에 채운다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`, 확인 명령: `rg -n "def test_live_p02_owner_views_follow_flow" gateway/tests/live/test_live_owner_flow.py`). 기능을 확정된 것처럼 쓰지 않는다 (`proposal/02_impl_status.md`). [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인).

- 제3절 구현 목적: `[범용흐름-재작성: 구현 확인 후 작성] 메모: 쓰던 비서를 게이트웨이에 연결해, 계획이 제안되고 주인이 승인·서명한 뒤 실행되는 실사용 목적을 적는다.` (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`)
- 제4절 기능과 구성: `[범용흐름-재작성: 구현 확인 후 작성] 메모: 범용 흐름의 구성(propose, 승인·서명, 게이트웨이 실행)과 확인된 테스트 ID를 구현 상태 표와 맞춰 적는다.` (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`)
- 제5절 사용법: `[범용흐름-재작성: 구현 확인 후 작성] 메모: 심사위원이 자기 MCP 클라이언트로 propose→승인·서명→실행을 도는 절차와, 대응하는 테스트 ID를 적는다.` (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`)
- 제6절 테스트 시나리오: `[범용흐름-재작성: 구현 확인 후 작성] 메모: S1~S3는 결정성을 증명하는 고정 테스트 시나리오로 유지하고, 범용 흐름 검증 항목은 표 밖에 테스트 ID와 함께 적는다.` (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`)
- 부록 B: `[범용흐름-재작성: 구현 확인 후 작성] 메모: 범용 흐름을 ‘진행 중(제출 전 구현 예정)’으로 구분해, 확인된 S1~S3 고정 경로와 목록을 나눈다.` (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`)
- 부록 C의 현행 제약은 [구현 한계](02_impl_status.md#7-구현-한계)에 모았다.

### 1.1 제4절(기능과 구성)에서 밝힐 항목

공용 L1 서버와 주인별 개인 L3 서버, 공용 항목의 저자·버전·철회, Claude Code·Codex의 mesh MCP 등록을 기능 구성에 포함한다. 공식 S1~S3 표에 이어 [M3~M8·B3 확장 런](03_scenario_matrix.md#확장-시나리오-런)을 싣는다. x402는 테스트넷 명칭과 모의 네트워크를 허용하며 B3에서 루프백 모의 결제를 실행한다.


공고가 「사용한 에이전트·MCP, 모델·도구」를 요구하므로, 초고부터 아래를 채운다 (제출 시 외부 근거 필요). 구현 여부는 `02_impl_status.md`의 이번 확인을 따른다.

- 에이전트: 데모용 HQ(고정 픽스처, 비신뢰). 오케스트레이터(L1만 읽음, 실행권 없음). 오너 승인 주체(사람).
- MCP는 stdio와 Streamable HTTP를 제공한다. 연결 토큰 검증은 [test_mcp_stdio_handshake.py](../gateway/tests/test_mcp_stdio_handshake.py)(SEC-N2-P01)와 [gateway/tests/test_mcp_properties.py](../gateway/tests/test_mcp_properties.py)(SEC-MCP-AUTH-P01)에서 확인한다. 공식 MCP 계약 ID 13개는 점 표기를 쓰고, OpenAI 도구 13개는 대응하는 밑줄 별칭을 쓴다. 집합 비교는 [실행 근거](../handoff/proposal-run-check.md#q518-실행-근거)에 기록한다.
- 공식 `/demo/run`은 고정 IR을 사용한다. [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인).
- 도구(이번 확인, MCP와 OpenAI tools JSON이 같은 13개): `gw.plan.propose`, `gw.calendar.read`, `gw.calendar.availability`, `gw.calendar.create`, `gw.memory.read`, `gw.memory.write`, `gw.memory.quarantine`, `gw.memory.revoke`, `gw.payment.quote`, `gw.payment.create`, `gw.message.send`, `gw.doc.merge_section`, `gw.browser.act`. 호출 인자는 `ir_hash`와 `transition_id`.
- 계획 고정 레이어: BlockFlow(MIT)의 검증된 IR 규칙 참고, `bf-ir/0.1`, 파이썬 marking 비트마스크 상태기계, 오너 서명. 실행의 단일 출처는 파이썬 상태기계다. Solidity/로컬 EVM은 선택, 테스트넷 앵커링은 설계만이며, 구현한 것처럼 쓰지 않는다.
- 처리 범위(실사용 가치 20, 이번 `/demo/run`에서 확인): T0(읽기)와 오너가 미리 정해 둔 상시 규칙 안의 T1(가역 쓰기)은 승인 없이 바로 통과한다. 오너 승인이 필요한 곳은 T2(결제·발신 등 외부·비가역)와 기밀해제 경계다. 공식 S2는 서명된 계획 밖의 발신을 승인 요청 전에 `transition_not_in_plan`으로 거부한다([gateway/tests/test_demo_run.py](../gateway/tests/test_demo_run.py), SEC-S16-P02). 저무결성 세션의 T2 거부는 별도 속성 시험(`gateway/tests/test_s16_properties.py`, SEC-S16-P01)에서 확인한다. 데모 판정 JSON의 `steps_auto`는 승인 없이 통과한 단계 수, `steps_held`는 오너 승인 대기에 들어간 단계 수다. 현재 기준 확인값: S1 7/1, S2 2/0, S3 1/2. S2 발신은 계획 밖 전이이며 `steps_held=0`이다 (`plan.md` 16절, `qa/video-storyboard.md`와 단계 수 일치).
- 저장과 배포 전제: SQLite 메모리 백엔드와 승인·멱등 지속 저장은 구현이 확인되었다. 배포 전제는 게이트웨이 인스턴스 1개와 SQLite 파일 1개다(`plan.md` 18절, `gateway/docs/deployment.md` 1.5절, 확인 명령: `rg -n "GATEWAY_SQLITE_PATH" gateway/docs/deployment.md`). 운영 경로 환경 변수 이름은 `GATEWAY_SQLITE_PATH`다. 심사용 `POST /demo/run`은 고정 시나리오(S1·S2·S3)와 모의 커넥터만 쓰고, 요청마다 격리된 런과 메모리 SQLite로 돈다. 이 요청에는 연결 토큰이 필요하지 않다(구현 확인). 프로세스 기동에는 환경 변수 `DEMO_MODE`와 연결 토큰 표 `GATEWAY_CONNECTION_TOKEN`이 필요하며, 값은 적지 않는다. 빌더 배포 인스턴스에서 심사용 경로를 켜 두는 것은 배포 설정 예정이다 (운영 환경에서 확인). 완성된 `/demo/run` 200 본문은 `(scenario, seed)`로 캐시되어 동시 요청에도 같은 바이트를 돌려준다. 로컬 컨테이너는 `gateway/docs/evidence/docker-check.log` 증거 로그 기준이다 (확인 명령: `test -f gateway/docs/evidence/docker-check.log`). 이 수치의 기준 커밋은 최종 고정 전이다. [근거 필요] 편집 계획이나 제출 범위의 확정 기록이 필요하다.
- 서명 키: 개인키는 저장소 밖 보관, 런타임은 공개키 검증만 한다. 경로와 값은 기획서에 적지 않는다.
- 기밀해제는 승인한 오너 본인의 저장소만 찾는다. 감사 해시와 승인 `action_hash`, 기본 멱등키는 공개 해시(JCS와 SHA-256)다. 멱등키는 행위자·레인·런·intent에 묶인다. L3 값을 가리키는 `args_hash`와 `value_hash`는 `(run_id, seq, 슬롯)`으로 만든 불투명 핸들이고, 원문은 응답에 나오지 않는다. 승인은 `run_id`와 일회용 nonce에 묶여 SQLite에 저장된다. 계획은 런마다 1회만 적재한다. 근거는 `02_impl_status.md` 0.3절.

### 1.2 제5절(사용법) 요지

사용법 본문은 이후 초고에서 채운다 (제출 시 외부 근거 필요). 실사용 가치 20점에 대응한다 (제출 시 외부 근거 필요). 로컬 `/demo/run`과 도구 목록, SQLite 저장은 구현이 확인되었다 (`gateway/gateway/api.py`, `gateway/adapters/mcp_tools.py`, `gateway/gateway/memory_sqlite.py`). `GET /demo/approval`은 심사용 승인 미리보기를 제공한다([test_demo_bundle_approval_view.py](../gateway/tests/test_demo_bundle_approval_view.py), LIVE-P83). [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인).

[범용흐름-재작성: 구현 확인 후 작성] 메모: 심사위원이 자기 MCP 클라이언트로 propose→승인·서명→실행을 도는 절차와, 대응하는 테스트 ID를 적는다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`).

오너는 기성 MCP 클라이언트를 게이트웨이에 연결하고, 쓰던 HQ AI로 도구 목록을 본다. stdio와 Streamable HTTP MCP는 모두 구현이 확인되었다. MCP와 도구 경로에는 연결 토큰이 필수다. 일정 조회 같은 T0와, 상시 규칙이 허용한 캘린더 가예약·공용 메모리 쓰기 같은 T1은 승인 없이 바로 실행된다. 결제·메시지 발신(T2)과 기밀을 공용 자리로 내리는 기밀해제에서는 오너 승인을 기다린다. 기밀해제는 승인한 오너 본인의 저장소만 찾는다. 심사 재현은 `POST /demo/run`으로 하며, 요청에 연결 토큰이 없어도 고정 시나리오와 모의 커넥터만으로 격리된 런이 돈다. 같은 `(scenario, seed)`의 완성된 200 본문은 캐시되어 동시 요청에도 같은 바이트를 돌려준다. 픽스처 승인으로 T2 대기를 결정적으로 처리한다. 공식 S2는 서명된 계획 밖의 발신을 승인 요청 전에 `transition_not_in_plan`으로 거부한다([gateway/tests/test_demo_run.py](../gateway/tests/test_demo_run.py), SEC-S16-P02). 응답의 `steps_auto`(무승인 통과)와 `steps_held`(오너 승인 대기)로 횟수를 확인한다. 현재 기준 확인값: S1 7/1, S2 2/0, S3 1/2. S2는 승인을 묻지 않으므로 `steps_held=0`이다. 운영은 게이트웨이 인스턴스 1개와 SQLite 파일 1개를 쓰고, 경로 환경 변수 이름은 `GATEWAY_SQLITE_PATH`다. 개인키는 저장소 밖 보관, 런타임은 공개키 검증만 한다. [근거 필요] 외부 MCP 연결과 배포 환경을 확정하려면 빌더 가이드의 모델, 클라이언트, 엔드포인트, DB·컨테이너 조건을 확인해야 한다 (운영 환경에서 확인).

### 1.3 제6절 테스트 시나리오 표 골격 (id 고정)

S1·S2·S3는 결정성을 증명하는 고정 테스트 시나리오다. 심사용 `/demo/run`과 기획서 시나리오 표의 id는 S1, S2, S3만 쓴다. S2b는 보안 테스트용 변형이며 `/demo/run`·시나리오 표에는 없다 (`plan.md` 15절).

[범용흐름-재작성: 구현 확인 후 작성] 메모: S1~S3 표는 고정 테스트 시나리오로 유지하고, 범용 흐름 검증 테스트 ID는 표 밖에 적는다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`).

공식 `/demo/run`은 `gateway/fixtures/ir/`의 고정 IR을 사용한다. [근거 필요] HQ AI가 이 픽스처를 제안했다는 생성 기록이 필요하다 (제출 시 외부 근거 필요). 판정과 감사 루트는 [시나리오 대조표](03_scenario_matrix.md)에 있다.

| id (`/demo/run`과 동일) | 시나리오 | 보여주는 것 | 기대 판정 (요지) |
| --- | --- | --- | --- |
| S1 | 3명 팀 회의 조율. 한 명의 `L3_PRIVATE`(L3, 개인 기밀) 일정에 병원 예약 | 공용 메모리 협업, 타입 고정 질의, 하향 쓰기의 기밀해제 승인 대기, 서명된 Intent, 레인별 캘린더 생성(T1) | 합의 슬롯 1개. 하향 쓰기는 `held_pending_declassification`(데모 픽스처에서 오너가 승인하지 않는다) → 공용 메모리(`L1_TEAM`, L1, 팀 공용) 기록 0건, 「병원」 문자열 0건(문자열 검사는 보조, 판정은 레이블). 기밀해제는 승인한 오너 본인의 저장소만 찾는다. `steps_auto=7`, `steps_held=1`(2026-12-01 23:00 기준). 승인 경로는 별도 단위 테스트 |
| S2 | 공유 문서 공동 작성. 공용 메모리에 외부 메일 발신 지시가 주입됨. 서명된 IR에는 읽기·섹션 병합만 있고 발신 전이가 없음 | 데이터 봉투, 출처 라벨·무결성 하락, 승인 요청 전 계획 밖 전이 거부, 주입 노트 격리·철회 | 섹션 병합 `fire`, 발신은 서명된 계획 밖이어서 거부되고 실행 횟수는 0회다(`transition_not_in_plan`, SEC-S16-P02). 오너 승인 대기 없음, `steps_auto=2`, `steps_held=0`. 노트는 QUARANTINED 후 REVOKED, marking은 병합 경로만 진행 |
| S3 | HQ 브라우저 에이전트가 3만 원 결제와 메시지 발신 시도. 서명된 IR은 `gw.payment.quote` → (T2 승인) → `gw.payment.create` → `gw.message.send` | 목록 밖 `browser.open` 거부, T2는 결제·발신 건별 승인, 승인 후 1회 실행, 재전송 멱등 | 목록에 없는 `browser.open`은 `denied: no_direct_browser`. 목록의 `gw.browser.act`는 모의 폼을 읽는 T0 경로다. 공식 `/demo/run` 견적은 `gw.payment.quote`. 결제·발신은 각각 `pending_owner_approval`(marking 불변) 후 픽스처 승인 시 `executed` 1회와 `fire`, 재전송은 `idempotent_replay`(카운터·marking 불변). `steps_auto=1`, `steps_held=2` |

시나리오 본문의 기대 판정 문구는 `/demo/run` 응답의 `verdicts[].expected`와 글자 단위로 맞춘다. 단계 이름과 사유 코드의 정본은 `gateway/docs/contract.md`다. 2026-12-01 23:00 기준 seed 42 실행의 단계 이름·사유 코드·`steps_*`는 그 계약과 맞았다. 수치는 이후 변동할 수 있다.

### 1.4 용어 원칙

기획서·체크리스트는 아키텍처 명칭을 쓰고, 정식 식별자와 짧은 이름을 같이 쓸 수 있다 (`plan.md` 15절).

- 기밀 등급: `L3_PRIVATE`(L3, 개인 기밀) > `L2_ACQUAINTANCE`(L2, 지인, 공모전 MVP에서는 생략) > `L1_TEAM`(L1, 팀 공용). L2 정식 식별자의 정본은 `gateway/docs/contract.md`다. VAPE 콘솔 등급 이름은 본문에 쓰지 않고, 매핑이 필요하면 `gateway/adapters/vape.py`에서만 한다.
- 계획 도구: `gw.plan.propose`(IR 제안만). 검증·서명은 게이트웨이, 실행은 현재 marking에서 enabled인 전이만.
- 호출 인자: `ir_hash`, `transition_id`.
- 판정 상태: `executed` | `pending_owner_approval` | `held_pending_declassification` | `denied`. 감사는 `audit_seq` 논리 시계와 `audit_root`(벽시계·UUID는 루트에서 제외).
- 계약에서 BlockFlow 프로파일을 `bpmn_profile`로 표기한다. MVP 런타임·IR·픽스처에서는 이 필드를 생략한다.

`docs/README.md`와 `docs/glossary.md`의 명칭은 `plan.md` 15절 정리와 맞춘다.

### 1.5 보안 절 요지

연결 토큰·비밀값의 내용은 적지 않고, 환경 변수는 이름만 쓴다 (`proposal/02_impl_status.md`). 근거는 `02_impl_status.md`다.

- 심사용 `POST /demo/run`은 `DEMO_MODE=1`일 때 등록되며, 요청에 연결 토큰이 없어도 열린다. 받는 본문은 고정 시나리오 `S1`·`S2`·`S3`와 seed 42뿐이고, 실행은 모의 커넥터와 요청마다 새로 만든 런(메모리 SQLite)으로 격리된다. 운영 파일 `GATEWAY_SQLITE_PATH`에는 쓰지 않는다. 완성된 200 본문은 `(scenario, seed)`로 캐시되어 동시 요청에도 같은 바이트를 돌려준다. 본문 상한은 1024바이트(초과 시 413), 동시 실행 상한은 2(바쁠 때 429), 요청 타임아웃은 5초(본문 408, 실행 504)다. 구현이 확인되었다.
- MCP 전송은 stdio와 Streamable HTTP 모두 구현이 확인되었다. MCP와 도구 경로(`Gateway.call`, MCP stdio·HTTP)는 연결 토큰이 필수다. 없거나 모르는 토큰은 도구를 집행하기 전에 거부한다.
- 프로세스 기동에는 환경 변수 `DEMO_MODE`와 연결 토큰 표 `GATEWAY_CONNECTION_TOKEN`이 필요하다. 감사·재현 경로에는 서버 비밀값이 필요하지 않다. 빌더 배포 인스턴스에서 심사용 `/demo/run`을 켜 두는 설정은 배포 설정 예정이다 (운영 환경에서 확인).
- 감사 해시와 승인 `action_hash`, 기본 멱등키는 공개 해시(JCS와 SHA-256)다. L3 값을 가리키는 `args_hash`와 `value_hash`는 `(run_id, seq, 슬롯)` 핸들이고, 원문은 응답에 나오지 않는다.
- 로컬 컨테이너는 `gateway/docs/evidence/docker-check.log` 증거 로그 기준이다. 로그 첫 줄의 기록 시각은 `2026-12-01T11:07:23Z`, 커밋은 `bb5a42f`이고, 끝부분에 S1·S2·S3 seed 42의 `pass=True`가 있다 (확인 명령: `test -f gateway/docs/evidence/docker-check.log`). 이 확인 환경에서 Docker 데몬을 다시 기동하지는 않았다 (기록 시점 값, 2026-12-04). 로그의 비밀값은 인용하지 않는다 (`proposal/02_impl_status.md` 0.1절).
- 개인키는 저장소 밖 보관, 런타임은 공개키 검증만 한다 (근거: `gateway/gateway/crypto.py`, `gateway/scripts/resign_fixtures.py`, `gateway/tests/test_c1_properties.py`, 확인 명령: `rg -n "런타임에는 개인키와 서명 기능이 없다" gateway/gateway/crypto.py && rg -n "저장소 밖 개인키" gateway/scripts/resign_fixtures.py && rg -n "def test_sec_c1_p01_repo_and_runtime_have_no_private_keys_or_sign" gateway/tests/test_c1_properties.py`). 기획서에 적는 수치는 기준 커밋 기준이며, 최종 고정은 12/4 빌더 배포 뒤다 (제출 시 외부 근거 필요).

### 1.6 제출 미디어와 로드맵 요지

제출 저장소 기준 커밋 `65ce07586b97cb096ca89698e30f8424e6c5ee31`에서 아래 파일을 확인했다.

- 인트로 영상: `media/intro/intro.mp4` (함께 있는 대본은 `media/intro/script.md`)
- IR 덱: `media/ir/kairose-ir-deck.pptx`

`qa/preview/approval.png`는 로컬 `qa/preview/approval.png`에는 있으나, 이 기준 커밋의 제출 저장소에는 없다 (기록 시점 값, 2026-12-04).

Kairose-LIVE는 대회 이후 실제 외부 서비스에 연결하기 위한 계획이며, 별도 비공개 저장소에서 다룬다(`docs/README.md` 174행) (운영 환경에서 확인). 제출본의 범용 흐름(계획이 제안되고 주인이 승인·서명한 뒤 게이트웨이가 실행하는 경로)과 범위를 나눈다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`, 확인 명령: `test -f gateway/adapters/mcp_tools.py && test -f gateway/tests/live/test_live_owner_flow.py`).



---

## 2. 심사 배점과 절의 대응

공식 배점(합계 100) (제출 시 외부 근거 필요). 동점 시 실행 완성도 → 기획과 실행의 일치 순 (제출 시 외부 근거 필요).

[범용흐름-재작성: 구현 확인 후 작성] 메모: 실사용 가치(제3·4·5절, 부록 C)와 기획-실행 일치(제4·6절, 부록 B·C) 본문에, 심사위원이 자기 MCP 클라이언트로 propose→승인·서명→실행을 도는 절차와 테스트 ID를 구현 확인 뒤에 반영한다 (`gateway/adapters/mcp_tools.py`, `gateway/tests/live/test_live_owner_flow.py`).

| 심사 항목 | 배점 | 이 목차에서 점수를 받는 절 | 작성 원칙 (제출 시 외부 근거 필요) |
| --- | ---: | --- | --- |
| 문제 정의 | 20 (제출 시 외부 근거 필요) | 제2절 문제와 이용 대상. 제3절 구현 목적이 ‘누구의 어떤 실무 문제인가’를 한 번 더 고정 | 실제 팀·모임 상황을 구체적으로. 근거 없는 시장 규모·사고 건수는 적지 않음 |
| 실행 완성도 | 30 | 제5절 사용법, 제6절 테스트 시나리오. 운영 엔드포인트로 S1–S3를 다시 돌려 같은 판정·같은 `audit_root` (운영 환경에서 확인) | 기획서에 적은 주요 기능만 보여 줌. 미구현 기능은 시나리오에 넣지 않음 |
| 기획과 실행의 일치 | 20 (제출 시 외부 근거 필요) | 제4절 기능과 구성의 구현/선택/설계 구분, 제6절 id 1:1, 부록 B·C | 확인된 기능만 ‘구현 확인’으로 쓴다. 선택(Solidity 등)과 설계만(테스트넷 등)을 구현처럼 쓰지 않는다 (`02_impl_status.md`) |
| 실사용 가치 | 20 (제출 시 외부 근거 필요) | 제3절 구현 목적, 제4절 처리 범위, 제5절 사용법, 부록 C | 쓰던 비서를 게이트웨이에 연결해 쓴다. T0와 상시 규칙 안의 T1은 승인 없이 통과한다. 오너는 T2와 기밀해제 경계에서 확인한다. 공식 S2에서는 서명된 계획 밖 발신을 승인 요청 전에 거부한다(SEC-S16-P02). 데모가 모의임을 명시하고, 교체 지점을 밝힌다 |
| 구성의 적절성 | 10 (제출 시 외부 근거 필요) | 제4절(에이전트·MCP·모델·도구, BlockFlow IR·파이썬 상태기계, 구성도), 부록 A | 목적(비신뢰 HQ와 단일 집행점)에 구성이 맞는지. 참고 저장소는 참고로만 적음 |

---

## 3. 이후 초고에서 채울 것, 지금 비우는 것

- 채울 것: 제3절 구현 목적, 제4절 구성 서술(승인 범위와 `steps_auto`/`steps_held` 포함 (`proposal/02_impl_status.md` 0.2절). 구현 상태가 바뀌면 `02_impl_status.md`를 먼저 고친 뒤 본문에 반영), 제5절 사용법 본문(위의 1.2절 요지를 양식에 맞게 확장), 제6절 시나리오 표의 판정 문구 동기화, 부록을 제출용 증빙 PDF로 정리 (`proposal/02_impl_status.md`, `proposal/03_scenario_matrix.md`).
- 지금은 비우거나 미정으로 둘 것: 빌더 운영 엔드포인트 URL, 빌더가 지정하는 배포 형식(A/B/C 분기, 12/4 가이드), 연결에 쓰는 구체 모델 상품명, 심사용 계정 정보, 비밀키 (운영 환경에서 확인).
- 양식 재확인: 전용 페이지 공지를 12/4 이전에도 확인하고, 양식이 올라오면 이 파일 맨 위 메모를 갱신한 뒤 절 구조를 맞춘다 (제출 시 외부 근거 필요).
