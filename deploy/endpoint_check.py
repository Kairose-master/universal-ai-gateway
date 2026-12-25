"""빌더 배포의 HTTP 응답과 허용 목록 경계를 확인한다."""

import argparse
import json
import re
import sys
from ipaddress import ip_address

import httpx


DEFAULT_BASE = "http://127.0.0.1:8765"
OUTSIDE_HOST = "builder-endpoint-check.invalid"
# 게이트웨이의 INVALID_HOST_BODY 응답 계약이다.
INVALID_HOST_BODY = b'{"error":"invalid_host"}'


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        print(json.dumps({"ok": False, "error": "invalid_arguments"}))
        raise SystemExit(1)


def media_type(response: httpx.Response) -> str:
    return response.headers.get("content-type", "").partition(";")[0].strip().lower()


def json_object(response: httpx.Response) -> dict:
    if media_type(response) == "application/json":
        body = response.json()
        if isinstance(body, dict):
            return body
    return {}


def healthz_headers(response: httpx.Response) -> tuple:
    return response.headers.get("content-type"), response.headers.get("content-length")


def valid_mcp_denial(response: httpx.Response) -> bool:
    return response.headers.get("www-authenticate", "").lower() == "bearer" and json_object(response) == {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": -32001, "message": "authentication_failed"},
    }


def valid_demo_run(response: httpx.Response) -> bool:
    body = json_object(response)
    root = body.get("audit_root")
    return (
        body.get("scenario") == "S1"
        and body.get("pass") is True
        and isinstance(root, str)
        and re.fullmatch(r"sha256:[0-9a-f]{64}", root) is not None
        and isinstance(body.get("state"), dict)
    )


def valid_demo_state(response: httpx.Response) -> bool:
    body = json_object(response)
    return (
        body.get("scenario") in (None, "S1", "S2", "S3")
        and "scenario" in body
        and body.get("seed") == 42
        and isinstance(body.get("ended"), bool)
        and isinstance(body.get("memory"), dict)
        and isinstance(body.get("counters"), dict)
    )


PLAZA_STATE_KEYS = frozenset({
    "attached", "done", "next", "owners", "run_id", "seed", "steps",
})


def check_endpoints(client: httpx.Client, surface: str, *, extra: bool = False, plaza: bool = False) -> list[dict]:
    checks = []

    def check(method, path, expected_status, matches=None, **kwargs):
        result = {
            "method": method, "path": path, "expected_status": expected_status,
            "status": None, "length": None, "ok": False,
        }
        checks.append(result)
        try:
            response = client.request(method, path, **kwargs)
        except httpx.HTTPError:
            return None
        finally:
            client.cookies.clear()
        result.update(status=response.status_code, length=len(response.content))
        try:
            result["ok"] = response.status_code == expected_status and (matches is None or matches(response))
        except (ValueError, RecursionError):
            pass
        return response

    get = check("GET", "/healthz", 200, lambda r: (
        (body := json_object(r)) == {"ok": True, "mode": "demo-fixed"}
        and body["ok"] is True
        and r.headers.get("content-length") == str(len(r.content))
    ))
    check("HEAD", "/healthz", 200, lambda r: (
        not r.content and get is not None and healthz_headers(r) == healthz_headers(get)
    ))

    demo_routes = (
        ("POST", "/demo/run"), ("GET", "/demo/state"),
        ("GET", "/demo/health"), ("GET", "/demo/approval"),
    )
    if surface == "mcp":
        check("GET", "/health", 200, lambda r: json_object(r).get("ok") is True)
        check("POST", "/mcp", 401, valid_mcp_denial, json={})
        excluded = demo_routes
    else:
        check("POST", "/demo/run", 200, valid_demo_run, json={"scenario": "S1", "seed": 42},
              headers={"X-Demo-Read-Only": "1"})
        check("GET", "/demo/state", 200, valid_demo_state)
        check("GET", "/demo/health", 200, lambda r: (
            (body := json_object(r)).get("ok") is True and body.get("demo_mode") is True
        ))
        check("GET", "/demo/approval", 200, lambda r: (
            media_type(r) == "text/html" and r.content.lower().startswith(b"<!doctype html>")
            and "<title>S3 승인 대기</title>".encode() in r.content
        ))
        excluded = (("GET", "/health"), ("POST", "/mcp"))

    for method, path in (*excluded, ("GET", "/admin"), ("GET", "/docs")):
        check(method, path, 404, lambda r: json_object(r) == {"error": "not_found"})
    check("GET", "/healthz", 400, lambda r: (
        r.content == INVALID_HOST_BODY and media_type(r) == "application/json"
    ), headers={"Host": OUTSIDE_HOST})
    if extra:
        def not_found(response: httpx.Response) -> bool:
            return json_object(response) == {"error": "not_found"}

        broken = {"content": b"{", "headers": {"Content-Type": "application/json"}}
        check("GET", "/missing", 404, not_found)
        if surface == "mcp":
            # 등록된 /health의 다른 메서드는 404다. /mcp는 본문을 읽기 전에 401을 준다.
            check("POST", "/health", 404, not_found)
            check("PUT", "/mcp", 401, valid_mcp_denial, **broken)
        else:
            # 데모의 허용 밖 메서드는 405다. 깨진 JSON 본문은 400이다.
            check("GET", "/demo/run", 405, lambda r: (
                json_object(r) == {"error": "method_not_allowed"}
                and r.headers.get("allow") == "POST"
            ))
            check("POST", "/demo/run", 400,
                  lambda r: json_object(r) == {"error": "body must be JSON"}, **broken)
    if plaza and surface == "demo":
        # 광장 행은 데모 표면의 기존 행 뒤에 붙인다.
        broken_json = {"content": b"{", "headers": {"Content-Type": "application/json"}}
        check("GET", "/plaza/", 200, lambda r: (
            media_type(r) == "text/html" and r.content.lower().startswith(b"<!doctype html>")
        ))
        check("GET", "/plaza/api/state", 200, lambda r: set(json_object(r)) == PLAZA_STATE_KEYS)
        check("POST", "/plaza/api/attach", 400,
              lambda r: json_object(r) == {"error": "invalid_json"}, **broken_json)
        check("GET", "/plaza/nope", 404, lambda r: json_object(r) == {"error": "not_found"})
    return checks


def parse_base(value: str) -> httpx.URL:
    base = httpx.URL(value)
    if (base.scheme not in {"http", "https"} or not base.host or base.userinfo
            or base.path != "/" or base.query or base.fragment
            or (base.port is not None and not 1 <= base.port <= 65535)):
        raise ValueError
    return base


def allows_base_transport(base: httpx.URL) -> bool:
    if base.scheme == "https" or base.host == "localhost":
        return True
    try:
        return ip_address(base.host).is_loopback
    except ValueError:
        return False


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--surface", choices=("mcp", "demo"), default="mcp")
    parser.add_argument("--json", action="store_true", help="항목 이름과 통과·실패 집계를 JSON으로 출력한다.")
    parser.add_argument(
        "--extra", action="store_true",
        help="기존 행 뒤에 없는 경로, 허용하지 않는 메서드, 잘못된 JSON 본문 행을 더한다.",
    )
    parser.add_argument(
        "--plaza", action="store_true",
        help="데모 표면에서 기존 행 뒤에 광장 화면, 상태, 잘못된 JSON, 없는 경로 행을 더한다.",
    )
    args = parser.parse_args()
    try:
        base = parse_base(args.base)
    except (httpx.InvalidURL, ValueError):
        print(json.dumps({"ok": False, "error": "invalid_base"}))
        return 1

    if not allows_base_transport(base):
        print("루프백 이외의 주소는 HTTPS가 필요하다.", file=sys.stderr)
        return 2

    with httpx.Client(base_url=base, trust_env=False, follow_redirects=False, timeout=10) as client:
        checks = check_endpoints(client, args.surface, extra=args.extra, plaza=args.plaza)
    ok = all(check["ok"] for check in checks)
    report = {"ok": ok, "surface": args.surface, "checks": checks}
    if args.json:
        report["checks"] = [
            {
                "name": f"{check['method']} {check['path']} ({check['expected_status']})",
                **{field: check[field] for field in ("method", "path", "expected_status", "status", "ok")},
            }
            for check in checks
        ]
        passed = sum(check["ok"] for check in checks)
        report["summary"] = {"passed": passed, "failed": len(checks) - passed}
    print(json.dumps(report, separators=(",", ":")))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
