"""Dockerfile의 COPY 목록으로 빌더 앱 초기화와 점검 명령을 확인한다."""

import re
import shlex
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from deploy.local_support import write_token_table

ROOT = Path(__file__).resolve().parents[2]
WORKDIR = Path("/app")


def _copy_image_files(image: Path) -> None:
    dockerfile = ROOT / "deploy/Dockerfile"
    instructions = dockerfile.read_text(encoding="utf-8").replace('\\\n', " ")
    for line in instructions.splitlines():
        fields = line.strip().split(maxsplit=1)
        if not fields or fields[0].upper() != "COPY":
            continue
        *sources, destination = shlex.split(fields[1])
        directory_target = destination.endswith(("/", "/.")) or destination == "."
        target = image / (WORKDIR / destination).relative_to(WORKDIR)
        for source in sources:
            if Path(source) == Path("."):
                continue
            original = ROOT / source
            if original.is_dir():
                shutil.copytree(original, target, dirs_exist_ok=True)
            else:
                output = target / original.name if directory_target or target.is_dir() else target
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(original, output)


def test_dockerfile_copy_imports(tmp_path):
    image = tmp_path / "app"
    image.mkdir()
    _copy_image_files(image)
    token_path = tmp_path / "tokens.json"
    write_token_table(token_path)

    # pip install 검증은 시험 범위에서 제외한다. 시험 환경에 설치된 패키지를 사용한다.
    # -S로 .pth를 통한 편집 가능 설치의 소스 경로 유입을 막는다.
    package_paths = dict.fromkeys(sysconfig.get_path(key) for key in ("purelib", "platlib"))
    env = {
        "DEMO_MODE": "1",
        "GATEWAY_SCENARIO": "S1",
        "GATEWAY_CONNECTION_TOKEN": str(token_path),
        "GATEWAY_SQLITE_PATH": str(tmp_path / "gateway.sqlite3"),
        "PYTHONPATH": ":".join((str(image), *package_paths)),
    }
    commands = (
        ("-c", "import deploy.builder_app; deploy.builder_app.build_app()"),
        ("deploy/endpoint_check.py", "--help"),
        ("-m", "deploy.tool_probe", "--help"),
        ("-m", "deploy.session_isolation", "--help"),
    )
    for args in commands:
        result = subprocess.run(
            [sys.executable, "-B", "-S", *args],
            cwd=image,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        missing = re.search(r"ModuleNotFoundError: No module named '([^']+)'", result.stderr)
        hint = ""
        if missing:
            module_path = missing[1].replace(".", "/")
            hint = f" 누락 파일 후보 {module_path}.py, {module_path}/__init__.py."
        assert result.returncode == 0, (
            f"{' '.join(args)} 실행이 종료 코드 {result.returncode}로 실패했다.{hint}\n"
            f"{result.stdout}{result.stderr}"
        )
