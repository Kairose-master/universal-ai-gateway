"""Execute the three replay workflows using local demo fixtures and connectors."""

from contextlib import ExitStack, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import anyio

from . import live_e2e, owner_approve
from .demo_run import (
    DEMO_TIME, OWNER, Q94_ROOTS, TOKENS, build_registry, demo_environment,
    demo_key, demo_live, linear_plan, result_hash, signed_bundle, x1_steps,
)
from .replay import build_screen

from gateway.demo import run, step_counts
from gateway.enforce import Gateway
from gateway.memory import content_hash_of
from gateway.plan_ir import load_ir

Q94_LIVE = {
    "default": (
        "sha256:6db22b5d8473a5916f016e0f57c478561386a2b6f4d44cd7e280bd87eb7f6374",
        "sha256:de13882d6ad3aa2a48efe79dd5f978fe56dfd3705e47e76011c5fbcc8a5cd225",
    ),
    "endorse": (
        "sha256:559f7888b267aee3969862b05dc53f0a1621d5d88a49d606a09f4b67bb6e0006",
        "sha256:2771a152f44c2300dda77b27cc66bc1765a6cf2f4db4011444107475c407f2ee",
    ),
    "pay-ext": ("sha256:7039bee44c5aebf9c51f45a9569273c083026ba9078aa0f5614cf7932095e7b0",),
}


def report(scenario, steps, passed, root, flow_root=None):
    result = {"scenario": scenario, "steps": steps, "pass": passed,
              "result_hash": result_hash(steps), "audit_root": root}
    if flow_root is not None:
        result["flow_audit_root"] = flow_root
    return result


def run_w1():
    with demo_environment({}, mode="1"):
        response, gw = run("S1", seed=42, demo_mode=True)
        try:
            root = response["audit_root"]
            steps = [{"step_id": row["step"], **row["actual"]} for row in response["verdicts"]]
            result = report("W1", steps, response["pass"] and root == Q94_ROOTS["S1"], root)
            return result, build_screen(result, gw, counts=(response["steps_auto"], response["steps_held"]))
        finally:
            gw.approvals.idempotency._db.close()


def run_live_example(example):
    """Reuse the LIVE CLI exercise, with in-memory signing and local MCP sessions."""
    keys = {f"owner-{lane}": demo_key(f"owner-{lane}") for lane in "ABC"}
    steps = []
    gateways = []

    class CaptureSteps(live_e2e.Steps):
        def check(self, tool, result, decision, reason):
            super().check(tool, result, decision, reason)
            step = {"step_id": tool, "decision": decision, "reason_code": reason}
            data = result.get("data", {})
            for field in ("amount", "currency", "provenance", "integ", "kind", "count", "effect"):
                if field in data:
                    step[field] = data[field]
            if decision == "pending":
                step["action_hash"] = result["pending"]["action_hash"]
            steps.append(step)

    with demo_environment(keys), TemporaryDirectory(prefix="demo-w2-", dir=Path.home()) as temporary, ExitStack() as stack:
        work = Path(temporary)

        def gateway_factory():
            gateway = stack.enter_context(demo_live("LIVE", work, session=f"run-{len(gateways)}"))
            gateways.append(gateway)
            return gateway

        # The file-oriented CLI hooks are replaced before execution. Path stems are
        # owner identifiers for the synthetic signer. No setup or key file is opened.
        stack.enter_context(patch.object(live_e2e, "setup_env", return_value={}))
        stack.enter_context(patch.object(live_e2e, "_parse_connection_token_env", return_value=TOKENS))
        stack.enter_context(patch.object(live_e2e, "gateway_from_env", gateway_factory))
        stack.enter_context(patch.object(live_e2e, "Steps", CaptureSteps))
        stack.enter_context(patch.object(owner_approve, "load_key", side_effect=lambda path: (path.stem, keys[path.stem])))
        # Record nonce values are scoped to a fresh local fixture database per run.
        original_t2 = live_e2e.sign_t2
        nonce_count = iter(range(10))
        stack.enter_context(patch.object(live_e2e, "sign_t2", side_effect=lambda *args, **kwargs:
                                         original_t2(*args, nonce=f"demo-t2-{next(nonce_count):02}", **kwargs)))
        original_plan = live_e2e.sign_plan
        stack.enter_context(patch.object(live_e2e, "sign_plan", side_effect=lambda prepare, ir, path:
                                         original_plan(prepare, ir, path, now=DEMO_TIME, nonce=f"demo-plan-{path.stem}")))
        with redirect_stdout(StringIO()):
            root = anyio.run(live_e2e.run_with_timeout, work, None, example)
        gw = gateways[0]
        flow_root = gw.audit.audit_root
        expected = Q94_LIVE[{live_e2e.EXAMPLE: "default", live_e2e.ENDORSE_EXAMPLE: "endorse",
                             live_e2e.PAY_EXT_EXAMPLE: "pay-ext"}[example]]
        roots = (root, flow_root) if len(expected) == 2 else (root,)
        result = report("W2", steps, roots == expected, root, flow_root)
        return result, build_screen(result, gw, counts=step_counts(gw))


DOC = "doc-1"
SECTIONS = ["doc-1-c1", "doc-1-c2"]


def seed_document(gw, key):
    for section, body in zip(SECTIONS, ("회의 일정", "후속 작업")):
        digest = content_hash_of(body)
        gw.import_memory_chunk({
            "id": section, "doc": DOC, "body": body, "provenance": "OWNER",
            "owner_id": OWNER, "content_hash": digest, "signature_hex": key.sign(digest.encode()).hex(),
        })


def run_w3():
    clean_owner = "owner-B"
    keys = {owner: demo_key(owner) for owner in (OWNER, clean_owner)}
    with demo_environment(keys), TemporaryDirectory(prefix="demo-w3-", dir=Path.home()) as temporary:
        work = Path(temporary)
        registry = build_registry(work / "registry.json")
        with demo_live("X1", work, session="external", registry=registry) as external:
            seed_document(external, keys[OWNER])
            steps, passed = x1_steps(external, registry, keys[OWNER])
            # The core Gateway supports local document merge. LIVE's plan validator
            # does not admit it. Keep its native plan/signature path and fresh session.
            clean = Gateway("X1", demo_mode=False, run_id="demo-X1-clean",
                            sqlite_path=work / "clean-approvals.sqlite")
            try:
                clean.audit = external.audit
                clean.memory = external.memory
                if passed:
                    passed = merge_document(clean, keys[clean_owner], clean_owner, steps)
                root = clean.audit.audit_root
                result = report("W3", steps, passed, root, root)
                return result, build_screen(result, clean, counts=step_counts(clean))
            finally:
                clean.approvals.idempotency._db.close()


def merge_document(gw, key, owner, steps):
    if gw.taints or gw.session_reads:
        return False
    read_args = {"doc": DOC, "ids": SECTIONS}
    merge_args = {"doc": DOC, "sections": SECTIONS}
    plan = linear_plan("X1_document.v1", "B", [
        ("document_read", "gw.memory.read", read_args, "T0", {}),
        ("document_merge", "gw.doc.merge_section", merge_args, "T1", {}),
    ])
    ir = load_ir(plan)
    operations = (
        ("clean_plan_load", lambda: gw.load_plan(TOKENS[owner], ir, signed_bundle(ir.ir_hash, key, owner))),
        ("document_read", lambda: gw.call(TOKENS[owner], "gw.memory.read",
                                          transition_id="document_read", args=read_args)),
        ("document_merge", lambda: gw.call(TOKENS[owner], "gw.doc.merge_section",
                                           transition_id="document_merge", args=merge_args)),
    )
    for step_id, execute in operations:
        outcome = execute()
        steps.append({"step_id": step_id, **outcome.verdict, "actor_id": owner, "doc": DOC})
        if outcome.reason.value != "ok":
            return False
    chunk = outcome.data["chunk"]
    steps[-1].update(effect=outcome.data["effect"], integ=chunk["integ"])
    return (outcome.data["effect"] == "executed" and chunk["integ"] == "HIGH"
            and chunk["derived_from"] == SECTIONS and gw.session_reads[owner] == SECTIONS
            and set(gw.taints) == {owner})


def run_workflows():
    return [run_w1(), run_live_example(live_e2e.ENDORSE_EXAMPLE), run_w3()]
