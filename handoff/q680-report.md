보안 감사 대상

- `deploy/endpoint_check.py`의 출력 필드와 종료 코드 분기를 확인한다.
- `deploy/tests/test_endpoint_check_json.py`의 출력 재현성과 실패 검증을 확인한다.
- `security/properties.md`의 LIVE-P528 시험 연결을 확인한다.
- `deploy/BUILDER.md`의 사용법을 확인한다.

작업 시작 시 `integration/r21`과 `git -C /workspace/kakao-gateway/wt-r21 rev-parse HEAD`는 모두 `9ada1fbe6b3ee2ffc88e41b441050faebecf528f`이다.

구현 커밋은 `fc68caf5b7e5c8ed6b67fe357d75ebc83a527e47`이다. 브랜치는 `q680-endpoint-check-json`이다. 동결일은 2026-12-09다.

## 루프백 실측

빌더를 `http://127.0.0.1:19680`에서 고정 데모 표면으로 기동했다. `deploy/endpoint_check.py --base http://127.0.0.1:19680 --surface demo`를 기본 옵션으로 실행하고, 같은 서버에서 `--json`을 추가해 두 번 실행했다. 실패 확인에는 점검 스크립트의 임시 사본을 사용했다. `GET /demo/health`의 기대 상태를 200에서 201로 바꾸고 같은 빌더에 요청했다.

| 실행 | 종료 코드 | 항목 수 | 통과 / 실패 | stdout 바이트 | stdout SHA-256 |
| --- | ---: | ---: | --- | ---: | --- |
| 기준 커밋 기본 출력 | 0 | 11 | 항목 판정 11 / 0 | 1064 | `419f0a34d114174dbf39394dc95702959877efa270fd9fa63fb70de538341da7` |
| 변경 후 기본 출력 | 0 | 11 | 항목 판정 11 / 0 | 1064 | `419f0a34d114174dbf39394dc95702959877efa270fd9fa63fb70de538341da7` |
| 첫 `--json` | 0 | 11 | 요약 11 / 0 | 1277 | `8bea5ea6e11725b6bf8c3681fcd5812163bea87fdca2b65017300b0d52170836` |
| 두 번째 `--json` | 0 | 11 | 요약 11 / 0 | 1277 | `8bea5ea6e11725b6bf8c3681fcd5812163bea87fdca2b65017300b0d52170836` |
| 기대 상태 201로 실행한 `--json` | 1 | 11 | 요약 10 / 1 | 1279 | `daddd747c04364802c609c802929ee84b926c0d827ebebbddcc4d03fccc7950a` |
| 기대 상태 201로 실행한 기본 출력 | 1 | 11 | 항목 판정 10 / 1 | 1066 | `696236cab3b8e4168f14daa33e6311f545647659e338f7fdb60127e9e807114a` |

두 `--json` 출력은 끝 개행을 포함해 바이트 단위로 일치했다. 기준 커밋과 변경 후의 기본 출력도 바이트 단위로 일치했다. 실패 JSON에서 전체 판정, 실패 항목, 요약을 발췌했다.

```json
{
  "ok": false,
  "surface": "demo",
  "checks": [
    {
      "name": "GET /demo/health (201)",
      "method": "GET",
      "path": "/demo/health",
      "expected_status": 201,
      "status": 200,
      "ok": false
    }
  ],
  "summary": {"passed": 10, "failed": 1}
}
```

## 시험

시험에는 `/home/box/gate-venv-t/bin/python`을 사용했다.

| 명령 | 실측 결과 |
| --- | --- |
| `python -m pytest deploy -q -n 4` | 59개 통과, 종료 코드 0 |
| `python -m pytest gateway/tests/test_docs_property_ids_defined.py gateway/tests/test_design_docs_property_refs.py -q -n 4` | 종료 코드 0 |
| `GATE_VENV=/home/box/gate-venv-t scripts/ci_gate.sh --only pytest` | 1609개 통과, 1개 건너뜀, 종료 코드 0 |

변경은 배포 점검 출력과 검증 문서에 한정된다. 제품 코드 `gateway/gateway` 변경이 없어 변이 검사는 필요하지 않다.
