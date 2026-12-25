"""Read-only preview of the official S3 approval checkpoints."""

from collections.abc import Mapping
from html import escape

from .approval_bundle_view import bundle_view
from .crypto import KeyRegistry, use_key_registry
from .demo import S3_IR, S3_SIG
from .enforce import FIXTURES
from .plan_ir import load_ir, load_signatures
from .types import SEED_ONLY, ReasonCode


_BUNDLE_REASONS = frozenset({
    ReasonCode.OK,
    ReasonCode.APPROVAL_PENDING_LIMIT,
    ReasonCode.APPROVAL_PENDING_EXPIRED,
    ReasonCode.APPROVAL_RATE_LIMIT,
    ReasonCode.APPROVAL_ACTION_HASH_MISMATCH,
    ReasonCode.APPROVAL_NOT_OWNER,
    ReasonCode.BAD_APPROVAL_SIGNATURE,
})


_BUNDLE_STYLE = """    .bundle { margin: 1rem 0 0; border-top-color: #2c5d7c; }
    .bundle h3 { font-size: 1rem; margin: 1rem 0 .25rem; }
    .bundle ol, .bundle ul { margin: 0; padding-left: 1.25rem; overflow-wrap: anywhere; }
"""


def _bundle_reason(reason: object) -> str:
    """묶음 판정 사유 코드. 정해진 코드 밖의 값(예외·문자열)은 원문 대신 고정 표기로 바꾼다."""
    if isinstance(reason, ReasonCode) and reason in _BUNDLE_REASONS:
        return reason.value
    return "unknown"


def render_bundle_section(signed: Mapping, pending: object = (), reason: object = None) -> str:
    """LIVE-P82·P83 묶음 승인 조회 전용 구역. `bundle_view` 필드만 쓴다."""
    view = bundle_view(signed, pending)
    fields = [(key, view[key]) for key in ("owner_id", "scenario_id", "run_id", "count", "expires_at")]
    if reason is not None:
        fields.append(("reason_code", _bundle_reason(reason)))
    rows = "\n".join(
        f"          <dt>{key}</dt><dd><code>{escape(str(value))}</code></dd>"
        for key, value in fields
    )
    items = "\n".join(
        f'          <li data-pending="{"true" if item["pending"] else "false"}">'
        f'<code>{escape(str(item["action_hash"]))}</code> '
        f'{"대기 중" if item["pending"] else "대기 없음"}</li>'
        for item in view["items"]
    ) or "          <li>없음</li>"
    outside = "\n".join(
        f"          <li><code>{escape(str(action_hash))}</code></li>" for action_hash in view["outside_pending"]
    ) or "          <li>없음</li>"
    return f"""      <section class="bundle" aria-labelledby="BUNDLE" data-readonly="true">
        <h2 id="BUNDLE">묶음 승인</h2>
        <dl>
{rows}
        </dl>
        <h3>서명 목록</h3>
        <ol class="bundle-items">
{items}
        </ol>
        <h3>목록 밖 대기</h3>
        <ul class="bundle-outside">
{outside}
        </ul>
      </section>"""


def render_approval(bundle: Mapping | None = None, pending: object = (), reason: object = None) -> str:
    """S3 미리보기. `bundle`이 주어질 때만 묶음 구역을 덧붙인다."""
    plan = load_ir(FIXTURES / S3_IR)
    signatures = load_signatures(FIXTURES / S3_SIG)
    keys = KeyRegistry(demo_mode=True, use_env=False, fixture_keys=FIXTURES / "keys")
    with use_key_registry(keys):
        if plan.verify_signatures(signatures) is not ReasonCode.OK:
            raise RuntimeError("invalid official S3 plan signature")

    nodes = plan.nodes
    short_hash = plan.ir_hash[:len("sha256:") + 12] + "…"
    cards = []
    for step, title, arg_fields in (
        ("PAY", "결제", (("amount", "금액"), ("currency", "통화"), ("payee", "수취인"))),
        ("MSG", "메시지 발송", (("recipient", "수신처"),)),
    ):
        node = nodes[step]
        fields = [("도구", node["tool"])]
        fields.extend((label, node["args"][key]) for key, label in arg_fields)
        fields.extend((("위험 등급", node["risk_tier"]), ("레이블", node["label"])))
        labels = node.get("labels", {})
        for key, label in (("conf", "기밀성"), ("integ", "무결성")):
            value = labels.get(key, node.get(key))
            if value is not None:
                fields.append((label, value))
        fields.append(("IR 해시", short_hash))
        rows = "\n".join(
            f"          <dt>{label}</dt><dd><code>{escape(str(value))}</code></dd>"
            for label, value in fields
        )
        cards.append(f"""      <section aria-labelledby="{step}">
        <h2 id="{step}">{title}</h2>
        <dl>
{rows}
        </dl>
      </section>""")

    sections = "\n".join(cards)
    bundle_block = "" if bundle is None else "\n" + render_bundle_section(bundle, pending, reason)
    bundle_style = "" if bundle is None else _BUNDLE_STYLE
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>S3 승인 대기</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #f2f5f8; color: #172a38; font: 1rem/1.6 system-ui, sans-serif; }}
    main {{ max-width: 68rem; margin: 0 auto; padding: clamp(1rem, 5vw, 4rem); }}
    h1 {{ font-size: 2rem; margin: 0; }}
    h2 {{ font-size: 1.25rem; margin: 0 0 1rem; }}
    .context {{ color: #415669; margin: .25rem 0 1.5rem; }}
    .steps {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr)); gap: 1rem; }}
    section {{ background: white; border: 1px solid #cbd6df; border-top: .25rem solid #a66219;
               border-radius: .6rem; padding: 1.25rem; }}
    dl {{ display: grid; grid-template-columns: auto minmax(0, 1fr); gap: .5rem .9rem; margin: 0; }}
    dt {{ color: #415669; }}
    dd {{ margin: 0; overflow-wrap: anywhere; }}
{bundle_style}    .note {{ background: #e1ebf2; border-radius: .6rem; padding: .75rem 1.25rem; margin: 1rem 0 0; }}
  </style>
</head>
<body>
  <main>
    <h1>S3 승인 대기</h1>
    <p class="context">owner-A · 데모 시드 {SEED_ONLY} · 조회 전용 미리보기</p>
    <div class="steps">
{sections}
    </div>{bundle_block}
    <p class="note">승인에는 소유자가 서명한 Intent가 필요합니다.</p>
  </main>
</body>
</html>
"""
