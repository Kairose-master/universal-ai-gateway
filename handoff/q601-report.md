보안 감사 대상

# q601 보고서: docs/builder-endpoint-runbook.md 어긋남 수정(후보 2)

## 변경 파일

- `docs/builder-endpoint-runbook.md`: 7행(B3), 14행(B1), 67행(B10)
- `handoff/q601-report.md`: 이 보고서

## 감사자가 봐야 할 지점

- 14행의 호스트 명령은 `--base http://127.0.0.1:8766`이다. `docs/builder.md`의 데모 컨테이너 게시(`-p 127.0.0.1:8766:8765`)와 맞는지 본다. `gateway/gateway/host_check.py`는 Host의 포트를 무시하므로 Host 헤더 `127.0.0.1:8766`도 `127.0.0.1` 허용 목록과 비교된다.
- 14행의 `docker exec` 명령은 이미지 WORKDIR `/app`의 상대 경로 `deploy/endpoint_check.py`를 쓴다. 이미지 Python에는 `deploy/requirements.lock`의 `httpx==0.29.0`이 설치된다.
- 7행은 `deploy/Dockerfile:27`의 COPY 목록을 근거로 한다. 인증, 허용 목록, 제품 코드는 바꾸지 않았다.
- 근거 표는 오류 JSON 위치를 49행으로 적었다. 작업 기준의 해당 문장은 67행 종료 코드 표에 있다. 49행은 `demo` 점검 표의 머리행이다.

## 기준

- 작업 사본: `/workspace/kakao-gateway/wt-q601`, 브랜치 `q601-endpoint-runbook-fix`, 기준 `feat/r21-multihost` `07ce750ff58a013b1134726c1ad4b3c0a2a5db3b`(r22 묶음 8 팁)
- `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`: `07ce750ff58a013b1134726c1ad4b3c0a2a5db3b`. `integration/r21`도 같은 SHA다.

## 고친 줄

B3, 7행

```
- 1. 배포한 빌더와 같은 리비전의 저장소 루트에서 `httpx`가 설치된 Python으로 실행한다. 빌더 이미지의 `deploy/Dockerfile` 복사 목록에는 점검 스크립트가 빠져 있다.
+ 1. 배포한 빌더와 같은 리비전의 저장소 루트에서 `httpx`가 설치된 Python으로 실행한다. `deploy/Dockerfile` 27행의 COPY가 `deploy/endpoint_check.py`를 이미지의 `/app/deploy/`에 복사하므로 컨테이너 안에서도 `docker exec`로 같은 명령을 실행할 수 있다.
```

B1, 14행

```
- | `demo` | `python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo` |
+ | `demo` | 호스트에서 `python deploy/endpoint_check.py --base http://127.0.0.1:8766 --surface demo`. `docs/builder.md`의 데모 컨테이너는 호스트 포트 8766을 컨테이너 포트 8765에 게시한다. 컨테이너 안에서는 `docker exec <데모 컨테이너> python deploy/endpoint_check.py --base http://127.0.0.1:8765 --surface demo`로 실행한다. |
```

B10, 67행(근거 표의 49행)

```
- ... 인자 오류는 `{"ok":false,"error":"invalid_arguments"}`, URL 검증 오류는 `{"ok":false,"error":"invalid_base"}`를 출력한다. |
+ ... 인자 오류는 `{"ok": false, "error": "invalid_arguments"}`, URL 검증 오류는 `{"ok": false, "error": "invalid_base"}`를 출력한다. |
```

## 돌린 명령과 출력

작업 사본 루트에서 `/home/box/gate-venv-t/bin/python`으로 실행했다. 출력은 `od -c`로 바이트를 확인했다. 콜론과 쉼표 뒤에 공백이 하나씩 있고 끝은 개행 하나다.

```
$ python deploy/endpoint_check.py --surface other
{"ok": false, "error": "invalid_arguments"}
exit=1
$ python deploy/endpoint_check.py --base http://127.0.0.1:8772/extra
{"ok": false, "error": "invalid_base"}
exit=1
```

두 출력의 바이트 수는 각각 44, 39다(개행 포함).

## 시험

- `/home/box/gate-venv-t/bin/python -m pytest deploy/tests/test_runbook_matches_checks.py -q -n 4`: 2 passed
- `/home/box/gate-venv-t/bin/python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4`: 통과(실패 0)
- `GATE_PYTHON=/home/box/gate-venv-t/bin/python scripts/ci_gate.sh --only pytest`: `1507 passed, 0 failed, 1 skipped, 0 errors`, OVERALL PASS. `GATE_PYTHON` 없이 돌리면 시스템 `python3`에 pytest가 없어 실패한다.
- 새 시험과 새 속성 ID는 없다. 문서 한 줄 수정이라 재현성 시나리오 시험도 더하지 않았다. 절차서의 속성 표기는 기존 `(속성 ID 없음)`이고 `security/properties.md`는 바꾸지 않았다.
- M1 18단계 감사 루트, S1~S3 핀, 기존 시험의 기대값은 바꾸지 않았다.
- 변이 검사: 필요 없다. `gateway/gateway` 제품 코드를 바꾸지 않았다.

## 커밋

- `fa1efa5` 보고서 초안
- `575436a` 절차서 수정
- 보고서 최종 커밋 SHA는 `git -C /workspace/kakao-gateway/wt-q601 log -1 --format=%H q601-endpoint-runbook-fix`로 확인한다. push하지 않았다.
