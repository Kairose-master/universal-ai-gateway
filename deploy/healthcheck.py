"""빌더의 루프백 HTTP 상태를 점검한다."""

import argparse
import http.client
import os
import re
import sys

TIMEOUT_SECONDS = 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--default-url", default="http://127.0.0.1:8765/healthz")
    parser.add_argument("--port", default=os.environ.get("BUILDER_PORT"))
    parser.add_argument("--path", default=os.environ.get("BUILDER_HEALTH_PATH"))
    args = parser.parse_args()
    endpoint = re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})(/.*)", args.default_url)
    if endpoint is None:
        print("healthcheck: invalid default URL", file=sys.stderr)
        return 1

    try:
        port = int(args.port if args.port is not None else endpoint[1])
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        print("healthcheck: invalid port", file=sys.stderr)
        return 1

    path = args.path if args.path is not None else endpoint[2]
    if (
        not path.startswith("/")
        or path.startswith("//")
        or "#" in path
        or any(not 33 <= ord(char) <= 126 for char in path)
    ):
        print("healthcheck: invalid path", file=sys.stderr)
        return 1

    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT_SECONDS)
    try:
        connection.request("GET", path)
        with connection.getresponse() as response:
            if response.status == 200:
                return 0
            reason = f"HTTP {response.status}"
    except ConnectionRefusedError:
        reason = "connection refused"
    except TimeoutError:
        reason = "request timed out"
    except http.client.HTTPException:
        reason = "invalid HTTP response"
    except OSError:
        reason = "connection failed"
    finally:
        connection.close()

    print(f"healthcheck: {reason}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
