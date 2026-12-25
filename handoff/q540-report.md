보안 감사 대상

- `docs/builder.md`의 배포 당일 점검 절에서 절차서 상대 링크와 `deploy/endpoint_check.py` 실행 예시를 확인한다. 점검 주소는 `--base`에 지정하고 데모 표면에는 `--surface demo`를 사용한다.
- `README.md`의 빌더 점검 안내에서 같은 절차서로 연결되는 상대 링크 한 줄을 확인한다. 기준 트리에 `docs/deploy.md`가 없어 README에 추가했다.
- `handoff/q540-report.md`에 기준 커밋과 검증 결과를 기록한다.

작업 시작 시 `wt-r21`의 HEAD와 `feat/r21-multihost`의 팁은 `09068e308e6a749feb67c44861b6fcb45cd580e0`이었다. 기준 커밋은 `21e0aaf`를 포함한다. 동결일은 2026-12-09다. (속성 ID 없음)

- 두 상대 링크가 실제 `docs/builder-endpoint-runbook.md` 파일로 연결됨을 확인했다.
- `test_design_docs_property_refs.py`, `test_docs_property_ids_defined.py`, `test_proposal_toc_links.py`, `test_doc_roots_are_pinned.py`를 지정된 가상환경에서 `-q -n 4`로 실행해 통과했다.
- `scripts/ci_gate.sh --only pytest`는 1481건 통과, 1건 건너뜀, 실패와 오류 0건으로 통과했다.
- 문서 링크와 실행 예시 추가는 변이 검사 대상에 해당하지 않는다.

문서 변경 커밋은 `d15b2824d6cc15b417b1b407429268489f8104d9`이다.
