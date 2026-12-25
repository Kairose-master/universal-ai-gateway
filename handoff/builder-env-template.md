# 빌더 환경 변수 템플릿

저장소 루트에서 빈 템플릿을 만들고 설정 파일을 검사한다.

```sh
python deploy/env_template.py --print > builder.env
python deploy/env_template.py --check builder.env
python deploy/env_template.py --check builder.env --json
python deploy/env_template.py --help
```

템플릿은 이름순으로 환경 변수 한 개씩 출력한다. 각 항목의 주석은 필수 여부와 쓰임을 설명한다. 기본 MCP 표면을 직접 기동할 때 필요한 항목은 `DEMO_MODE`, `GATEWAY_CONNECTION_TOKEN`, `GATEWAY_SQLITE_PATH`다. 값이 필요한 항목만 채우고 기본값을 쓸 선택 항목의 줄은 실제 환경으로 전달하기 전에 제거한다. 빌더 이미지의 기본값과 변수별 확인 위치는 [감사 보고서](q725-report.md)에 있다.

입력은 UTF-8의 한 줄당 `NAME=VALUE` 형식이다. 빈 줄과 `#`로 시작하는 주석을 건너뛴다. 공백, 주석만 남은 값, 따옴표로 감싼 빈 값과 공백은 빈 값으로 취급한다. 파일의 셸 명령이나 변수 치환은 실행하지 않는다.

텍스트 출력은 문제당 한 줄이다. JSON 출력은 `missing`, `unknown`, `duplicate`, `empty_required`, `invalid_lines` 배열을 담는다. 변수 진단은 이름만 표시하고, 형식 오류는 줄 번호만 표시한다. 파일을 읽을 수 없으면 `read_failed`를 출력한다. 문제가 있으면 종료 코드는 1이다. 통과하면 0이며 텍스트 출력은 비어 있다.

검사는 파일의 변수 이름과 값 존재 여부를 확인한다. 기동 전에는 `deploy/env_check.py`와 `deploy/startup_check.py`로 설정 형식과 기동 요건을 확인한다. 토큰 표 파일의 존재와 권한은 두 점검의 `--strict`에서 확인한다.
