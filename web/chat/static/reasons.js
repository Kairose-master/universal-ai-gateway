// 채팅 판정 사유의 한국어 설명과 결제 요약.
// 판정 값(decision)은 여기서 만들지 않는다.
(function (root) {
  "use strict";

  const MISSING = "확인 필요";
  const BADGES = Object.freeze({
    allow: "✓ 허용",
    pending: "⏳ 확인 대기",
    deny: "✕ 거부",
    info: "ℹ",
  });

  // gateway/gateway/types.py ReasonCode 와 규격 §3 코드.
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
    no_write_down: "더 낮은 등급에는 쓸 수 없어 거부",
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
    waiting_confirm: "주인 확인을 기다림",
    missing_owner_signature: "주인 서명이 없어 거부",
    not_your_confirmation: "다른 주인의 확인 차례라 거부",
    not_owner: "주인이 아니라 거부",
  });

  function own(code) {
    return typeof code === "string" && Object.prototype.hasOwnProperty.call(REASONS, code);
  }

  function explain(code) {
    return own(code) ? REASONS[code] : "";
  }

  function plain(value) {
    if (typeof value === "boolean") {
      return "";
    }
    if (typeof value === "number" && Number.isFinite(value)) {
      return Number.isInteger(value) ? String(value) : String(value);
    }
    if (typeof value === "string") {
      const trimmed = value.trim();
      const lowered = trimmed.toLowerCase();
      if (!trimmed || lowered === "none" || lowered === "null") {
        return "";
      }
      return trimmed;
    }
    return "";
  }

  function groupDigits(text) {
    return /^-?\d+$/.test(text) ? text.replace(/\B(?=(\d{3})+(?!\d))/g, ",") : text;
  }

  function paymentSummary(args) {
    const source = args && typeof args === "object" && !Array.isArray(args) ? args : {};
    const amount = plain(source.amount);
    const currency = plain(source.currency);
    let shown = MISSING;
    if (amount) {
      const grouped = groupDigits(amount);
      shown = currency ? grouped + " " + currency : grouped;
    }
    let payee = "";
    for (const key of ["payee", "recipient", "merchant"]) {
      payee = plain(source[key]);
      if (payee) {
        break;
      }
    }
    return { amount: shown, payee: payee || MISSING };
  }

  const api = { BADGES, REASONS, MISSING, explain, paymentSummary, groupDigits };
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  root.GatewayReasons = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
