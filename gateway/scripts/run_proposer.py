"""Launch a LIVE-P19 proposer with an explicit, credential-free environment."""

import argparse
import os
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    command = parser.parse_args().command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or not os.path.isabs(command[0]):
        parser.error("provide an absolute proposer executable path")
    try:
        for fd in os.listdir("/proc/self/fd"):
            if int(fd) > 2:
                os.closerange(int(fd), int(fd) + 1)
        os.execve(command[0], command, {"PATH": os.defpath, "DEMO_MODE": "0"})
    except OSError as exc:
        print(f"proposer launch failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
