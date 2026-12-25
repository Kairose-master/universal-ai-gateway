"""`/demo/ui` 화면 라우트. DEMO_MODE=1에서만 등록된다(`api.create_app`).

화면 데이터는 같은 앱의 `POST /demo/run` 응답이다(`ui_api`). 픽스처 파일과 비공개 함수를 읽지 않는다.
- `/demo/ui`, `/demo/ui/session`, `/demo/ui/audit`: S1~S3 `/demo/run` 응답.
- `/demo/ui/approval`: S3 `/demo/run` 응답의 PAY 보류·승인 기록. `denied`·`expired`는 같은 값 위에 그린 예시 상태다.
- `/demo/ui/plan`, `/demo/ui/mcp`: 이 모듈이 한 번만 등록한다. `demo_views.wants_json`이면
  `plan_view()`·`mcp_view()` JSON(docs/demo-api.md §2.6)을, 아니면 같은 데이터로 그린 HTML을 돌려준다.
화면 조회는 `/demo/run`에 `X-Demo-Read-Only: 1`을 붙여 읽기만 하므로 `/demo/state`는 바뀌지 않는다.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from .demo_views import DEMO_HTML_HEADERS, mcp_view, plan_view, wants_json
from .types import SCENARIOS

_APPROVAL_STATES = {"pending": None, "approved": None, "denied": "approval_not_owner", "expired": "capability_expired"}
_ILLUSTRATIVE_STATES = {"denied", "expired"}
_FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
_FONTS = {"PretendardVariable.woff2", "JetBrainsMono-subset.woff2"}


class SortedJSONResponse(JSONResponse):
    """JSON with sorted keys, matching the official demo view encoder."""

    def render(self, content: object) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")


def _bad(message: str) -> Response:
    return SortedJSONResponse(status_code=400, content={"error": message})


def _html(markup: str) -> HTMLResponse:
    return HTMLResponse(markup, headers={**DEMO_HTML_HEADERS, "Cache-Control": "no-store"})


def register_ui_routes(application: FastAPI) -> None:
    from . import ui_api

    @application.get("/demo/ui/assets/fonts/{name}")
    def font(name: str) -> Response:
        path = _FONT_DIR / name
        if name not in _FONTS or not path.is_file():
            return _bad("unknown asset")
        return Response(path.read_bytes(), media_type="font/woff2",
                        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})

    @application.get("/demo/ui", response_class=HTMLResponse)
    async def gallery(request: Request) -> Response:
        from .ui_gallery import render_gallery
        return _html(render_gallery(await ui_api.demo_runs(request.app)))

    @application.get("/demo/ui/approval", response_class=HTMLResponse)
    async def approval(request: Request, state: str = "pending") -> Response:
        from .ui_review import render_pending_t2
        if state not in _APPROVAL_STATES:
            return _bad("unknown state")
        response = await ui_api.demo_run(request.app, "S3")
        pending = ui_api.approval_pending(response)
        if state == "approved":
            pending = {**pending, "approver_id": pending["resource_owner"]}
        return _html(render_pending_t2(pending, state=state, detail=_APPROVAL_STATES[state], nav=True,
                                       illustrative=state in _ILLUSTRATIVE_STATES,
                                       roots=ui_api.roots(response)))

    @application.get("/demo/ui/plan")
    def plan(request: Request, scenario: str | None = None) -> Response:
        from .ui_review import render_plan_view
        try:
            data = plan_view(scenario)
        except (KeyError, TypeError, ValueError):
            if scenario is None:
                raise
            return _bad("unknown scenario")
        if wants_json(request):
            return SortedJSONResponse(content=data)
        return _html(render_plan_view(data, nav=True))

    @application.get("/demo/ui/session", response_class=HTMLResponse)
    async def session(request: Request, scenario: str = "S1") -> Response:
        from .ui_session import render_session_status
        if scenario not in SCENARIOS:
            return _bad("unknown scenario")
        response = await ui_api.demo_run(request.app, scenario)
        return _html(render_session_status(response, scenario_name=scenario, nav=True))

    @application.get("/demo/ui/audit", response_class=HTMLResponse)
    async def audit(request: Request, scenario: str = "S3") -> Response:
        from .ui_audit import render_audit_timeline
        if scenario not in SCENARIOS:
            return _bad("unknown scenario")
        response = await ui_api.demo_run(request.app, scenario)
        return _html(render_audit_timeline(response, scenario_name=scenario, nav=True))

    @application.get("/demo/ui/mcp")
    def mcp(request: Request) -> Response:
        from .ui_external_mcp import render_mcp_view
        data = mcp_view()
        if wants_json(request):
            return SortedJSONResponse(content=data)
        return _html(render_mcp_view(data, nav=True))
