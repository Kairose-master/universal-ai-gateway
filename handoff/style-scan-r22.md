# r22 문체 점검 목록

기준 커밋은 `feat/r21-multihost`의 `ef4a43ba79f8875323cd45d385abee67abf27aa8`이다. 이 커밋은 `45f2ddf`의 후손이다. 동결일은 2026-12-09다. 원본 문서는 고치지 않았다. 아래 수정 제안은 이 목록에만 있다.

속성 ID는 (속성 ID 없음)이다.

## 검색 파일과 건수

검색 파일은 15개, 2,944줄, 391,863바이트다. `rg`는 코드 블록과 공고 인용을 포함한 파일 전체를 봤다. 수정 제안은 그 뒤에서 코드 블록과 심사 공고 원문을 뺀 본문만 센다.

| 파일 | 줄 수 | 코드 블록 줄 | 대비 부정 | 매우·혁신적·완벽 | 같은 갈래 수사 | 수정 제안 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `proposal/00_toc.md` | 159 | 0 | 0 | 0 | 0 | 0 |
| `proposal/01_problem.md` | 105 | 0 | 0 | 0 | 0 | 0 |
| `proposal/02_impl_status.md` | 310 | 0 | 0 | 0 | 0 | 0 |
| `proposal/03_scenario_matrix.md` | 92 | 0 | 0 | 0 | 0 | 0 |
| `README.md` | 66 | 13 | 0 | 0 | 0 | 0 |
| `mesh/README.md` | 162 | 59 | 0 | 0 | 0 | 0 |
| `docs/README.md` | 182 | 35 | 0 | 0 | 2 | 2 |
| `docs/builder-endpoint-runbook.md` | 71 | 0 | 0 | 0 | 0 | 0 |
| `docs/builder.md` | 174 | 51 | 0 | 0 | 0 | 0 |
| `docs/demo-api.md` | 603 | 192 | 0 | 0 | 0 | 0 |
| `docs/freeze-checklist.md` | 41 | 4 | 0 | 0 | 0 | 0 |
| `docs/glossary.md` | 336 | 0 | 0 | 0 | 0 | 0 |
| `docs/mutation-equivalents.md` | 15 | 0 | 0 | 0 | 0 | 0 |
| `docs/proposal-evidence-gaps.md` | 420 | 0 | 0 | 0 | 0 | 0 |
| `media/explainer/subtitles-v2.srt` | 208 | 0 | 0 | 0 | 0 | 0 |
| 합계 | 2944 | 354 | 0 | 0 | 2 | 2 |

대비 부정은 `가 아니라`, `이 아니라`, `뿐 아니라`, 그리고 `아니라` 앞뒤 대비다. 매우·혁신적·완벽 열은 그 세 단어를 센다. 같은 갈래 수사는 설명 자막 점검에서 같이 막는 수사 표제다. 이번 범위에서 그 열에 남은 것은 `한눈에` 표제 두 줄이다.

## 수정 제안

| 파일:줄 | 종류 | 원문 | 고친 문장 |
| --- | --- | --- | --- |
| `docs/README.md:9` | 수사 표제 | `- [한눈에 보기](#한눈에-보기)` | `- [개요](#개요)` |
| `docs/README.md:16` | 수사 표제 | `## 한눈에 보기` | `## 개요` |

9행의 링크 글자와 앵커, 16행의 제목이 한 쌍이다. 저장소의 다른 파일은 `#한눈에-보기`를 가리키지 않는다. 16행 아래 본문은 출입구의 정의를 적으므로 문장은 그대로 둔다. 두 줄 모두 코드 블록 밖이고, 심사 공고 인용이 아니다.

대비 부정 수정 제안은 0건이다. `매우`, `혁신적`, `완벽` 수정 제안은 0건이다.

## 검색 명령

작업 디렉터리는 저장소 루트다. 네 명령 모두 파일 15개, 391,863바이트를 봤다.

```
rg -n --stats '가 아니라|이 아니라|뿐 아니라' proposal README.md mesh/README.md docs/*.md media/explainer/subtitles-v2.srt
rg -n --stats '아니라' proposal README.md mesh/README.md docs/*.md media/explainer/subtitles-v2.srt
rg -n --stats '매우|혁신적|완벽' proposal README.md mesh/README.md docs/*.md media/explainer/subtitles-v2.srt
rg -n --stats '완벽하게|완벽히|아주|굉장히|대단히|엄청|획기적|혁명적|탁월|놀라운|압도적|독보적|최첨단|스마트하게|한눈에|핵심은|주목할|이것이 바로' proposal README.md mesh/README.md docs/*.md media/explainer/subtitles-v2.srt
```

첫째 명령, 둘째 명령, 셋째 명령은 일치 0건이다. 넷째 명령은 일치 3곳, 맞은 줄 2개, 파일 1개다. 세 곳은 모두 `docs/README.md` 9행(글자 1, 앵커 1)과 16행(제목 1)의 `한눈에`다.

## 집계에서 뺀 구간

### 코드 블록

펜스 줄은 문장 제안에서 뺀다. 이유: 실행 예와 설정 조각이고, 기획 문장이 아니다. `rg`가 펜스 안까지 봤고, 위 네 명령의 일치는 펜스 밖에만 있다. 펜스 안에서 뺀 건수는 0이다.

| 파일 | 펜스 구간 (시작-끝, 울타리 줄 포함) | 펜스 줄 |
| --- | --- | ---: |
| `README.md` | 11-19, 35-38 | 13 |
| `mesh/README.md` | 12-19, 25-42, 63-69, 73-85, 106-118 | 59 |
| `docs/README.md` | 56-58, 62-72, 94-98, 108-111, 115-120, 124-129 | 35 |
| `docs/builder.md` | 47-50, 54-56, 58-61, 67-69, 71-76, 80-85, 91-93, 97-99, 103-105, 111-113, 117-122, 126-132 | 51 |
| `docs/demo-api.md` | 45-47, 99-130, 144-149, 153-157, 165-171, 175-192, 204-206, 216-218, 231-235, 252-260, 273-302, 371-382, 386-396, 421-425, 447-468, 472-477, 489-493, 570-579 | 192 |
| `docs/freeze-checklist.md` | 7-10 | 4 |

나머지 9개 파일은 펜스가 없다. 인라인 코드는 코드 블록으로 보지 않았다. 인라인 코드 안에도 위 명령의 일치는 없다.

### 심사 공고 원문

아래 `「」` 안은 공모전 페이지·규칙·소개에서 옮긴 문구다. 이유: 인용 원문이라 문체 제안 대상이 아니다. 각 구간 안의 검색 일치는 0건이다. 같은 줄의 `「」` 밖은 본문으로 봤고, 그곳에도 수정 제안이 없다.

| 파일:줄 | 원문 구간 | 제외 이유 |
| --- | --- | --- |
| `proposal/00_toc.md:21` | `「PDF (제공 양식)」` | 전용 페이지가 적은 양식 이름 |
| `proposal/00_toc.md:22` | `「기획(제안)서 양식과 설명회 영상은 공지에 올립니다.」` | 같은 페이지 안내 문구 |
| `proposal/00_toc.md:23` | `「[안내] 참가 신청 마감 임박」` | 같은 페이지 팝업 제목 |
| `proposal/00_toc.md:24` | `「기획(제안)서 양식은 공모전 전용 페이지 상에서 공지를 확인해 주세요.」` | 대회 규칙 페이지 문구 |
| `proposal/00_toc.md:25` | `「서식은 공모전 전용 페이지 참고」` | 대회 소개 페이지 문구 |
| `proposal/00_toc.md:65` | `「사용한 에이전트·MCP, 모델·도구」` | 공고가 요구한다고 적은 항목 이름 |
| `docs/proposal-evidence-gaps.md:60` | `proposal/00_toc.md:65`의 같은 `「사용한 에이전트·MCP, 모델·도구」` | 위 공고 문구를 근거 표가 다시 옮긴 칸 |

`proposal/00_toc.md:47`의 `「연결 정보」`와 `docs/proposal-evidence-gaps.md:51`의 같은 말은 제출란 이름이다. 검색 일치는 0건이고, 수정 제안은 없다.

## 집계에 넣지 않은 근접 표기

아래 말은 네 명령의 일치 목록에 없거나, 등급·구조·범위의 이름이라 수정 제안을 만들지 않는다.

| 파일:줄 | 보이는 말 | 둔 이유 |
| --- | --- | --- |
| `proposal/01_problem.md:75` | 빈틈 | 간격을 닫는다는 문장이다. 넷째 명령의 단어와 다르다. |
| `proposal/02_impl_status.md:196` | 완전체 | 상시 규칙 편집기 묶음의 이름이다. |
| `proposal/02_impl_status.md:199` | 완전 교체 | 드라이버를 통째로 바꾸는 범위다. |
| `docs/proposal-evidence-gaps.md:307` | 완전체 | 196행을 근거 표가 옮긴 칸 |
| `docs/proposal-evidence-gaps.md:308` | 완전체 | 196행을 근거 표가 옮긴 칸 |
| `docs/proposal-evidence-gaps.md:309` | 완전체 | 196행을 근거 표가 옮긴 칸 |
| `docs/proposal-evidence-gaps.md:314` | 완전 교체 | 199행을 근거 표가 옮긴 칸 |
| `docs/proposal-evidence-gaps.md:315` | 완전 교체 | 199행을 근거 표가 옮긴 칸 |
| `proposal/02_impl_status.md:263` | 가장 높음, 가장 낮음 | VAPE와 이번 출품의 등급 순서 |
| `proposal/02_impl_status.md:265` | 가장 낮음, 가장 높음 | 같은 표의 등급 순서 |
| `docs/glossary.md:65` | 가장 높다 | `L3_PRIVATE`의 등급 순서 |
| `docs/glossary.md:67` | 가장 낮다 | `L1_TEAM`의 등급 순서 |
| `docs/README.md:27` | 가장 높고, 가장 낮다 | 같은 등급 순서 |
| `docs/README.md:10` | 핵심 기능 | 목차 항목. 넷째 명령의 `핵심은`과 다르다. |
| `docs/README.md:22` | 핵심 기능 | 같은 절의 제목 |
| `mesh/README.md:56` | 최상위 | JSON 필드의 위치 |
| `docs/README.md:88` | 최상위 | 저장소 트리의 맨 위 경로 |
| `docs/demo-api.md:71` | 최상위 | 응답 JSON 키의 위치 |
| `docs/demo-api.md:313` | 최상위 | 인자 JSON 키의 위치 |
| `docs/demo-api.md:557` | 최상위 | `ui-demo` JSON 키의 위치 |
| `docs/demo-api.md:564` | 최상위 | 시나리오 JSON 키의 위치 |

## 이번 글롭 밖의 확인

`docs/*.md`는 `docs/` 직속만 포함한다. `docs/design` 다섯 파일과 `docs/release-notes/r14.md`를 같은 네 명령으로 따로 봤고 일치 0건이다. 위 15개 파일의 건수에는 넣지 않는다.

`media/explainer/script-v2.md`는 자막 파일이 아니다. 자막 파일은 `media/explainer/subtitles-v2.srt` 하나다. 대본 148행은 금지 표현을 나열하고 검색 0건이라고 적은 점검 문장이다. 15개 파일의 건수에는 넣지 않는다.
