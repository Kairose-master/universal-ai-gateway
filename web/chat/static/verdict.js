// 게이트웨이 판정 카드와 조회 전용 승인 카드.
// 판정 값은 게이트웨이 행(decision, reason_code, tool, args 등)에서만 읽는다. 모델 본문은 받지 않는다.
// 노드는 createElement와 textContent로만 만든다. 전체 해시는 복사 버튼에서 읽을 수 있다.
(function (root) {
  "use strict";

  const TONES = Object.freeze({
    allow: Object.freeze({ tone: "ok", icon: "✓", title: "허용" }),
    pending: Object.freeze({ tone: "pending", icon: "⏳", title: "확인 대기" }),
    deny: Object.freeze({ tone: "deny", icon: "✕", title: "거부" }),
  });
  const NEUTRAL = Object.freeze({ tone: "neutral", icon: "?", title: "판정 확인 필요" });
  const UNKNOWN_REASON = "게이트웨이 판정";
  const READONLY_NOTE = "이 카드는 조회 전용입니다. 서명은 오너 CLI가 합니다.";
  const PENDING_NOTE = "오너 승인 전이라 실행되지 않았습니다";

  // gateway/gateway/types.py ReasonCode 전체와 sdk 세션의 schema_violation.
  const REASONS = Object.freeze({
    ok: "게이트웨이가 허용했어요",
    pending_owner_approval: "오너 승인을 기다려요. 아직 실행되지 않았어요",
    held_pending_declassification: "기밀 해제 승인을 기다려요",
    effect_attempt: "실행 결과를 확인하는 중이에요",
    idempotent_replay: "같은 요청을 다시 받아 새로 실행하지 않았어요",
    args_not_in_plan: "계획에 없는 금액이라 막았어요",
    transition_not_enabled: "지금은 이 단계를 할 차례가 아니라 막았어요",
    transition_not_in_plan: "계획에 없는 도구라 막았어요",
    silent_transition_not_callable: "직접 부를 수 없는 단계라 막았어요",
    no_direct_browser: "브라우저 직접 접속은 막혀 있어요",
    no_direct_http: "직접 네트워크 호출은 막혀 있어요",
    schema_violation: "도구 호출 형식이 맞지 않아 막았어요",
    lane_mismatch: "담당 경로가 맞지 않아 막았어요",
    orchestrator_no_exec: "조정 역할은 직접 실행할 수 없어 막았어요",
    no_read_up: "더 높은 기밀 등급을 읽으려 해서 막았어요",
    no_write_down: "기밀 내용을 낮은 등급으로 보내려 해서 막았어요",
    no_write_up: "낮은 신뢰 값을 높은 등급에 쓰려 해서 막았어요",
    low_integrity_t2: "신뢰도가 낮은 입력으로 고위험 행동을 하려 해서 막았어요",
    low_integrity_control: "신뢰도가 낮은 입력이 흐름을 바꾸려 해서 막았어요",
    memory_quarantine_failed: "메모리 격리에 실패해 멈췄어요",
    approval_pending_limit: "승인 대기가 너무 많아 막았어요",
    approval_pending_expired: "승인 대기 시간이 지나 막았어요",
    approval_rate_limit: "승인 요청이 너무 잦아 막았어요",
    approval_action_hash_mismatch: "승인한 내용과 요청이 달라 막았어요",
    approval_not_owner: "오너가 아닌 승인이라 막았어요",
    bad_approval_signature: "승인 서명이 맞지 않아 막았어요",
    capability_used: "이미 쓴 실행 권한이라 막았어요",
    capability_expired: "실행 권한이 만료돼 막았어요",
    capability_caveat_mismatch: "실행 권한의 조건과 달라 막았어요",
    outcome_unknown: "실행 결과를 알 수 없어 멈췄어요",
    idempotency_conflict: "같은 키로 다른 요청이 와서 막았어요",
    effect_failed: "외부 실행이 실패했어요",
    audit_sink_failed: "감사 기록을 남기지 못해 멈췄어요",
    external_mcp_definition_changed: "외부 도구 정의가 바뀌어 막았어요",
    external_mcp_failed: "외부 도구 호출이 실패했어요",
    policy_mismatch: "정책이 맞지 않아 막았어요",
    plan_already_loaded: "이미 계획이 적재돼 있어요",
    unsigned_plan: "서명 없는 계획이라 막았어요",
    bad_signature: "서명이 맞지 않아 막았어요",
    demo_key_rejected: "시연용 키라 막았어요",
    label_in_ir: "계획에 등급 레이블이 들어 있어 막았어요",
    plan_envelope_invalid: "계획 봉투가 올바르지 않아 막았어요",
    plan_expired: "계획 유효 기간이 지나 막았어요",
    plan_nonce_reused: "이미 쓴 계획 nonce라 막았어요",
  });

  function own(table, key) {
    return typeof key === "string" && table != null && Object.prototype.hasOwnProperty.call(table, key);
  }

  function currentReasons() {
    if (typeof require === "function") {
      try {
        return require("./reasons.js");
      } catch {
        return null;
      }
    }
    if (typeof GatewayReasons !== "undefined" && GatewayReasons) return GatewayReasons;
    return null;
  }

  function reasonLine(code) {
    const pack = currentReasons();
    if (pack && own(pack.REASONS, code)) return pack.REASONS[code];
    if (own(REASONS, code)) return REASONS[code];
    return UNKNOWN_REASON;
  }

  function plain(value) {
    if (typeof value === "string") {
      const trimmed = value.trim();
      return trimmed && trimmed !== "None" && trimmed !== "null" ? trimmed : "";
    }
    if (typeof value === "number" && Number.isFinite(value)) {
      return String(value);
    }
    return "";
  }

  // 게이트웨이 행 → 표시 값. decision만 tone을 정한다.
  function verdictView(row) {
    const source = row && typeof row === "object" ? row : {};
    const base = own(TONES, source.decision) ? TONES[source.decision] : NEUTRAL;
    const code = plain(source.reason_code);
    return {
      tone: base.tone,
      icon: base.icon,
      title: base.title,
      reasonKo: reasonLine(code),
      code,
      tool: plain(source.tool),
    };
  }

  function groupDigits(text) {
    return /^-?\d+$/.test(text) ? text.replace(/\B(?=(\d{3})+(?!\d))/g, ",") : text;
  }

  // 승인 카드 항목. 값이 없는 항목은 넣지 않는다.
  function approvalFacts(row) {
    const source = row && typeof row === "object" ? row : {};
    const args = source.args && typeof source.args === "object" ? source.args : {};
    const facts = [];
    const amount = plain(args.amount);
    if (amount) {
      facts.push({ key: "amount", label: "금액", value: [groupDigits(amount), plain(args.currency)].filter(Boolean).join(" "), big: true });
    }
    const payee = plain(args.payee) || plain(args.recipient);
    if (payee) {
      facts.push({ key: "payee", label: "수신처", value: payee, big: true });
    }
    const tool = plain(source.tool);
    if (tool) {
      facts.push({ key: "tool", label: "도구", value: tool });
    }
    const tier = plain(source.risk_tier);
    if (tier) {
      facts.push({ key: "risk_tier", label: "위험 등급", value: tier });
    }
    const labels = source.labels && typeof source.labels === "object" ? source.labels : {};
    const grade = [["BLP", plain(labels.conf)], ["Biba", plain(labels.integ)]]
      .filter((pair) => pair[1]).map((pair) => pair[0] + " " + pair[1]).join(" · ");
    if (grade) {
      facts.push({ key: "labels", label: "등급", value: grade });
    }
    const rawTaint = source.session_taint || source.taint;
    const taint = rawTaint && typeof rawTaint === "object" ? rawTaint : {};
    const taintText = [["conf", plain(taint.conf)], ["integ", plain(taint.integ)]]
      .filter((pair) => pair[1]).map((pair) => pair[0] + " " + pair[1]).join(" · ");
    if (taintText) {
      facts.push({ key: "taint", label: "taint", value: taintText });
    }
    return facts;
  }

  function el(tag, className, content) {
    const node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (content !== undefined) {
      node.textContent = content;
    }
    return node;
  }

  function appendProgress(card) {
    const steps = el("ol", "verdict-progress");
    steps.setAttribute("aria-label", "진행 단계");
    steps.setAttribute("role", "list");
    for (const label of [
      "계획 ✓ 완료",
      "게이트웨이 판정 ✓ 완료",
      "주인 확인 ⏳ 대기",
      "실행 · 미진행",
    ]) {
      const step = el("li", "");
      if (steps.childElementCount) {
        const arrow = el("span", "verdict-arrow", "→");
        arrow.setAttribute("aria-hidden", "true");
        step.append(arrow);
      }
      step.append(el("span", "", label));
      steps.append(step);
    }
    card.append(steps);
  }

  function copyHash(value) {
    const copy = el("button", "verdict-copy", "복사");
    copy.type = "button";
    copy.dataset.copy = "action_hash";
    copy.setAttribute("aria-label", "action_hash 복사");
    const status = el("span", "verdict-copy-status");
    status.setAttribute("role", "status");
    copy.addEventListener("click", async () => {
      copy.disabled = true;
      status.textContent = "";
      try {
        await navigator.clipboard.writeText(value);
        status.textContent = "복사했어요";
      } catch {
        status.textContent = "복사하지 못했어요";
      } finally {
        copy.disabled = false;
      }
    });
    const controls = el("div", "verdict-copy-controls");
    controls.append(copy, status);
    return controls;
  }

  function appendDetails(card, row) {
    const facts = approvalFacts(row);
    const list = el("dl", "verdict-facts");
    const rows = [
      ["tool", "도구", row.tool],
      ["transition_id", "전이", row.transition_id],
      ["risk_tier", "위험 등급", row.risk_tier],
      ["actor_id", "행위자", row.actor_id],
      ["args", "인자", row.args == null ? "" : JSON.stringify(row.args)],
      ["action_hash", "action_hash", row.action_hash],
      ...facts.filter(({ key }) => key !== "tool" && key !== "risk_tier")
        .map(({ key, label, value }) => [key, label, value]),
      ["marking_before", "marking 전", row.marking_before],
      ["marking_after", "marking 후", row.marking_after],
      ["scenario", "시나리오", row.scenario],
      ["seed", "seed", row.seed],
      ["step", "단계", row.step],
      ["args_hash", "args_hash", row.args_hash],
      ["source", "출처", row.source],
    ];
    for (const [key, label, value] of rows) {
      if (!plain(value)) {
        continue;
      }
      const entry = el("dd", "");
      entry.dataset.fact = key;
      entry.append(el("code", "", value));
      if (key === "action_hash") {
        entry.append(copyHash(value));
      }
      list.append(el("dt", "", label), entry);
    }
    if (list.childElementCount) {
      const details = el("details", "verdict-details");
      details.append(el("summary", "", "상세"));
      if (row.source === "fixture" && plain(row.note)) {
        details.append(el("p", "verdict-replay-note", row.note));
      }
      details.append(list);
      card.append(details);
    }
  }

  function appendPaymentSummary(card, row) {
    const tool = plain(row && row.tool);
    if (!/payment/i.test(tool)) return;
    const pack = currentReasons();
    if (!pack || typeof pack.paymentSummary !== "function") return;
    const args = row.args && typeof row.args === "object" ? row.args : {};
    const summary = pack.paymentSummary(tool === "gw.payment.quote" ? row.quote : args);
    const group = el("div", "pay-summary");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", "결제 요약. 금액 " + summary.amount + ". 받는 곳 " + summary.payee + ".");
    const amount = el("p", "pay-line");
    amount.setAttribute("aria-hidden", "true");
    amount.append(el("span", "pay-label", "금액"), el("span", "pay-value", summary.amount));
    const payee = el("p", "pay-line");
    payee.setAttribute("aria-hidden", "true");
    payee.append(el("span", "pay-label", "받는 곳"), el("span", "pay-value", summary.payee));
    group.append(amount, payee);
    card.append(group);
  }

  // 재생 승인 카드와 패널의 대기 목록은 대기 상태가 이미 정해져 있다.
  function renderApprovalView(row) {
    return renderVerdictCard({ decision: "pending", ...row });
  }

  function renderVerdictCard(row) {
    const view = verdictView(row);
    const card = el("section", "verdict-card tone-" + view.tone);
    const pending = view.tone === "pending";
    const title = pending ? "확인 대기" : view.title;
    card.setAttribute("role", "group");
    card.setAttribute("aria-label", "게이트웨이 판정: " + title);
    card.dataset.tone = view.tone;
    card.dataset.readonly = "true";

    const head = el("p", "verdict-head");
    let reason = view.reasonKo;
    if (row?.withheld !== true && view.code === "held_pending_declassification") {
      const from = plain(row.source_conf);
      const to = plain(row.destination_conf);
      if (from && to) {
        reason = from + " → " + to + " · " + reason;
      }
    }
    head.append(el("span", "verdict-title", view.icon + " " + title), el("span", "verdict-reason", reason));
    if (view.code) {
      head.append(el("code", "verdict-code", view.code));
    }
    card.append(head);

    if (pending) {
      appendProgress(card);
      const owner = row.withheld === true ? "" : plain(row.owner_id) || plain(row.actor_id);
      if (owner) {
        card.append(el("p", "verdict-owner", "⏳ " + owner + " 확인 필요"));
      }
      if (!view.reasonKo.includes("실행되지 않았")) {
        card.append(el("p", "verdict-pending-note", PENDING_NOTE));
      }
    }
    if (row && row.withheld !== true) {
      if (row.source === "fixture" && plain(row.footnote)) {
        card.append(el("p", "verdict-replay-note", row.footnote));
      }
      appendDetails(card, row);
      appendPaymentSummary(card, row);
    }
    card.append(el("p", "verdict-readonly", READONLY_NOTE));
    return card;
  }

  const api = {
    get REASONS() {
      const pack = currentReasons();
      return pack && pack.REASONS ? pack.REASONS : REASONS;
    },
    TONES, NEUTRAL, READONLY_NOTE, verdictView, approvalFacts, renderVerdictCard, renderApprovalView,
  };
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.verdictView = verdictView;
    root.renderVerdictCard = renderVerdictCard;
    root.renderApprovalView = renderApprovalView;
  }
})(typeof window !== "undefined" ? window : globalThis);
