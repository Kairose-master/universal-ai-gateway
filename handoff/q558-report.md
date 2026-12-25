보안 감사 대상

## 변경 파일

- `handoff/memory-split/rehearsal-freeze-dryrun.md`
- `handoff/q558-report.md`

코드, 시험, 픽스처, `scripts/scenario_roots.json`, `security/properties.md`는 그대로다.

## 감사 지점

작업 시작 때 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD` 결과는 `c14071c36472516f55444cd0cb4721004f4c8114`이다. 이 값은 작업 시작 때의 `integration/r21` HEAD이고 `feat/r21-multihost`와 같다. 작업 사본은 `/workspace/kakao-gateway/wt-q558`, 브랜치는 `q558-rehearsal-freeze-dryrun`이다. push하지 않았다.

[리허설 기록](memory-split/rehearsal-freeze-dryrun.md)은 `docs/freeze-checklist.md` 명령 표 13행을 저장소 루트에서 순서대로 실행한 결과다. 종료 코드는 0이다. 실행 시작은 2026-12-04 03:40:14 +0900이고 종료는 2026-12-04 03:51:49 +0900이다. 변이 검사 명령은 실행하지 않았다.

감사자가 볼 차이:

- 14행과 28행. q531 기록은 공백 25개이고 `LIVE-P` 20개, `P` 5개이다. 이번 1행 출력은 `LIVE-P` 24개, `P` 5개, 합 29개이다. 중복은 0건이다.
- 19행. 점검표 해시는 `7c3166131f6b5b6043075a6f5cf0b16b59702662`이다. 6행 출력의 `expected`와 `actual`은 `7a42755f8d7cf4df1dc6b571c8a170b0ea238aa7`로 같다.
- 24행. 점검표는 1,480건 통과, 1건 건너뜀이다. 11행 값은 `1487 passed, 0 failed, 1 skipped, 0 errors`이다.
- 32행. `handoff/hr/mutlock2.sh`는 이 커밋에 없다. 5행 출력이 비어 변이 검사는 필요하지 않다. `handoff/hr/mutlock2.sh`는 실행하지 않았다.

M1 18단계 시험 2건, S1~S3 `ROOTS 3/3 match`, M9, 등록 시나리오 12개 런은 핀과 같았다. 기대값은 바꾸지 않았다. 12행은 `DONE OVERALL=PASS`이고 그 직후 `git status --porcelain`은 비어 있다.

속성 ID는 (속성 ID 없음)이다. 새 시험은 없다. `security/properties.md`는 수정 범위 밖이라 정의 행을 추가하지 않았다. 11행에서 `scripts/ci_gate.sh --only pytest`를 실행했다. 코드와 시험 파일을 바꾸지 않아 그 명령을 한 번 더 실행하지 않았다.

리허설 기록 커밋은 `db4bc2065f3577a4a1f5cac66181feb808d72b72`이다.
