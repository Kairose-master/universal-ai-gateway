보안 감사 대상

## 변경 파일과 감사 지점

- `gateway/tests/test_gitleaks_allowlist_scope.py`에서 `tomllib`로 전역 `[allowlist]`를 읽고 `regexTarget = "match"`와 허용 정규식 한 개를 고정한다. 두 키 이름의 일치와 다른 슬롯, 다른 접두사, 앞뒤 문자가 붙은 문자열, 토큰 모양 문자열의 불일치를 검사한다.
- `handoff/q527-report.md`에 기준과 검증 결과를 기록한다.

## 작업 기준

- 작업 시작 시 `git -C /workspace/kakao-gateway/wt-int21 rev-parse HEAD` 결과는 `89f96625ed17a62b45cbcc46801ebb287640a0d1`이다.
- 작업 사본은 `/workspace/kakao-gateway/wt-q527`이고 브랜치는 `q527-gitleaks-allowlist-scope`다.
- 시험은 `(속성 ID 없음)`으로 표시했다. `gateway/.gitleaks.toml`, `security/properties.md`, 기존 경로 검사와 감사 루트 핀의 변경은 0건이다.
- `gateway/gateway` 제품 코드 변경이 없어 변이 검사 대상에서 제외했다.

## 검증

- 새 시험, `test_c1_properties.py`, `test_docs_property_ids_defined.py`, `test_design_docs_property_refs.py`를 `-q -n 4`로 실행해 123개가 통과했다.
- 첫 gitleaks 실행은 음성 시험용 리터럴 두 개를 `generic-api-key` 후보로 잡았다. 시험에서 입력 문자열을 조합하도록 바꾸고 같은 값을 검사했다.
- `scripts/ci_gate.sh --only pytest`는 통과했다. 1,477개 통과, 1개 건너뜀, 29개 예상 실패다. 로그는 `/tmp/tmp.fvclVk2PJz`에 있다.
- 커밋 전 `scripts/ci_gate.sh --skip-mutants`는 통과했다. gitleaks의 Git 이력과 작업 사본 검출은 각각 0건이다. 공식 S1~S3 핀은 3개 모두 일치했고 M9 감사 루트도 일치했다. 로그는 `/tmp/tmp.XTrjCCzCpK`에 있다.
- 커밋 후 `scripts/ci_gate.sh --only gitleaks,p23,diffcheck`에서도 gitleaks 검출이 이력과 작업 사본 각각 0건이었다. p23은 시험 파일 추가로 `HEAD:gateway`가 `61038177a1abe170bdab7052e22bf8ffb2a5f9d6`이 되어 고정값 `63f2c74588cddbc946989957ad4005e76bc87add`과 달라 실패했다. 로그는 `/tmp/tmp.rfrg2fHyBx`에 있다.

## 커밋

시험을 추가한 커밋은 `85536e43267a10c9850eeb1291b9978b84b67979`다.
