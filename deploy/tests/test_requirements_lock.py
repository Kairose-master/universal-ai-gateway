import re
import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[2]
PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][A-Za-z0-9.+!-]*)$")


def lock_pins() -> dict[str, str]:
    pins = {}
    for line in (ROOT / "deploy/requirements.lock").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = PIN.fullmatch(line.split()[0])
        assert match, f"lock line is not an exact pin: {line!r}"
        name = canonicalize_name(match[1])
        assert name not in pins, f"duplicate pin: {name}"
        pins[name] = match[2]
    return pins


def test_lock_pins_every_project_dependency():
    """H1. 빌더 이미지는 pyproject 직접 의존성마다 범위 안의 정확한 버전을 설치한다."""
    with (ROOT / "gateway/pyproject.toml").open("rb") as project:
        dependencies = tomllib.load(project)["project"]["dependencies"]
    pins = lock_pins()
    for raw in dependencies:
        requirement = Requirement(raw)
        name = canonicalize_name(requirement.name)
        assert name in pins, f"{name} is not pinned"
        assert requirement.specifier.contains(pins[name], prereleases=True), (name, pins[name])


def test_dockerfile_installs_lock_without_resolution():
    """H1. Dockerfile 은 잠금 파일만 --no-deps 로 설치하고 pyproject 범위를 해석하지 않는다."""
    dockerfile = (ROOT / "deploy/Dockerfile").read_text(encoding="utf-8")
    ignore = (ROOT / "deploy/Dockerfile.dockerignore").read_text(encoding="utf-8").splitlines()
    assert "COPY deploy/requirements.lock ./" in dockerfile
    assert "--no-deps --require-hashes -r requirements.lock" in dockerfile
    assert "pyproject.toml" not in dockerfile
    assert "!deploy/requirements.lock" in ignore
    assert re.search(r"^HEALTHCHECK .*--start-period=\d+s", dockerfile, re.M)


def test_live_p769_lock_matches_constraints_and_has_hashes():
    """LIVE-P769. 잠금 패키지가 제약 파일에 모두 있고 버전이 같으며 각 잠금 행에 SHA-256 해시가 있다."""
    constraints = {}
    for line in (ROOT / "constraints-gateway.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            requirement = Requirement(line)
            exact, = (spec.version for spec in requirement.specifier if spec.operator == "==")
            constraints[canonicalize_name(requirement.name)] = exact

    pins = lock_pins()
    # 잠금의 모든 패키지는 제약 파일에도 있다.
    assert pins.keys() <= constraints.keys(), sorted(pins.keys() - constraints.keys())
    common = pins.keys() & constraints.keys()
    assert common
    assert {name: pins[name] for name in common} == {name: constraints[name] for name in common}

    for line in (ROOT / "deploy/requirements.lock").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            pin, *hashes = line.split()
            assert hashes, pin
            assert all(re.fullmatch(r"--hash=sha256:[0-9a-f]{64}", value) for value in hashes), pin
