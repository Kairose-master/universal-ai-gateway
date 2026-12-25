import sys, anyio
from pathlib import Path
repo = Path(sys.argv[1]); d = Path(sys.argv[2])
sys.path.insert(0, str(repo / "scripts")); sys.path.insert(0, str(repo))
import live_e2e as m
cap = []
orig = m.gateway_from_env
m.gateway_from_env = lambda: (cap.append(orig()) or cap[-1])
root = anyio.run(m.run, d, None, m.PAY_EXT_EXAMPLE)
g = cap[0]; c = g.connectors
print("root", root, "== main", root == g.audit.audit_root, "records", len(g.audit.records))
print("payment", c.payment.count, "message", getattr(c, "message", None) and c.message.count)
print([(r["tool"], r["reason_code"]) for r in g.audit.records])
