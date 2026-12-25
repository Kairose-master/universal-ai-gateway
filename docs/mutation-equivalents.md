# 동치 변이 기록

검토 기준은 `integration/r21`의 `89f96625ed17a62b45cbcc46801ebb287640a0d1`이다. [샤드 실행기](../scripts/ci_mutants_sharded.py)는 러너의 변이 ID와 [동치 목록](../security/live-regression/mutants/equivalent_mutants.json)을 읽는다. 기본 동치 목록에는 한 건이 있다.

| 변이 ID | 변경 | 판정 근거 | 판정 및 확인 묶음 | 동치를 깨는 입력 검토 |
| --- | --- | --- | --- | --- |
| `N-E8c` | LIVE 결제 보증에서 `Label(label.conf, HIGH, OWNER)`의 기밀성을 `L1_TEAM`으로 고정한다. | 보증 분기에 도달하는 결제의 인자 라벨은 항상 `L1_TEAM`이다. 결제 인자에서 저장소 참조가 제외되고, 결합되는 변수 라벨의 기밀성은 모두 `L1_TEAM`이다. | 동치 목록의 판정 기록은 `security-verdict-r14b`다. [q482](../handoff/q482-report.md#변이)는 4샤드에서 231개 중 230개 검출과 이 변이의 생존을 기록했다. [r22 묶음 3](../handoff/r22-batch3-report.md#게이트)은 3샤드에서 같은 결과와 동치 판정을 기록했다. | 기준 코드의 제품 입력 경로에서 발견하지 못했다. |

## N-E8c 도달 조건

1. [변이 정의](../security/live-regression/mutants/run_mutants.py)는 [`LiveGateway._policy`](../gateway/gateway/live.py#L500)의 보증 라벨 생성문 한 곳을 바꾼다. 보증 목록은 `_check_resolved_args`에서 호출자와 오너가 같은 `gw.payment.create` 노드에 대해서만 채운다. `_endorsement_values`는 보증할 LOW 변수가 `EXTERNAL_LOW`와 다르거나 출처 기록이 없으면 빈 목록을 돌려준다. `_policy`는 비어 있지 않은 목록과 유효한 승인을 요구한다.
2. [`validate_live_ir`](../gateway/gateway/live_plan.py)는 서명 계획의 결제 인자 키를 `amount`, `currency`, `payee`로 고정한다. [`_execute`](../gateway/gateway/enforce.py#L698)는 `_policy`에 도달하기 전에 `_extra_fire_check`에서 호출 인자와 계획 인자의 키 집합이 같은지 검사한다. [`_refs`](../gateway/gateway/enforce.py#L1000)가 읽는 참조 키는 결제의 키 집합에 없다. `ids`를 참조로 읽는 경로는 등록된 외부 도구에 한정된다.
3. `_args_label`은 결제 노드에 바인딩된 변수의 라벨을 결합한다. 제품 코드에서 `variable_labels`에 값을 쓰는 곳은 [`gw.browser.act` 효과 처리](../gateway/gateway/enforce.py#L1243) 한 곳이다. LIVE의 `_external_label`은 `EXTERNAL_LOW`를 반환하며 그 기밀성은 `L1_TEAM`이다. [`join_labels`](../gateway/gateway/labels.py#L26)도 `L1_TEAM`에서 시작하므로 보증 생성문의 `label.conf`는 `L1_TEAM`이다.

변수 라벨 기록자 추가, 결제 인자 키 확장, 호출 인자 키 일치 검사 제거, 정책 호출 경로 추가, `EXTERNAL_LOW` 확인 제거가 있으면 동치 판정을 다시 검토한다.
