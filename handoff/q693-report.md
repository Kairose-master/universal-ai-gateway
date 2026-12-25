보안 감사 대상

- `handoff/builder-deploy-checklist.md`의 사전 준비, 환경 점검, 기동, 엔드포인트 점검, 스모크, 되돌림 순서와 각 항목의 명령, 기대 출력, 실패 시 조치를 본다.
- `handoff/builder-deploy-checklist-run.md`의 종료 코드와 출력 표를 본다. 1.7, 1.8, 6.2는 미실행이다.
- `deploy/BUILDER.md`의 `BUILDER_PORT` 행만 본다. 기본값 `8765`는 그대로다.
- 이 보고서의 기준 커밋, 시험 결과, 변이 검사 필요 여부를 본다.

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`의 결과는 `c81927ba7988d412880feb91f3fd87dd69fa599f`이다. 작업 사본의 분기점은 같은 시각의 `integration/r21` `a3620f2b4853bf1e0577512307dc5e5597335ebc`이다. 이 커밋은 `feat/r21-multihost`의 `f10a873` 이후이다. 브랜치는 `q693-builder-deploy-checklist`이다. 작업 사본은 `/workspace/kakao-gateway/wt-q693`이다. 동결일은 2026-12-09이다.

## 변경 파일

- `handoff/builder-deploy-checklist.md`
- `handoff/builder-deploy-checklist-run.md`
- `deploy/BUILDER.md`
- `handoff/q693-report.md`

제품 코드, 시험, `security/properties.md`는 바꾸지 않았다. 속성 ID는 (속성 ID 없음)이다. `handoff/`는 `gateway/tests/test_docs_property_ids_defined.py`와 `gateway/tests/test_design_docs_property_refs.py`의 검사 대상 밖이다.

## 실행

배포 스크립트와 계정 연결은 실행하지 않았다. `deploy/deploy.sh` 1–13행은 파일 열람으로 대조했다. 11–13행은 `DRY RUN:` 문자열을 출력하고 `docker`를 호출하지 않는다.

로컬 항목은 `/tmp/q693-run`과 `127.0.0.1`에서 실행했다. 환경 점검과 기동, 엔드포인트 점검은 19011, 19013, 19021, 19022를 썼다. `deploy/smoke_local.py`는 빈 포트를 스스로 고르며 이번 실행은 46185와 51957이었다. 종료한 PID는 3556043, 3556087, 3556098, 3556191, 3556201이다. 스모크 자식 3556302, 3556360은 스크립트가 종료했다. 끝난 뒤 `deploy.builder_app` 프로세스는 없다.

S1, seed 42를 두 번 호출한 감사 루트는 같았고 `equal=True`이다. 앞 16자는 `27183bff058e6df3`이다. S2는 `5a57d162134cb289`, S3는 `3f48bae765900949`이다. 같은 시드의 시험은 `deploy/tests/test_endpoint_check.py::test_live_p395_same_seed_repeats_audit_root` 한 건이고 `1 passed in 1.40s`이다.

`scripts/ci_gate.sh --only pytest`는 `1609 passed, 0 failed, 1 skipped, 0 errors`, `pytest PASS`, `OVERALL: PASS`, 66초이다. 변이 단계는 `SKIP`이다.

## 문서

`BUILDER_PORT`를 19021과 19022로 두면 프로세스가 그 포트로 받았다. `deploy/BUILDER.md`의 그 행은 값을 바꾸지 않는다고 적혀 있었다. 설명만 고쳤다. 프로세스는 설정값을 받고, 컨테이너에서는 이미지 `HEALTHCHECK`가 8765를 보므로 8765로 둔다. 기본값 숫자는 8765이다. 그 외 환경 점검, 엔드포인트, 스모크, Dockerfile의 이미지 값과 `HEALTHCHECK` 문장은 실측 및 파일 열람과 같다.

M1 18단계 감사 루트, 공식 S1~S3 핀, 기존 시험 기대값은 바꾸지 않았다. `gateway/gateway` 차이가 없으므로 변이 검사는 필요하지 않다. `ci_gate.sh`의 mutants 단계, `run_mutants.py`, `ci_mutants_sharded.py`는 실행하지 않았다. 실행이 필요해지면 통합 담당이 `handoff/hr/mutlock2.sh --shards 3`으로 한다.

## 커밋

초안은 `c73e40dacc352861e3d974effb9d6814c85777ea`이다. 체크리스트는 `3d36fcf24a7994ae99a3f8a8aabfa4fb442724c6`이다. `BUILDER_PORT` 행은 `b28ebf16aea8db8da7545bd30f7ca2079f1b7ecb`이다. 기대 출력 수정은 `0a62c446e1e6b49e266318e625239b494d5b4850`이다. 실측 기록은 `c77f2f16a9a2d5fa631c272558bb728f771a62c6`이다. 이 보고서를 담은 커밋은 `6e768d65897a7b239e57562cdb32ea7a2521930a`이다.
