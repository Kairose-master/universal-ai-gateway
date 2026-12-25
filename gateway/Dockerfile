FROM python:3.12-slim AS runtime

WORKDIR /app

ENV DEMO_MODE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml ./
RUN python - <<'PY'
import subprocess
import sys
import tomllib

with open("pyproject.toml", "rb") as project:
    dependencies = tomllib.load(project)["project"]["dependencies"]

subprocess.check_call([
    sys.executable, "-m", "pip", "install", "--no-cache-dir", "--no-compile", *dependencies
])
PY

COPY gateway/ gateway/
COPY adapters/ adapters/
COPY fixtures/ fixtures/
COPY policies/ policies/

FROM runtime AS mcp
ENV GATEWAY_SCENARIO=S1 \
    GATEWAY_MCP_HTTP_HOST=0.0.0.0 \
    GATEWAY_SQLITE_PATH=/tmp/gateway.sqlite3

COPY scripts/endpoint_watch.py scripts/mcp_http_smoke.py scripts/smoke_container.sh scripts/

USER 10001:10001
EXPOSE 8765
CMD ["python", "-m", "adapters.mcp_server", "--http"]

FROM runtime AS demo-api
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "gateway.start_http"]
