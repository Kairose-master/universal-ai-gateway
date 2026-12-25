"""LIVE-P511의 M9 포트 일관성을 확인한다."""

import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOCS = (
    "handoff/m9-two-owner-switch-plan.md",
    "handoff/memory-split/m9-plaza-scene.md",
    "handoff/memory-split/recording-order-r22-final.md",
)
ROLE_NAMES = {
    "gateway": r"gateway|게이트웨이",
    "shared": r"shared|공용|광장",
    "private-A": r"private-A|(?:개인|주인) A",
    "private-B": r"private-B|(?:개인|주인) B",
    "private-C": r"private-C|(?:개인|주인) C",
}
PORT_NUMBER = r"(?<![\w-])[0-9]{4,5}(?![0-9A-Za-z_-])"
PORT = re.compile(PORT_NUMBER)
PORT_CONTEXT = re.compile(r'포트|"nodes"|' + "|".join(ROLE_NAMES.values()))


def _m9_default_ports():
    source = (ROOT / "mesh/launch.py").read_text(encoding="utf-8")
    defaults = {}
    for statement in ast.parse(source).body:
        if not isinstance(statement, ast.Assign):
            continue
        target = statement.targets[0]
        if isinstance(target, ast.Name) and target.id in {"DEFAULT_PORTS", "OWNER_C_PORTS"}:
            defaults[target.id] = ast.literal_eval(statement.value)
    return defaults["DEFAULT_PORTS"] | defaults["OWNER_C_PORTS"]


def test_live_p511_m9_ports_consistent():
    defaults = _m9_default_ports()
    allowed = set(defaults.values())
    role_ports = {
        role: re.compile(rf'(?:{names})"?\s*[:(]?\s*`?({PORT_NUMBER})')
        for role, names in ROLE_NAMES.items()
    }
    problems = []
    for path in DOCS:
        seen = set()
        for number, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
            # 순서표에는 x402와 웹 화면의 포트도 있다.
            if path == DOCS[2] and not line.startswith(("| M9-", "M9 ")):
                continue
            if not PORT_CONTEXT.search(line):
                continue
            ports = {int(port) for port in PORT.findall(line)}
            seen.update(ports)
            for port in sorted(ports - allowed):
                problems.append(f"{path}:{number} {port} 기본 포트 집합에 없음")
            for role, pattern in role_ports.items():
                for port in pattern.findall(line):
                    if int(port) != defaults[role]:
                        problems.append(f"{path}:{number} {role} {port}, 기본값 {defaults[role]}")
            paired = re.search(rf"\(A, B, 포트 ({PORT_NUMBER})/({PORT_NUMBER})\)", line)
            if paired and tuple(map(int, paired.groups())) != (defaults["private-A"], defaults["private-B"]):
                problems.append(f"{path}:{number} 주인 A·B 포트 순서 불일치")
        if not seen:
            problems.append(f"{path}에서 M9 포트를 찾지 못함")
    assert not problems, "\n".join(problems)
