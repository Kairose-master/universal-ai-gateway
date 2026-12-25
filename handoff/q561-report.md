보안 감사 대상

- `proposal/01_problem.md`의 문장 끝에 근거와 확인 표기를 붙였다. 감사자는 표의 현재 위치에서 근거가 주장을 뒷받침하는 범위와 추가 표기를 확인한다.
- `handoff/q561-report.md`에 근거 없음 66행의 현재 위치와 처리 결과를 기록했다. 감사자는 q511 원본 행 번호와 처리 결과를 대조한다.

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `969ac2fbe23dbc3e8be3b6b38842aa622bfca865`다. 작업 사본을 만든 `feat/r21-multihost`의 팁도 같은 커밋이며 `c14071c`를 포함한다. 동결일은 2026-12-09다.

## 행별 처리

행 번호는 `docs/proposal-evidence-gaps.md`가 인용한 q511 원본의 줄 번호다. q518(`fcc6463`)과 q537(`727eea1`)의 변경을 대조했다. q518에서 원문을 다시 쓴 10행은 ‘이미 처리’로 기록했다. 여기에는 `proposal/03_scenario_matrix.md`의 3행이 모두 포함된다. q518이 문단 끝에 공통 확인 문구를 덧붙였을 때 원래 주장이 그대로인 행에는 해당 문장에 직접 표기했다. q537의 문제 정의 변경은 불일치 662행에 해당한다.

56행에 표기를 추가했다. 로컬 근거 21행, 제출 시 외부 근거 필요 34행, 운영 환경에서 확인 1행이다. 설계 문서는 설계 의도와 범위의 근거로, 시나리오 계약은 픽스처와 검증 조건의 근거로 인용했다.

| q511 행 번호 | 현재 본문 위치 | 부류 | 처리 결과 |
| --- | --- | --- | --- |
| 766 | `proposal/01_problem.md:3` | 서술만 | (제출 시 외부 근거 필요) |
| 767 | `proposal/01_problem.md:5` | 과거 환경 | 이미 처리 (q518). 기준 커밋과 확인 시각을 갱신했다. |
| 768 | `proposal/01_problem.md:6` | 서술만 | (`proposal/01_problem.md` 제목) |
| 769 | `proposal/01_problem.md:6` | 서술만 | (제출 시 외부 근거 필요) |
| 770 | `proposal/01_problem.md:7` | 서술만 | (`plan.md` 2절·13–15절) |
| 771 | `proposal/01_problem.md:7` | 서술만 | (`plan.md` 15절) |
| 772 | `proposal/01_problem.md:9` | 서술만 | (제출 시 외부 근거 필요) |
| 773 | `proposal/01_problem.md:15` | 서술만 | (`plan.md` 2절의 문제 정의) |
| 774 | `proposal/01_problem.md:15` | 서술만 | (`plan.md` 2절) |
| 775 | `proposal/01_problem.md:15` | 서술만 | (`plan.md` 2절의 설계 범위) |
| 776 | `proposal/01_problem.md:21` | 서술만 | (`plan.md` 2절) |
| 777 | `proposal/01_problem.md:21` | 서술만 | (제출 시 외부 근거 필요) |
| 778 | `proposal/01_problem.md:21` | 서술만 | (제출 시 외부 근거 필요) |
| 779 | `proposal/01_problem.md:21` | 서술만 | (제출 시 외부 근거 필요) |
| 780 | `proposal/01_problem.md:21` | 서술만 | (제출 시 외부 근거 필요) |
| 781 | `proposal/01_problem.md:25` | 서술만 | (`plan.md` 2절) |
| 782 | `proposal/01_problem.md:25` | 서술만 | (`plan.md` 2절의 설계 범위) |
| 783 | `proposal/01_problem.md:27` | 서술만 | (`proposal/01_problem.md` 6절) |
| 784 | `proposal/01_problem.md:27` | 외부 운영 | 이미 처리 (q518). 국내 이용 실태를 확인할 항목으로 다시 썼다. |
| 785 | `proposal/01_problem.md:37` | 서술만 | (제출 시 외부 근거 필요) |
| 786 | `proposal/01_problem.md:37` | 서술만 | (제출 시 외부 근거 필요) |
| 787 | `proposal/01_problem.md:37` | 서술만 | (`gateway/docs/contract.md`의 S1 픽스처) |
| 788 | `proposal/01_problem.md:37` | 서술만 | (`gateway/docs/contract.md`의 S1 픽스처) |
| 789 | `proposal/01_problem.md:37` | 서술만 | (제출 시 외부 근거 필요) |
| 790 | `proposal/01_problem.md:37` | 서술만 | (제출 시 외부 근거 필요) |
| 791 | `proposal/01_problem.md:43` | 서술만 | (제출 시 외부 근거 필요) |
| 792 | `proposal/01_problem.md:43` | 서술만 | (`gateway/docs/contract.md`의 S2 픽스처) |
| 793 | `proposal/01_problem.md:43` | 서술만 | (제출 시 외부 근거 필요) |
| 794 | `proposal/01_problem.md:43` | 서술만 | (제출 시 외부 근거 필요) |
| 795 | `proposal/01_problem.md:49` | 서술만 | (제출 시 외부 근거 필요) |
| 796 | `proposal/01_problem.md:49` | 서술만 | (제출 시 외부 근거 필요) |
| 797 | `proposal/01_problem.md:49` | 서술만 | (`gateway/docs/contract.md`의 S3 멱등 계약) |
| 798 | `proposal/01_problem.md:57` | 외부 운영 | (운영 환경에서 확인) |
| 799 | `proposal/01_problem.md:59` | 서술만 | (제출 시 외부 근거 필요) |
| 800 | `proposal/01_problem.md:59` | 서술만 | (제출 시 외부 근거 필요) |
| 801 | `proposal/01_problem.md:59` | 서술만 | (제출 시 외부 근거 필요) |
| 802 | `proposal/01_problem.md:61` | 서술만 | (`plan.md` 2절) |
| 803 | `proposal/01_problem.md:61` | 서술만 | (`plan.md` 2절) |
| 804 | `proposal/01_problem.md:61` | 서술만 | (`plan.md` 2절) |
| 805 | `proposal/01_problem.md:61` | 서술만 | (제출 시 외부 근거 필요) |
| 806 | `proposal/01_problem.md:63` | 서술만 | (제출 시 외부 근거 필요) |
| 807 | `proposal/01_problem.md:63` | 서술만 | (제출 시 외부 근거 필요) |
| 808 | `proposal/01_problem.md:63` | 서술만 | (제출 시 외부 근거 필요) |
| 809 | `proposal/01_problem.md:65` | 서술만 | (제출 시 외부 근거 필요) |
| 810 | `proposal/01_problem.md:65` | 서술만 | (`plan.md` 2절) |
| 811 | `proposal/01_problem.md:67` | 서술만 | (제출 시 외부 근거 필요) |
| 812 | `proposal/01_problem.md:67` | 서술만 | (제출 시 외부 근거 필요) |
| 813 | `proposal/01_problem.md:67` | 서술만 | (`proposal/01_problem.md` 6절) |
| 814 | `proposal/01_problem.md:67` | 서술만 | (`plan.md` 2절) |
| 815 | `proposal/01_problem.md:67` | 서술만 | (제출 시 외부 근거 필요) |
| 816 | `proposal/01_problem.md:69` | 서술만 | (`proposal/01_problem.md` 6절) |
| 817 | `proposal/01_problem.md:69` | 외부 운영 | 이미 처리 (q518). 공개 통계와 승인 행동을 확인할 항목으로 다시 썼다. |
| 818 | `proposal/01_problem.md:92` | 서술만 | (제출 시 외부 근거 필요) |
| 819 | `proposal/01_problem.md:93` | 서술만 | (제출 시 외부 근거 필요) |
| 820 | `proposal/01_problem.md:94` | 서술만 | (제출 시 외부 근거 필요) |
| 821 | `proposal/01_problem.md:95` | 서술만 | (제출 시 외부 근거 필요) |
| 822 | `proposal/01_problem.md:96` | 서술만 | (제출 시 외부 근거 필요) |
| 823 | `proposal/01_problem.md:100` | 외부 운영 | 이미 처리 (q518). 국내 이용 실태에 필요한 조사 자료를 명시했다. |
| 824 | `proposal/01_problem.md:101` | 외부 운영 | 이미 처리 (q518). 사고 발생률에 필요한 공개 통계를 명시했다. |
| 825 | `proposal/01_problem.md:102` | 외부 운영 | 이미 처리 (q518). 승인 행동에 필요한 측정 자료를 명시했다. |
| 826 | `proposal/01_problem.md:103` | 서술만 | 이미 처리 (q518). 공식 양식과 제출 안내를 확인할 곳을 명시했다. |
| 827 | `proposal/01_problem.md:105` | 서술만 | (제출 시 외부 근거 필요) |
| 828 | `proposal/01_problem.md:105` | 서술만 | (제출 시 외부 근거 필요) |
| 1052 | `proposal/03_scenario_matrix.md:4` | 과거 환경 | 이미 처리 (q518). 기준 커밋과 공식 감사 루트 확인 기록을 갱신했다. |
| 1053 | `proposal/03_scenario_matrix.md:11` | 서술만 | 이미 처리 (q518). 시험을 한정하는 문구를 공식 판정 대조 설명으로 고쳤다. |
| 1054 | `proposal/03_scenario_matrix.md:76` | 서술만 | 이미 처리 (q518). 로컬 시험과 빌더 연결 확인 항목을 적었다. |

## 검증

- `gateway/tests/test_design_docs_property_refs.py`와 `gateway/tests/test_docs_property_ids_defined.py`를 지정 인터프리터와 `-q -n 4`로 실행해 119개가 통과했다.
- `scripts/ci_gate.sh --only pytest`에서 1501개 통과, 1개 건너뜀을 확인했다.
- 기존 LIVE-P325와 LIVE-P339가 통과했다. M1은 시드 42로 두 번 실행해 노드별 감사 루트를 대조했고, 18단계 핀을 확인했다. `scripts/ci_audit_roots.py`에서 공식 S1~S3 감사 루트 3개가 q94 핀과 일치했다.
- 속성 ID와 시험 추가는 없다 (속성 ID 없음). 문서 변경이므로 변이 검사는 필요하지 않다.

## 커밋

브랜치는 `q561-proposal-problem-gaps`다.

문제 정의 변경 커밋은 `4abec7afcd738038cfdbf10d1a85306d638975f6`다.
