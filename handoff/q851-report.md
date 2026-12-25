보안 감사 대상

- `web/harness/tests/test_audit_view.py`에서 실제 19단계 실행의 공개 감사 단계와 표의 세 번째 열을 대조한다. 감사자는 노드와 seq의 연결, 허용·거부 행의 범위, 표 표시 단언의 예상 실패를 확인한다.
- `security/properties.md`에 `LIVE-P697`을 정의하고 공개 단계 검사와 표시 검사 노드를 연결한다. 속성 ID는 (속성 ID 없음)이다.
- `handoff/q851-report.md`에 기준, 재현 결과, 시험 명령과 커밋을 기록한다.

## 기준

- 작업 시작 시 `integration/r21`은 `66c7e54a4c80e57707c178f7e061e537c75725c4`이며 `f10a873`을 포함한다.
- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 값은 `5d190a7f9acc2e80f9fac4860409abcb75620370`이다.
- q844 작업 사본의 HEAD는 `faae2009`다. 병합 커밋 `a351d920`은 `feat/r21-multihost`에 있고 작업 시작 시 `integration/r21`에는 들어오지 않았다.
- 동결일은 2026-12-09다.

## 실제 실행 결과

시드 42로 실제 `RunStore`와 `handle`을 통해 세 주인의 어댑터를 꽂고 19단계를 완료했다. 감사 체인 검증은 통과했고 교차 연결은 17건이었다. `/plaza/api/presentation`의 `audit_steps`는 `/plaza/api/audit`의 55행 모두에 대해 노드와 seq로 단계 번호를 제공했다. 같은 응답을 기준 작업 사본과 q844 작업 사본의 실제 감사 표 렌더러에 넣어 55행의 단계 열이 같은 것을 확인했다.

| 판정 | 감사 행 | 공개 단계 번호 있음 | 번호 일치 | 기록 없음 |
| --- | ---: | ---: | ---: | ---: |
| 허용 | 44 | 44 | 2 | 42 |
| 거부 | 4 | 4 | 3 | 1 |
| 대기 | 7 | 7 | 0 | 7 |
| 합계 | 55 | 55 | 5 | 50 |

| 거부 행 | 공개 단계 | 사유 | 단계 열 |
| --- | ---: | --- | --- |
| gateway seq 22 | 15 | `missing_owner_signature` | 15 |
| gateway seq 26 | 17 | `no_write_down` | 17 |
| gateway seq 28 | 18 | `no_write_down` | 18 |
| shared seq 8 | 19 | `not_owner` | 기록 없음 |

감사 표의 `stepLabel`은 동작·판정·사유로 고정 표를 조회한다. 공개 `audit_steps`는 읽지 않는다. q844의 로딩·오류·빈 표 문구 변경 뒤에도 단계 열의 이 동작이 남는다. 후속 화면 작업에서 공개 단계 매핑을 감사 표에 연결하고 `test_live_p697_audit_step_column`의 예상 실패 표시를 해제해야 한다. 대기 행은 집계에 포함했고 이 속성의 표시 검사 대상은 허용·거부 행이다.

공개 기록에 필요한 단계 번호가 이미 있으므로 기록 모듈과 화면 파일에 수정 사항이 없다. 실제 AI 실행 및 UI 13건의 다른 항목은 q851의 단계 열 범위 밖이다.

## 확인

재현 명령은 작업 사본 루트에서 실행한다. `--runxfail` 없이 실행하면 공개 단계 시험이 통과하고 표시 단언은 예상 실패로 기록된다. `--runxfail`을 주면 허용 42행과 거부 1행의 표시 차이가 실패로 드러난다.

```bash
export PYTHONPATH="$PWD/gateway:$PWD"
PY=/home/box/gate-venv-t/bin/python
"$PY" -m pytest web/harness/tests/test_audit_view.py -k p697 -q -n 2 --runxfail
"$PY" -m pytest web/harness/tests/test_audit_view.py::test_live_p598_node_roots_hex16 -q -n 2 --runxfail
"$PY" scripts/harness_plaza_pin_check.py
```

- 감사 표 시험, 속성 문서 검사 두 파일, M1 핀 검사와 공식 S1~S3 실행 검사를 한 묶음으로 `-n 2`에서 실행했다. 131건 통과, 예상 실패 2건이다. 예상 실패는 q851 단계 열과 기존 q750 노드 루트 접두사 결함이다.
- 재현 모드 2주인과 3주인 핀은 모두 일치했다. 같은 시드의 감사 응답 바이트 비교에는 기존 `test_live_p598_same_seed_same_roots`를 사용했다. M1 18단계 루트와 공식 S1~S3 q94 루트 검사를 통과했다.
- 제품 코드 변경이 없으므로 변이 검사 대상이 없다. 전체 게이트와 변이 검사는 실행하지 않았다. 작업 임시 디렉터리를 정리하고 이 작업에서 띄운 `mesh.node`가 남아 있지 않음을 확인했다.

## 커밋

- 초안 `07dcc89dae49e6e7e74de6e64b612473adb7e7ab`
- 속성 정의와 시험 `67e8fe781a235778e871c9b4411edd5548d936ae`
- 공개 단계 시험과 표 표시 단언 분리 `30b9382833b1577d71d0a054ddf9ad02d0668d9c`
