FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

WORKDIR /app

ENV GATEWAY_MCP_HTTP_HOST=0.0.0.0 \
    BUILDER_PORT=8765 \
    DEMO_MODE=1 \
    GATEWAY_SCENARIO=S1 \
    GATEWAY_SQLITE_PATH=/tmp/gateway.sqlite3 \
    PYTHONPATH=/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Exact versions for every runtime package; see the header of the lock file.
COPY deploy/requirements.lock ./
RUN python -m pip install --no-cache-dir --no-compile --no-deps --require-hashes -r requirements.lock \
    && python -m pip check

COPY gateway/gateway/ gateway/
COPY gateway/adapters/ adapters/
COPY gateway/fixtures/ fixtures/
COPY gateway/policies/ policies/
COPY deploy/__init__.py deploy/builder_app.py deploy/mcp_alias.py deploy/endpoint_check.py deploy/healthcheck.py deploy/token_policy.py deploy/session_isolation.py deploy/mesh_tools.py deploy/tool_probe.py deploy/tool_text.py deploy/result_guard.py deploy/discovery_gate.py deploy/
COPY mesh/__init__.py mesh/assistant.py mesh/certissue.py mesh/common.py mesh/gateway_node.py mesh/meetup.py mesh/messaging.py mesh/
COPY mesh/rules/ mesh/rules/

USER 10001:10001
EXPOSE 8765
# The listener opens only after build_app() and the lifespan startup finish, so a
# fresh container fails probes until then; --start-period keeps those from counting.
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --retries=3 \
    CMD ["python", "-m", "deploy.healthcheck", "--default-url", "http://127.0.0.1:8765/healthz"]
CMD ["python", "-m", "deploy.builder_app"]
