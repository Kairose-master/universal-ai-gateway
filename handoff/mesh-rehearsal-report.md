# M9 리허설 보고서

저장소 루트에서 리허설 결과 JSON을 한 개 이상 지정한다. 리허설 실행 방법은 [M9 로컬 리허설 구동기](m9-rehearsal-driver.md)에 있다.

```sh
python -m mesh.rehearsal_report --in three.json two.json
python -m mesh.rehearsal_report --in two.json three.json --out rehearsal.md
```

기본 출력은 표준 출력이다. `--out`을 쓰면 부모 디렉터리가 있는 새 파일에 UTF-8 Markdown을 쓴다. 기존 파일이나 심볼릭 링크가 있는 경로는 거부한다.

`owners` 배열로 주인 수를 구분한다. 각 `steps` 항목의 `op` 이름순으로 정렬하고 같은 이름에서는 `step` 번호가 작은 행을 먼저 출력한다. 각 결과 셀에는 실제 `decision`, `reason_code`, `http`를 표시한다. 같은 구성의 여러 파일에서 같은 단계가 나오면 서로 다른 실제 결과를 모아 정렬한다. 두 구성의 실제 결과 집합을 비교해 일치 여부를 표시한다. 한 구성에 단계가 없으면 해당 칸은 미실행, 일치 여부는 비교 없음으로 표시한다. 2주인 리허설에는 7~9와 12단계가 없다.

실제 결과가 해당 단계의 `expected`와 다르거나 두 구성에서 결과가 불일치하면 실패 단계로 센다. 기대한 서명 누락 및 No Write Down 거부는 통과로 센다. `ok`가 거짓이면 실패한 구성도 표시한다. 시각, 경로, 해시, 오류 원문은 Markdown에 포함하지 않는다.

| 종료 코드 | 의미 |
| --- | --- |
| 0 | 제공된 리허설과 모든 단계가 통과했다. |
| 1 | 실패 단계 또는 실패한 리허설이 있다. Markdown은 출력된다. |
| 2 | 인수나 입력 JSON이 잘못됐거나 출력 파일을 생성할 수 없다. 표준 오류에 원인과 조치를 출력한다. |

출력 및 재현성 계약은 [LIVE-P569](../security/properties.md)에 정의한다.
