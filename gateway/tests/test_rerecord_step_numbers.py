"""LIVE-P501 재녹화 문서의 단계 번호를 대조한다."""

import json
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_DOCS = _ROOT / "handoff/memory-split"
_M1_STATE = _ROOT / "mesh/fixtures/m1-state.sample.json"
_STEP = re.compile(r"\bstep=([0-9]+)\b")
_SPLIT_STEP = re.compile(r"\?view=split&" + _STEP.pattern)
_ORDER = "recording-order-r22-final.md"
_SUBTITLES = "rerecord-subtitle-draft.md"
_SHOTLIST = "rerecord-shotlist.md"


def test_live_p501_rerecord_step_numbers():
    step_count = len(json.loads(_M1_STATE.read_text(encoding="utf-8"))["steps"])
    steps_by_document = {}
    for filename in (_ORDER, _SUBTITLES, _SHOTLIST):
        document = (_DOCS / filename).read_text(encoding="utf-8")
        steps = {int(step) for step in _STEP.findall(document)}
        assert steps, f"{filename}에 step=<숫자> 표기가 없다."
        steps_by_document[filename] = steps

        split_steps = {int(step) for step in _SPLIT_STEP.findall(document)}
        out_of_range = sorted(split_steps - set(range(1, step_count + 1)))
        assert not out_of_range, (
            f"{filename}의 나란히 보기 단계 {out_of_range}가 "
            f"M1 단계 범위 1~{step_count}를 벗어난다."
        )

    missing = sorted(steps_by_document[_SUBTITLES] - steps_by_document[_ORDER])
    assert not missing, f"순서표에 빠진 자막 초안의 단계 번호는 {missing}이다."
