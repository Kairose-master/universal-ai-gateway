"""빌더 릴리즈의 텍스트 채팅 호출을 로컬 MCP로 재현한다."""

import asyncio
import hmac
import json
import logging
import os
import re
import sys
from urllib.parse import urlsplit

if __package__:
    from .builder_mcp_smoke import LocalParser, READ_ARGS, READ_TOOL, call_mcp, local_mcp
else:
    from builder_mcp_smoke import LocalParser, READ_ARGS, READ_TOOL, call_mcp, local_mcp

RUN_PATH = "/agent/v1/run"
MAX_BODY_BYTES = 1_000_000
ROUTES = (
    ("감사", READ_TOOL, READ_ARGS),
    ("발신", "gw.message.send", {"transition_id": "MSG", "args": {"recipient": "mock-room-A"}}),
    ("결제", "gw.payment.quote", {"transition_id": "QUOTE"}),
    ("문서", "gw.memory.read", {"transition_id": "R"}),
    ("일정", READ_TOOL, READ_ARGS),
)
TOOL_FAILURE = "MCP 도구를 호출하지 못했다."


def build_app(api_key, mcp_url, mcp_token):
    from starlette.requests import ClientDisconnect, Request
    from starlette.responses import JSONResponse

    expected_key = api_key.encode("utf-8")

    async def run(request):
        if request.url.path != RUN_PATH:
            return JSONResponse({"error": "not_found"}, status_code=404)
        if request.method != "POST":
            return JSONResponse({"error": "method_not_allowed"}, status_code=405, headers={"Allow": "POST"})
        keys = [value for name, value in request.scope["headers"] if name == b"x-api-key"]
        if not expected_key or len(keys) != 1 or not hmac.compare_digest(keys[0], expected_key):
            return JSONResponse({"error": "unauthorized"}, status_code=401)

        too_large = JSONResponse({"error": "body_too_large"}, status_code=413)
        length = request.headers.get("content-length", "").lstrip("0")
        limit = str(MAX_BODY_BYTES)
        if (len(length), length) > (len(limit), limit):
            return too_large

        body = bytearray()
        try:
            async with asyncio.timeout(5):
                async for chunk in request.stream():
                    if len(chunk) > MAX_BODY_BYTES - len(body):
                        return too_large
                    body.extend(chunk)
            payload = json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError, TimeoutError, ClientDisconnect):
            return JSONResponse({"error": "invalid_json"}, status_code=400)

        if not isinstance(payload, dict) or not isinstance(payload.get("input_value"), str):
            return JSONResponse({"error": "invalid_input"}, status_code=400)
        if any(payload.get(field, "chat") != "chat" for field in ("input_type", "output_type")):
            return JSONResponse({"error": "invalid_input"}, status_code=400)

        match = next((route for route in ROUTES if route[0] in payload["input_value"]), None)
        if match is None:
            return JSONResponse({"error": "지원하는 키워드가 필요하다."}, status_code=400)

        keyword, tool, arguments = match
        try:
            result = await call_mcp(mcp_url, mcp_token, tool, arguments, [])
            decision, reason = result["decision"], result["reason_code"]
            if decision not in ("allow", "deny", "pending") or not re.fullmatch(r"[a-z0-9_]{1,80}", reason):
                raise ValueError
            text = f"{tool} 판정={decision}, 사유={reason}"
            if keyword == "감사":
                if result["audit"]["tool"] != tool:
                    raise ValueError
                text += f", 감사 도구={tool}"
            if mcp_token in reason:
                raise ValueError
        except (ImportError, KeyError, OSError, RuntimeError, TypeError, ValueError):
            return JSONResponse({"error": TOOL_FAILURE}, status_code=500)
        return JSONResponse({"outputs": [{"outputs": [{"results": {"message": {"text": text}}}]}]})

    async def app(scope, receive, send):
        response = await run(Request(scope, receive))
        await response(scope, receive, send)

    return app


def serve(port, api_key, mcp_url, mcp_token):
    import uvicorn

    class LocalServer(uvicorn.Server):
        def handle_exit(self, sig, frame):
            self.should_exit = True

    config = uvicorn.Config(
        build_app(api_key, mcp_url, mcp_token), host="127.0.0.1", port=port,
        lifespan="off", ws="none", access_log=False, log_config=None,
    )
    LocalServer(config).run()


def main(argv=None):
    parser = LocalParser(prog="builder_run_mimic.py", usage="%(prog)s [--port PORT] [--mcp-url URL]",
                         description=__doc__)
    parser.add_argument("--port", type=int, default=8766, help="루프백 포트다. 0은 빈 포트를 선택한다.")
    parser.add_argument("--mcp-url", help="기존 로컬 MCP URL이다. 지정하지 않으면 임시 MCP를 시작한다.")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("invalid port")
    api_key = os.environ.get("MIMIC_API_KEY", "")
    mcp_token = os.environ.get("MIMIC_MCP_TOKEN") if args.mcp_url is not None else None
    if args.mcp_url is not None:
        try:
            url = urlsplit(args.mcp_url)
            valid = (
                url.scheme == "http" and url.port is not None and url.port > 0
                and url.netloc == f"127.0.0.1:{url.port}" and url.path == "/mcp"
                and not url.query and not url.fragment
            )
        except ValueError:
            valid = False
        if not valid or not mcp_token:
            parser.error("invalid MCP configuration")

    logging.disable(logging.CRITICAL)
    try:
        if args.mcp_url is not None:
            serve(args.port, api_key, args.mcp_url, mcp_token)
        else:
            with local_mcp() as (url, token):
                serve(args.port, api_key, url, token)
    except (ImportError, OSError, RuntimeError, ValueError):
        print("로컬 모사 서버를 시작하지 못했다.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
