# 보안 판정 r15 (integration/r15 b5868a6)

- 작성: Kakao_보안검증, 2026-12-02 16시대(KST)
- 대상: `b5868a6b6388f5c820794f9e1445e7c01d663c54`(main `4bca259`에서 fast-forward 가능). P23 `4d2a3ce904b5f3154d41a66bb1766693cbefbe6f` 일치.
- 상세: `gateway/docs/reviews/review-r15.md`, 시험 ID `gateway/docs/reviews/review-r15-test-ids.txt`, 회귀 시험 `security/live-regression/attacks/test_attacks20.py`

## 판정

**조건부. 차단 1건(F-1). 변이 134건 전체 원자료 대기.**

## 재현 수치

- pytest not-mutation 1046 passed / 29 xfailed(기본 TMPDIR와 `/tmp` 둘 다), mutation 표시 18 passed
- web 48, sdk 75(56 + 19), deploy 34
- ci_attacks 1103/1103, strict xfail 0, check same
- repro 7×10/10, 감사 루트 10/10
- gitleaks: 기록(--redact + baseline) 0, baseline 없이 32 = baseline 집합, `4bca259..HEAD` 0, `52ebd3c..HEAD` 0, 트리 0, 양성 대조 1
- `git diff --check 4bca259..HEAD` 0, `--check-applied` 134/0
- 실제 네트워크 시도 0, 변이 실행 0

## 발견

| ID | 심각도 | 요지 |
| --- | --- | --- |
| F-1 | 중간·차단 | 묶음 승인 서명을 계획 용도 키로 검증(`approval_bundle.py:77`). 승인 키 교체 뒤 옛 키 묶음으로 T2 결제 1회 실행, 승인 키 폐기 뒤에도 계획 키 묶음 통과, 새 승인 키 묶음은 거부 |
| F-2 | 낮음 | V-B1 수정 뒤 남은 동적 적재: getattr 호출, 값 전달(map), `builtins.__import__` |
| F-3 | 낮음 | LIVE-P97 장부 대조가 대소문자·U+200B·전각 숫자 변형을 놓친다 |
| I-1~I-9 | 정보 | review-r15.md 7절 |

## 수정 확인

- V-B1·L-6 수정 확인. attacks19 strict xfail 3건은 마커 3줄만 지웠다(단언 변경 0).
- q427: 다섯 재확인 조건 중 넷을 직접 잡는다. `_policy` 호출처는 enforce.py만 센다(attacks20 N 보강). N-E8c 동등은 r15에서도 성립. basis 줄 번호는 낡았다(live.py 336→358, enforce.py 1296→1240, 849→789 등, review 6.1).
- q428: 코드와 스텁 13경우로 분류 확인. 동등 목록 추가가 생존 허용과 문턱 완화를 함께 한다(정보).
- q429: N-C4k~n은 C2·C3 단독 지점, 4건 단독 실행에서 모두 KILLED(live).

## 조건

1. F-1 수정: `_signature_valid`가 승인 용도 키(`approval_public_key_hex`, 없으면 거부)와 비교한다. attacks20 K strict xfail 3건 마커 제거, `live-regression-attacks.json` 재생성.
2. 변이 원자료(`/tmp/r13-verify/mut-r15-full.json`): 134행, NULL 통과, `exit 0: pass`, killed ≥ 133, survived ⊆ {N-E8c}, not_applied·error_collect·undetected·other 0, N-C4k~n KILLED.
3. F-1 수정이 `approval_bundle.py`와 시험만 바꾸면 변이 재실행은 요구하지 않는다. `--check-applied` 134/0과 게이트 재확인.
4. `equivalent_mutants.json` basis 줄 번호 갱신(차단 아님).

## fast-forward 의견

b5868a6 그대로는 보류. 조건 1·2를 충족한 커밋으로의 fast-forward는 가능하다. F-2·F-3은 낮음 이월.
