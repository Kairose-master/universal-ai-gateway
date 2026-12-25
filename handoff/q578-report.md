보안 감사 대상

- `handoff/memory-split/scene-png-pairs.md`에 `media/explainer/scenes-v2` 파일 10개의 쌍, `git log -1` 마지막 커밋, HTML에서 뽑은 루트 접두사·단계 수·레코드 수, PNG에서 읽은 같은 문자를 적는다.
- `handoff/q578-report.md`에 작업 기준과 검증 결과를 기록한다.

감사자가 봐야 할 지점:

1. 장면 파일은 HTML 5개와 PNG 5개다. 표에 10개가 있다. HTML만 있는 파일은 없고 PNG만 있는 파일은 없다.
2. HTML 마지막 커밋은 `df684e05893de095742e55bc0075ad828f023ac7`(q488, 2026-12-04T00:06:02+09:00)이다. PNG 마지막 커밋은 `3c147044eae6f7994771c190e09d25127de89a64`(q523, 2026-12-04T02:37:49+09:00)이다. PNG 커밋이 HTML 커밋의 자손이고, 그 뒤로 이 디렉터리 변경은 없다.
3. PNG 다섯 장을 Read로 열어 루트 접두사, 단계 수, 레코드 수를 HTML과 비교했다. 다섯 쌍이 같다. 값이 다른 파일은 없다. `mesh-term-1.png`와 `mesh-term-2.png`의 SHA-256은 `643806f4a546f6a848a33c48db4f9c44d1ead130ceaf07a0c3e59472f8d75212`로 같다.
4. HTML과 PNG 바이트는 고치지 않았다. README.md, mesh/README.md, proposal, mesh/scenarios, scripts/ci_scenario_roots.py, web/x402view, .github/workflows/deploy-smoke.yml, docs/README.md도 고치지 않았다.
5. 속성 ID는 (속성 ID 없음)이다. 새 시험을 두지 않아 `security/properties.md`는 기준 커밋 그대로다. M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다.

## 기준

작업 시작 시 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 `a4ff42c906a9e6bad19b13581df8ade57e5b05e3`이다. 그 시점의 `integration/r21`과 `feat/r21-multihost`도 이 커밋이다. 제목은 `Repin the P23 tree after merging q560 to q572`이다. `96d01be54075a2b546e76d319bf43621304506d5`의 자손이다. 작업 사본은 `/workspace/kakao-gateway/wt-q578`이고 브랜치는 `q578-scene-png-pairs`이다. 동결은 2026-12-09이다. push하지 않았다.

수정한 수용 파일은 `handoff/memory-split/scene-png-pairs.md` 한 개이다.

## 시험

제품 코드와 시험을 수정하지 않았다. 시나리오 시험을 새로 두지 않았다.

- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`는 종료 코드 0이다. 수집은 117건이고 실패는 없다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python GATE_VENV=/home/box/gate-venv-t GATE_OUT=/tmp/q578-pytest scripts/ci_gate.sh --only pytest`는 OVERALL FAIL이다. pytest 로그는 `2 failed, 1501 passed, 1 skipped, 29 xfailed in 36.81s`이다. 실패는 `gateway/tests/test_scenario_roots.py::test_live_p204_scenario_root_pins_cover_run_list`와 `gateway/tests/test_readme_run_list.py::test_live_p462_readme_run_list`이다. 둘 다 기준 커밋의 깨끗한 작업 트리에서 나왔고, 빠진 런은 `M9-2owner`이다. 이번 변경은 README, 시나리오 핀, 시험 기대값을 건드리지 않는다. 기대값을 고치지 않았다.
- M1 18단계 감사 루트와 공식 S1~S3 핀의 기대값은 바꾸지 않았다. 그 핀을 보는 시험은 위 pytest에서 통과했다.
- `gateway/gateway` 제품 코드를 바꾸지 않았다. 변이 검사 `handoff/hr/mutlock2.sh`는 필요 없어 실행하지 않았다.

## 커밋

점검 본문 커밋은 `97e9e84b41ea8f96872eb1a2aaf5dcd14b6d62f5`이다. 이 SHA 기록은 그 다음 커밋이다. push하지 않았다.
