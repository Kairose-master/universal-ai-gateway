# 하네스 감사 HTML 보관

하네스 광장에서 실행을 마친 뒤 `GET /plaza/api/export`가 내려주는 JSON을 저장한다. 저장소 루트에서 변환한다.

```bash
python scripts/harness_audit_report.py --in harness-plaza-run.json --out harness-audit.html
```

`harness-audit.html`을 브라우저에서 열면 인터넷 연결 없이 감사 결과를 읽을 수 있다. 체인 검증의 `ok` 또는 `fail`, 노드별 감사 루트 앞 16자, 교차 연결 수, 행 수와 감사 표가 들어 있다. 판정은 내보내기에 기록된 값을 사용한다. 같은 입력을 변환한 HTML의 바이트는 같다.

출력 파일이 이미 있으면 다른 출력 이름을 지정한다. 입력을 읽을 수 없거나 JSON 형식이 잘못되면 오류의 원인과 조치가 표준 오류에 출력된다. 두 경우 모두 종료 코드는 2다. `python scripts/harness_audit_report.py --help`로 인자를 확인한다.
