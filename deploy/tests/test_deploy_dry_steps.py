"""LIVE-P555. deploy.sh 모의 실행의 단계, 되돌리기 태그, 종료 코드, 실행 흔적, 반복 출력을 확인한다."""

import shlex
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "deploy" / "deploy.sh"
BASH = "/usr/bin/bash"
IMAGE = "kakao-gateway-builder:local"
REPO_NAME = "kakao-gateway-builder"
CONTAINER = "kakao-gateway-builder"
REGISTRY = "registry.example.com/team"
USAGE = b"DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]\n"
STEP_WORDS = (
    ("docker", "build"),
    ("docker", "tag"),
    ("docker", "push"),
    ("docker", "run"),
    ("docker", "logs"),
    ("docker", "tag"),
)


def base_env(path, tz="UTC"):
    return {
        "PATH": path,
        "HOME": "/tmp",
        "TZ": tz,
        "LANG": "C",
        "LC_ALL": "C",
    }


def run(args, env):
    return subprocess.run(
        [BASH, str(SCRIPT), *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        timeout=30,
    )


def expected(registry, rollback="previous"):
    remote = f"{registry}/{IMAGE}"
    lines = [
        f"DRY RUN: image name ok {remote}",
        f"DRY RUN: docker build -f deploy/Dockerfile -t {IMAGE} .",
        f"DRY RUN: docker tag {IMAGE} {remote}",
        f"DRY RUN: docker push {remote}",
        f"DRY RUN: 1 docker build -f deploy/Dockerfile -t {IMAGE} .",
        f"DRY RUN: 2 docker tag {IMAGE} {remote}",
        f"DRY RUN: 3 docker push {remote}",
        (
            "DRY RUN: 4 docker run --rm --name "
            f"{CONTAINER} -p 127.0.0.1:8765:8765 "
            '--mount "type=bind,src=${TOKEN_TABLE:?},dst=/run/gateway-tokens.json,readonly" '
            f"-e GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json {remote}"
        ),
        f"DRY RUN: 5 docker logs {CONTAINER}",
        f"DRY RUN: 6 docker tag {registry}/{REPO_NAME}:{rollback} {remote}",
    ]
    return ("\n".join(lines) + "\n").encode()


def numbered(stdout):
    rows = []
    for line in stdout.decode().splitlines():
        assert line.startswith("DRY RUN: "), line
        body = line.removeprefix("DRY RUN: ")
        number, space, command = body.partition(" ")
        if number.isdigit() and space == " ":
            rows.append((int(number), command))
    return rows


def test_live_p555_step_order():
    """LIVE-P555. 단계 번호 1부터 6은 빌드, 태그, 푸시, 컨테이너 시작, 시작 로그, 되돌리기 순이다."""
    result = run([REGISTRY], base_env("/usr/bin:/bin"))
    assert (result.returncode, result.stderr) == (0, b"")
    rows = numbered(result.stdout)
    assert [number for number, _ in rows] == [1, 2, 3, 4, 5, 6]
    commands = [command for _, command in rows]
    assert [tuple(command.split()[:2]) for command in commands] == list(STEP_WORDS)
    assert commands[5].split()[2].endswith(":previous")
    assert result.stdout.splitlines()[0] == f"DRY RUN: image name ok {REGISTRY}/{IMAGE}".encode()
    assert result.stdout == expected(REGISTRY)


def test_live_p555_rollback_tag():
    """LIVE-P555. --rollback-tag 값이 6단계 되돌리기 명령에 들어간다."""
    result = run([REGISTRY, "--rollback-tag", "prev1"], base_env("/usr/bin:/bin"))
    assert (result.returncode, result.stderr) == (0, b"")
    rows = numbered(result.stdout)
    assert rows[5][1].split()[2].endswith(":prev1")
    assert ":previous" not in rows[5][1]
    assert result.stdout == expected(REGISTRY, "prev1")


def test_live_p555_bad_input():
    """LIVE-P555. 틀린 레지스트리와 틀린 태그는 사용법과 종료 코드 2를 낸다."""
    cases = [
        [],
        ["REGISTRY[/NAMESPACE]"],
        ["BadRegistry"],
        [REGISTRY, "--rollback-tag", "Latest"],
        [REGISTRY, "--rollback-tag", "-bad"],
        [REGISTRY, "--rollback-tag"],
        [REGISTRY, "extra"],
    ]
    env = base_env("/usr/bin:/bin")
    for args in cases:
        previous = None
        for _ in range(2):
            result = run(args, env)
            assert (result.returncode, result.stdout, result.stderr) == (2, USAGE, b""), args
            if previous is not None:
                assert result.stdout == previous
            previous = result.stdout


def test_live_p555_no_docker_call(tmp_path):
    """LIVE-P555. 모의 실행 출력에는 docker 실행 파일의 호출 결과가 없다."""
    marker = tmp_path / "called"
    fake = tmp_path / "docker"
    quoted = shlex.quote(str(marker))
    fake.write_text(
        "#!/bin/sh\n"
        "printf '%s\\n' DOCKER_INVOKED\n"
        f"printf '%s\\n' called > {quoted}\n"
        "exit 42\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    env = base_env(f"{tmp_path}:/usr/bin:/bin")
    result = run([REGISTRY], env)
    assert result.returncode == 0
    assert result.stderr == b""
    assert b"DOCKER_INVOKED" not in result.stdout
    assert result.stdout == expected(REGISTRY)
    assert not marker.exists()


def test_live_p555_repeat_bytes():
    """LIVE-P555. 같은 입력을 두 번 실행하면 표준 출력 바이트가 같다."""
    args = [REGISTRY, "--rollback-tag", "prev1"]
    first = None
    for tz in ("UTC", "Asia/Seoul"):
        result = run(args, base_env("/usr/bin:/bin", tz=tz))
        assert (result.returncode, result.stderr) == (0, b"")
        if first is None:
            first = result.stdout
        else:
            assert result.stdout == first
    assert first == expected(REGISTRY, "prev1")
