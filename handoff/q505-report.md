보안 감사 대상

## 변경 파일

- `handoff/memory-split/rehearsal-m3-m8.md`
- `handoff/q505-report.md`

코드, 시험, 픽스처, `scripts/scenario_roots.json`은 그대로다.

## 감사 지점

작업 시작 때 `integration/r21` HEAD는 `01c106b22a286ce7468aa23ea50fb05c5d60d570`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q505`, 브랜치는 `q505-rehearsal-m3-m8`이다. push하지 않았다.

[리허설 기록](memory-split/rehearsal-m3-m8.md)은 M3(`a2_decision`), M5(`b1_handoff`), M7(`b4_care`), M8(`b5_notice`)을 저장소 루트에서 다음 꼴로 각각 두 번 실행한 결과다.

```bash
PYTHONPATH=gateway:. /home/box/gate-venv-t/bin/python -c 'from mesh.scenarios import <모듈>; <모듈>.run(...)'
```

시드는 42이고 런 ID는 `m3`, `m5`, `m7`, `m8`이다. 1차와 2차의 노드 감사 루트는 서로 같고 `scripts/scenario_roots.json`의 해당 런과 같다. M3은 수락 루트 4개와 `reject/` 루트 4개를 함께 대조했다. M8은 메시 `gateway`와 `checks.gateway_audit_root`(핀 이름 `gateway-send`)를 따로 대조했다. M7·M8의 private-B 루트 앞 8자리는 `00000000`이고 핀과 같다. `mesh-run-<런>.json` 바이트는 1차, 2차, `web/mesh/fixtures/<런>-state.json`이 같다. 어긋난 루트는 없다.

`/home/box/gate-venv-t/bin/python scripts/ci_scenario_roots.py`를 한 번 실행했다. 종료 코드는 0이고 stderr는 비어 있다. stdout은 M3, M4, M5, M6, M7, M8, B3, B3-x402가 모두 `감사 루트 일치`다.

메모리 지도는 `/home/box/gate-venv-t/bin/python web/mesh/server.py --run <런>`으로 런마다 한 프로세스씩 띄웠다. `--run`은 픽스처 JSON을 읽는다. `/api/state`와 `/`는 네 런 모두 200이다. PID는 M3 `1164931`, M5 `1164973`, M7 `1165011`, M8 `1165051`이고, 확인 뒤 그 PID만 종료했다. 종료 뒤 `kill -0`은 실패했다.

순서표는 A2 화면에서 `checks.outcome`을 확대하라고 한다. 그 값은 수락 반복 성사, 거절 반복 불성사다. 지도 하단 검증 목록은 병원 언급과 감사 체인이고 `checks.outcome`은 그 목록에 없다. 회의 띠는 `reply-tue-1500`을 본다. M3 공용 키는 `decision-tue-1500-a`, `decision-tue-1500-b`다. `web/mesh/static/memory_map.js`는 수정하지 않았다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 같은 시드 두 번 실행의 감사 루트 일치는 위 여덟 번 실행과 `scripts/ci_scenario_roots.py`로 확인했다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험의 기대값은 변경하지 않았다. `gateway/gateway` 제품 코드 변경이 없다. `handoff/hr/mutlock2.sh`는 실행하지 않았다. 코드·시험 변경이 없어 `pytest`와 `scripts/ci_gate.sh --only pytest`도 실행하지 않았다.

리허설 기록 커밋은 `90a009193e1bafa73c696310b27e3925d1f6ff03`이다.
