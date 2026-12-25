"""(속성 ID 없음) LIVE-P504에 연결된 스크립트 도움말을 검사한다."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATTERNS = (
    "scripts/*.py", "scripts/*.sh", "gateway/scripts/*.py", "deploy/*.py", "mesh/*.py",
    "mesh/scenarios/*.py",
)
MODULE_CWDS = {
    "gateway/adapters/mcp_server.py": "gateway",
    "gateway/gateway/api.py": "gateway",
    "gateway/gateway/demo.py": "gateway",
    "gateway/gateway/start_http.py": "gateway",
}
HELP_EXEMPT = {
    "deploy/__init__.py": "패키지 초기화 모듈",
    "deploy/builder_app.py": "빌더 HTTP 서버",
    "deploy/local_support.py": "로컬 빌더 설정을 돕는 모듈",
    "deploy/mcp_alias.py": "MCP 이름 변환 미들웨어 모듈",
    "deploy/run_local.sh": "빌더 HTTP 서버 기동",
    "gateway/adapters/mcp_server.py": "MCP 서버",
    "gateway/gateway/api.py": "게이트웨이 HTTP 서버",
    "gateway/gateway/start_http.py": "게이트웨이 HTTP 서버 기동",
    "gateway/scripts/metrics_attacks.py": "메트릭 보고서 판독 모듈",
    "gateway/scripts/replay.py": "감사 기록을 화면 계약으로 변환하는 모듈",
    "gateway/scripts/signer_server.py": "서명 HTTP 서버",
    "gateway/scripts/workflows.py": "재현 흐름을 제공하는 모듈",
    "mesh/__init__.py": "패키지 초기화 모듈",
    "mesh/certissue.py": "인증서 발급 지원 모듈",
    "mesh/common.py": "메시 공용 모듈",
    "mesh/gateway_node.py": "게이트웨이 노드 구현 모듈",
    "mesh/mcp_adapter.py": "표준 입출력 MCP 서버",
    "mesh/meetup.py": "모임 제안 다중 서명 검증 모듈",
    "mesh/multihost.py": "멀티호스트 실행 지원 모듈",
    "mesh/node.py": "메시 노드 HTTP 서버",
    "mesh/private_node.py": "비공개 노드 구현 모듈",
    "mesh/scenarios/__init__.py": "패키지 초기화 모듈",
    "mesh/shared_node.py": "공유 노드 구현 모듈",
    "web/chat/server.py": "채팅 HTTP 서버",
    "web/mesh/server.py": "메시 화면 HTTP 서버",
    "web/x402view/server.py": "x402 화면 HTTP 서버",
}


def _scripts():
    discovered = {
        path.relative_to(ROOT).as_posix()
        for pattern in SCRIPT_PATTERNS
        for path in ROOT.glob(pattern)
        if path.is_file()
    }
    return discovered | MODULE_CWDS.keys() | {
        "deploy/run_local.sh", "web/chat/server.py", "web/mesh/server.py", "web/x402view/server.py",
    }


def _command(path):
    if path.endswith(".sh"):
        return ".", ["bash", path]
    if path.startswith("mesh/") or path in MODULE_CWDS:
        cwd = MODULE_CWDS.get(path, ".")
        module = Path(path).relative_to(cwd).with_suffix("")
        return cwd, [sys.executable, "-m", ".".join(module.parts)]
    return ".", [sys.executable, path]


def _files(directory):
    return {Path(folder, name).relative_to(directory) for folder, _, names in os.walk(directory)
            for name in names}


def test_live_p504_scripts_help(tmp_path):
    scripts = _scripts()
    assert scripts - HELP_EXEMPT.keys()
    assert not (HELP_EXEMPT.keys() - scripts)
    assert all((ROOT / path).is_file() for path in scripts)

    # 실패한 명령의 파일 생성이 실제 작업 사본과 다른 시험에 영향을 주지 않도록 한다.
    checkout = tmp_path / "checkout"
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    paths = set(os.fsdecode(tracked).split("\0")) - {""}
    for path in paths | scripts:
        source = ROOT / path
        if source.is_file():
            target = checkout / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target, follow_symlinks=False)

    home = tmp_path / "home"
    home.mkdir()
    env = {
        "HOME": str(home),
        "PATH": os.defpath,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": os.pathsep.join(map(str, (checkout / "gateway", checkout))),
        "GATEWAY_DEMO_BASE_URL": "",
    }
    errors = []
    for path in sorted(scripts - HELP_EXEMPT.keys()):
        cwd, command = _command(path)
        before = _files(checkout)
        result = subprocess.run(
            ["timeout", "--kill-after=2", "30", *command, "--help"],
            cwd=checkout / cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
        )
        usage = bool(re.search(r"\busage\b", result.stdout, re.IGNORECASE))
        created = sorted(map(str, _files(checkout) - before))
        status = f"{path} | {result.returncode} | {usage} | {', '.join(created) or '-'}"
        print(status)
        if result.returncode or not usage or created:
            errors.append(f"{status}\n{result.stdout}")
    assert not errors, "\n" + "\n".join(errors)
