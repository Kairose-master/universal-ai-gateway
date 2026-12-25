"""LIVE-P718 게이트 의존성의 설치 재현성을 검사한다."""

from importlib.metadata import distributions, version
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[2]


def test_live_p718_gateway_dependency_pins():
    pins = {}
    for line in (ROOT / "constraints-gateway.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        requirement = Requirement(line)
        exact, = [spec.version for spec in requirement.specifier if spec.operator == "=="]
        assert "*" not in exact
        name = canonicalize_name(requirement.name)
        assert name not in pins
        pins[name] = exact
        if name == "opentelemetry-api":
            assert any(str(spec) == "<1.46" for spec in requirement.specifier)

    assert Version(version("opentelemetry-api")) < Version("1.46")
    # setuptools는 격리 빌드에서 사용한다.
    expected = {name: pin for name, pin in pins.items() if name != "setuptools"}
    installed = {
        canonicalize_name(dist.metadata["Name"]): dist.version for dist in distributions()
    }
    for name in ("kakao-gateway", "setuptools"):
        installed.pop(name, None)
    assert installed == expected
