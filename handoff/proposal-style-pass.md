# 기획서 문체 정리

기준 커밋은 `5b03e78718635c438800cd586cceb6ba482e3154`이다. `integration/r21`과 같고 `feat/r21-multihost` `f10a873`의 후손이다. 동결일은 2026-12-09다. 대상은 `proposal/*.md` 네 파일이다. 줄 번호는 수정 전 번호다.

속성 ID는 (속성 ID 없음)이다.

## 검색

작업 디렉터리는 저장소 루트다. 아래 명령은 수정 전에 실행했다.

```
rg -n '가 아니라|이 아니라|뿐 아니라|가 아닌|이 아닌|은 아닌' proposal
rg -n '매우|혁신적|완벽|한눈에|완벽하게|아주|굉장히|대단히|엄청|획기적|혁명적|탁월|놀라운|압도적|독보적|최첨단|스마트하게|핵심은|주목할|이것이 바로' proposal
rg -n '습니다|입니다|합니다|세요|해요|주세요' proposal
rg -n '확인한 공식 출처와 결과:|아래 표에 둔다' proposal
```

첫째 명령은 `proposal/03_scenario_matrix.md` 40행 1건이다. 둘째 명령은 0건이다. 셋째 명령은 `proposal/00_toc.md` 24행의 공고 인용 1건이다. 넷째 명령은 `proposal/00_toc.md` 17행과 `proposal/02_impl_status.md` 72행이다.

같은 줄에서 근거 구절이나 파일 이름이 바로 앞에 다시 나오는 괄호, 명사 종결과 평서문이 한 줄에 같이 있는 서술은 파일을 읽어 표에 넣었다. `「」` 안 공고 문장과 백틱 안 명령은 고치지 않는다.

| 파일 | 대비 부정 | 과장 형용사 | 반복 요약 | 빈 도입 | 문체 혼용 | 고친 줄 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `proposal/00_toc.md` | 0 | 0 | 2 | 1 | 4 | 7 |
| `proposal/01_problem.md` | 0 | 0 | 2 | 0 | 3 | 5 |
| `proposal/02_impl_status.md` | 0 | 0 | 2 | 1 | 7 | 10 |
| `proposal/03_scenario_matrix.md` | 1 | 0 | 0 | 0 | 0 | 1 |
| 합계 | 1 | 0 | 6 | 2 | 14 | 23 |

## 고친 줄

| 파일:줄 | 종류 | 원문 | 고친 문장 |
| --- | --- | --- | --- |
| `proposal/03_scenario_matrix.md:40` | 대비 부정 | `s3.idempotent_replay`의 공식 판정은 allow/pending/deny가 아닌 `replay`다(`EXPECTED` 원문). | `s3.idempotent_replay`의 공식 판정 값은 `replay`다(`EXPECTED` 원문). 같은 표의 다른 판정 값은 allow, pending, deny다. |
| `proposal/01_problem.md:7` | 반복 요약 | `` `plan.md` 2절·13–15절 (`plan.md` 2절·13–15절) `` | `` `plan.md` 2절·13–15절 `` |
| `proposal/01_problem.md:37` | 반복 요약 | A의 캘린더에는 오후에 「병원 예약」이 있다 (같은 픽스처·같은 확인 명령). 이 일정의 원문은 기밀 등급 `L3_PRIVATE`(L3, 개인 기밀)이다 (같은 픽스처·같은 확인 명령). | A의 캘린더에는 오후에 「병원 예약」이 있고, 이 일정의 원문은 기밀 등급 `L3_PRIVATE`(L3, 개인 기밀)이다 (픽스처와 확인 명령은 한 번). |
| `proposal/00_toc.md:103` | 반복 요약 | 기획서·체크리스트는 아키텍처 명칭을 쓴다 (`plan.md` 15절). 정식 식별자와 짧은 이름을 같이 쓸 수 있다 (`plan.md` 15절). | 기획서·체크리스트는 아키텍처 명칭을 쓰고, 정식 식별자와 짧은 이름을 같이 쓸 수 있다 (`plan.md` 15절). |
| `proposal/00_toc.md:111` | 반복 요약 | `` `docs/README.md`와 `docs/glossary.md`의 명칭은 `plan.md` 15절 정리와 맞춘다 (`docs/README.md`, `docs/glossary.md`). `` | `` `docs/README.md`와 `docs/glossary.md`의 명칭은 `plan.md` 15절 정리와 맞춘다. `` |
| `proposal/02_impl_status.md:29` | 반복 요약 | `` (`gateway/tests/test_demo_bundle_approval_view.py`, LIVE-P83, 근거: `gateway/tests/test_demo_bundle_approval_view.py`, 확인 명령: ...) `` | `` (`gateway/tests/test_demo_bundle_approval_view.py`, LIVE-P83, 확인 명령: ...) `` |
| `proposal/02_impl_status.md:300` | 반복 요약 | 붙인다 (`handoff/proposal-run-check.md`). 남긴다 (`handoff/proposal-run-check.md`). | 붙인다. 남긴다 (`handoff/proposal-run-check.md`). |
| `proposal/00_toc.md:17` | 빈 도입 | 확인한 공식 출처와 결과: | 삭제. 절 제목과 표 머리 `출처`, `확인 내용`이 같은 역할을 한다. |
| `proposal/02_impl_status.md:72` | 빈 도입 | 시험 재측정 결과와 당시 실행 기록은 아래 표에 둔다. | 삭제. 0.2절 첫 문장이 기록의 범위와 측정 커밋 표시를 말한다. |
| `proposal/00_toc.md:26` | 문체 혼용 | 확인하지 못함. 전용 페이지 공지를 이후에도 재확인한다. | 확인하지 못했다. 전용 페이지 공지를 이후에도 재확인한다. |
| `proposal/00_toc.md:95` | 문체 혼용 | 데모 픽스처에서 오너가 승인하지 않음 | 데모 픽스처에서 오너가 승인하지 않는다 |
| `proposal/00_toc.md:149` | 문체 혼용 | 구현처럼 쓰지 않음 | 구현처럼 쓰지 않는다 |
| `proposal/00_toc.md:150` | 문체 혼용 | 교체 지점을 밝힘 | 교체 지점을 밝힌다 |
| `proposal/01_problem.md:92` | 문체 혼용 | 발생 빈도 수치로 쓰지 않음 | 발생 빈도 수치로 쓰지 않는다 |
| `proposal/01_problem.md:95` | 문체 혼용 | 일반화하지 않음 | 일반화하지 않는다 |
| `proposal/01_problem.md:96` | 문체 혼용 | 발생률 수치로 쓰지 않음 | 발생률 수치로 쓰지 않는다 |
| `proposal/02_impl_status.md:5` | 문체 혼용 | 10회 재현을 확인 / 때와 같음 / 제출 미디어 경로 확인 | 10회 재현을 확인했다 / 때와 같다 / 제출 미디어 경로를 확인했다 |
| `proposal/02_impl_status.md:41` | 문체 혼용 | 띄우지 않음. … 기록하지 않음 | 띄우지 않았다. … 기록하지 않았다 |
| `proposal/02_impl_status.md:90` | 문체 혼용 | 인용하지 않음. … 기동하지는 않음 | 인용하지 않는다. … 기동하지는 않는다 |
| `proposal/02_impl_status.md:109` | 문체 혼용 | 경로와 값은 적지 않음 | 경로와 값은 적지 않는다 |
| `proposal/02_impl_status.md:157` | 문체 혼용 | 비어 있음 | 비어 있다 |
| `proposal/02_impl_status.md:226` | 문체 혼용 | 실행하지는 않음 | 실행하지는 않는다 |
| `proposal/02_impl_status.md:228` | 문체 혼용 | 재사용하지 않음 | 재사용하지 않는다 |

37행의 픽스처 경로는 `gateway/fixtures/cal/s1.json`이고, 확인 명령은 `rg -n -B4 '"title": "병원 예약"' gateway/fixtures/cal/s1.json`이다. 29행의 확인 명령은 `rg -n "def test_live_p83_demo_approval_without_bundle_is_unchanged" gateway/tests/test_demo_bundle_approval_view.py`이다. 표에서는 같은 명령의 반복만 줄였다.

## 고치지 않은 근접 표기

| 파일:줄 | 보이는 말 | 둔 이유 |
| --- | --- | --- |
| `proposal/00_toc.md:24` | 「…확인해 주세요.」 | 대회 규칙 페이지의 인용이다. |
| `proposal/01_problem.md:15` | 위에 꽂는 | `docs/README.md`의 출입구 정의와 같은 말을 쓴다. |
| `proposal/01_problem.md:57` | 흔한 | 운영 연결 방식에 대한 진술이고 `(운영 환경에서 확인)`이 붙어 있다. |
| `proposal/01_problem.md:63` | 독이 든 기억 | AgentPoison 계열 공격을 가리킨다. |
| `proposal/01_problem.md:75` | 빈틈 | 간격을 닫는 문장이다. |
| `proposal/02_impl_status.md:196` | 완전체 | 상시 규칙 편집기 묶음의 이름이다. |
| `proposal/02_impl_status.md:199` | 완전 교체 | 드라이버를 통째로 바꾸는 범위다. |
| `proposal/02_impl_status.md:227` | 의존하지 말고 | 백틱 안 확인 명령의 검색 문자열이다. |
| `proposal/02_impl_status.md:263` | 가장 높음, 가장 낮음 | 등급 순서다. |
| 여러 행 | `[근거 필요]`와 같은 문장의 반복 | 문단마다 붙인 근거 표시다. 표시를 지우면 그 문단의 확인 상태가 바뀐다. |
| 표의 명사 종결만 있는 칸 | 않음, 있음, 같음 | 그 칸 안에서는 종결이 한 가지다. 평서문과 한 칸에 섞인 줄만 고쳤다. |

## 파일별 요약

고친 줄은 23줄이다.

- `proposal/00_toc.md` 7줄. 빈 도입 1줄 삭제, 같은 출처를 두 번 적은 문장 2줄, 평서문으로 맞춘 칸 4줄.
- `proposal/01_problem.md` 5줄. 바로 이어 반복된 출처 2줄, 평서문으로 맞춘 칸 3줄.
- `proposal/02_impl_status.md` 10줄. 빈 도입 1줄 삭제, 같은 출처를 두 번 적은 문장 2줄, 평서문으로 맞춘 서술 7줄.
- `proposal/03_scenario_matrix.md` 1줄. 판정 값 `replay`를 긍정문으로 적고, allow, pending, deny는 같은 표의 다른 값으로 남긴다.

숫자, 경로, 시험 이름, 속성 ID, 백틱 안 문자열은 유지한다. 합쇼체 본문은 없고, 경어는 24행 인용 한 건이다.
