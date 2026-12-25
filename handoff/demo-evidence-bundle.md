# 시연 증거 묶음

저장소 루트에서 표준 라이브러리만 설치된 Python으로 실행한다. 출력 디렉터리는 새 경로 또는 비어 있는 디렉터리로 지정한다.

```bash
env -u PYTHONPATH python scripts/demo_bundle.py --out /tmp/demo-evidence
env -u PYTHONPATH python scripts/demo_bundle.py --verify /tmp/demo-evidence
```

| 파일 | 내용 |
| --- | --- |
| `m1-recording.json` | M1 녹화 기준의 런 ID, 시드, 노드별 감사 루트와 레코드 수, 18단계의 번호와 판정 |
| `official-recording.json` | 공식 S1~S3의 q94 감사 루트, 성공 여부, 자동·보류 단계 수 |
| `scenario-list.json` | 런 이름과 진입 모듈의 대응, 루트 점검 시드 |
| `scenario-roots.json` | 기준 시나리오의 런별·노드별 감사 루트 |
| `tree-pin.json` | 워크플로가 지정한 gateway 트리 해시 |
| `manifest.json` | 나머지 다섯 파일의 이름순 목록과 파일별 크기 및 SHA-256 |

생성기는 저장소에 고정된 증거 필드를 읽는다. 묶음의 바이트는 출력 위치와 생성 시각에 무관하다. 비어 있지 않은 출력 디렉터리는 종료 코드 2로 거부한다. 검증은 묶음에 들어 있는 manifest를 기준으로 파일 목록과 바이트를 대조한다. 일치하면 `검증 일치`를 출력하고 0으로 종료한다. 불일치하면 해당 파일 이름을 표준 오류에 출력하고 1로 종료한다. 배포 시에는 신뢰할 수 있는 경로로 manifest를 전달한다.
