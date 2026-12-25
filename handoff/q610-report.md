보안 감사 대상

# q610 재녹화 장면 09~11 준비 상태 점검

## 변경 파일

- `handoff/rerecord-readiness-0911.md` (추가, 커밋 `8c860d7`)
- `handoff/q610-report.md` (이 보고서. 초안 커밋 `777e66a`, 최종본은 `8c860d7` 다음 커밋)

다른 파일은 바꾸지 않았다. `git diff --name-only 18bf70b..HEAD`의 출력은 위 두 파일이다.

## 감사자가 볼 지점

- 제품 코드, 시험, `security/properties.md`, 픽스처, 핀은 바뀌지 않았다. 인증 설정과 시크릿 경로는 읽지 않았다.
- 점검하면서 `web/chat/server.py --help`를 `timeout 20`으로 실행했다. 이 스크립트는 인자를 읽지 않고 127.0.0.1:8766에 서버를 띄운다. timeout이 그 프로세스를 끝냈다(종료 코드 124). 이후 8766 listen과 `web/chat/server.py` 프로세스가 남아 있지 않음을 `ss`, `pgrep`로 확인했다. 다른 프로세스는 종료하지 않았다.
- 시트의 '막힘' 열에 적은 대체 경로는 제안이다. 해당 파일은 고치지 않았다.

## 기준

- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `18bf70bc26e07624a5915b2942e4fc91f40e3593`. 작업 시작 때 `integration/r21`도 같은 커밋이고 `feat/r21-multihost`의 `18bf70b`와 같다.
- 작업 사본 `/workspace/kakao-gateway/wt-q610`, 브랜치 `q610-rerecord-readiness-0911`. push하지 않았다.
- 근거 표 `handoff/proposal-marks-priority.md`(q600)는 이 기준에 없다. 그 파일은 브랜치 `q600-proposal-marks-report`의 커밋 `6b62689`에만 있고, 장면 09~11 항목이 없다.

## 결과 요약

| 장면 | 경로 확인 | 명령 확인 | 막힘 |
| --- | --- | --- | --- |
| 09 | 모두 있음 | `mesh.run_demo --help` 0, 블록 `bash -n` 통과 | 채팅 서버에 `--help`가 없음. 기존 녹화 포트 18861과 지시서 포트 8766이 다름 |
| 10 | 09와 같음 | 09와 같음 | 09와 같음. split 단계 목록이 순서표(13, 18)와 자막(8, 16)에서 다름 |
| 11 | `media/explainer/tools/scenes_v2.py` 없음. 나머지와 HTML·PNG 10개는 있음 | `mesh.run_demo`, `mesh.verify_audit --help` 0, 블록 두 개 `bash -n` 통과 | 조립 스크립트가 저장소 밖에만 있음. 순서표 감사 행이 B3 결과 파일 두 개를 요구함 |

순서 대조: 09→10→11의 상대 순서는 순서표와 자막 초안에서 같다. 순서표는 10과 11 사이에 행 15개를 두고, mesh-term PNG를 M1 행에 배정하며, 장면 11에 B3 감사 루트를 넣는다. 자막 초안은 mesh-term 문장을 장면 11에 두고 B3 줄이 없다. 자세한 내용은 시트에 있다.

## 시험

- 새 시험은 넣지 않았다. 문서 한 장만 바뀌었으므로 속성 ID나 재현성에 묶을 대상이 없다. 속성 ID는 (속성 ID 없음)이다. `security/properties.md`는 바꾸지 않았다.
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`: 종료 코드 0, 117개 통과.
- M1 18단계 감사 루트, S1~S3 핀, 기존 시험의 기대값은 바뀌지 않았다. 감사 루트를 다시 계산하지는 않았다.
- 제품 코드 `gateway/gateway`를 바꾸지 않았으므로 변이 검사(`handoff/hr/mutlock2.sh`)는 필요 없다. 실행하지 않았다.
- 전체 `scripts/ci_gate.sh --only pytest`는 실행하지 않았다. 변경이 handoff 문서뿐이고, 문서를 읽는 시험 두 개는 위에서 통과했다.
