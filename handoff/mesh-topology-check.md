# mesh 토폴로지 점검

저장소 루트에서 init 출력 디렉터리를 지정한다. 아래 예시는 19000번대 루프백 포트로 묶음을 만들고 기동 전에 점검한다.

```bash
python -m mesh.launch init --out /tmp/mesh-bundle \
  --port-gateway 19000 --port-shared 19001 \
  --port-private-a 19011 --port-private-b 19012
python -m mesh.topology_check /tmp/mesh-bundle
python -m mesh.topology_check /tmp/mesh-bundle --json
```

M9 묶음은 init에 `--run-id m9 --port-private-c 19013`을 추가한다. 검사기는 루트의 `topology.json`을 사용한다. 포트 번호는 노드 전체에서 고유해야 하며 각 호스트는 루프백 IP여야 한다. `gateway`와 `shared`는 공용 역할이므로 소유자가 필요 없다. 사설 노드의 주인은 `keys.intent`와 `keys.approval`에 등록되어야 한다. `actors`의 노드 참조와 `keys.node`의 키는 `nodes`에서 확인한다. 역할별 `secrets.json`은 일반 파일 여부만 확인한다.

텍스트 출력은 항목마다 한 줄이며 실패 줄에는 조치가 붙는다. JSON 배열의 각 원소에는 `item`, `verdict`, `reason`이 있고 통과 항목의 `reason`은 빈 문자열이다. 모든 항목을 출력한 뒤 전부 통과하면 0, 하나라도 실패하면 1을 반환한다.

파일 권한, TLS 파일, 필수 역할별 복사본과 포트의 실제 바인드 가능 여부는 `python -m mesh.launch preflight --dir /tmp/mesh-bundle`로 확인한다.
