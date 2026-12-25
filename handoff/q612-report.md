보안 감사 대상

- `web/x402view/tests/test_view.py`에서 기존 단언이 Host 응답, 화면 표시, 감사 루트 재현성 시험에 각각 배치되는지 확인한다.
- `security/properties.md`의 정의 문구와 시험 노드를 확인한다.

작업 시작 시점의 `integration/r21`은 `6282a0362a9b2b23e5841b12387804359aed6a58`이다. `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `787101640f838e22980512fb78e5495552ef1650`이다.

작업 기준에는 q608의 시험 이름 정정이 아직 들어오지 않아 Host 응답 시험에 q608에서 정정한 이름을 적용했다. 화면 표시와 감사 루트 재현성에 기존 단언을 옮겼다. 두 정의 행의 문구는 README와 같다.

변경 커밋은 `622d773d4218cc466499a2e76da2db9e4a913990`이다. 제품 코드 변경이 없어 변이 검사는 필요 없다.

- 가상 환경에서 `PYTHONPATH=gateway:. python -m pytest web/x402view/tests -q`를 실행해 5건이 통과했다.
- 같은 PYTHONPATH와 `/home/box/gate-venv-t/bin/python`으로 화면 시험과 `gateway/tests/test_docs_property_ids_defined.py`, `gateway/tests/test_design_docs_property_refs.py`를 `-q -n 4`로 실행해 종료 코드 0을 확인했다.
- `rg -n 'LIVE-P36[12]' security/properties.md`에서 정의 행 두 개를 확인했다. `rg -o '^\| (LIVE-P[0-9a-z-]+) \|' security/properties.md | sort | uniq -d`의 출력은 비어 있었다.
- 기존 단언의 구문과 기대값이 일치함을 확인했다. M1 18단계 감사 루트와 공식 S1~S3 핀을 보존했다.
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`가 통과했다. 1508건이 통과했고 1건을 건너뛰었다.
