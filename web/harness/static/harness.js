/* 화면은 응답 필드를 표시한다. 등급, 서명, 오염, No Write Down은 다시 계산하지 않는다. */
(function (factory) {
  "use strict";

  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    api.start();
  }
})(function () {
  "use strict";

  const OWNERS = ["owner-A", "owner-B", "owner-C"];
  const ADAPTERS = ["anthropic", "gemini", "mcp", "openai"];
  const STATUSES = ["done", "ready", "waiting_confirm", "blocked"];
  const ROUTES = [
    ["GET", "/plaza/api/state"],
    ["POST", "/plaza/api/attach"],
    ["POST", "/plaza/api/advance"],
    ["POST", "/plaza/api/confirm"],
    ["GET", "/plaza/api/audit"],
    ["POST", "/plaza/api/reset"],
    ["POST", "/plaza/api/run"],
  ];
  const ROUTE_INDEX = { state: 0, attach: 1, advance: 2, confirm: 3, audit: 4, reset: 5, run: 6 };
  const ERRORS = {
    body_too_large: ["요청 본문이 4096바이트를 넘었다.", "내용을 줄인 뒤 다시 보내라."],
    not_found: ["요청한 경로가 없다.", "화면을 다시 불러라."],
    method_not_allowed: ["이 경로에서 허용되지 않은 메서드다.", "화면의 버튼으로 다시 요청하라."],
    invalid_json: ["요청 본문이 JSON이 아니다.", "입력을 고친 뒤 다시 보내라."],
    invalid_input: ["주인 또는 어댑터를 받아들이지 않았다.", "목록의 어댑터를 골라 다시 꽂아라."],
    not_your_confirmation: ["이 확인은 대기 중인 주인의 차례가 아니다.", "대기 중인 주인의 확인 버튼을 눌러라."],
    blocked: ["세 주인이 꽂히기 전에는 실행이 막혀 있다.", "주인 A·B·C의 어댑터를 모두 꽂아라."],
    network: ["서버에 연결하지 못했다.", "같은 화면에서 다시 시도하라."],
    unreadable: ["응답 본문을 읽지 못했다.", "같은 화면에서 다시 시도하라."],
  };
  const LIVE_NOTICE = {
    cause: "키가 없어 실제 AI를 쓸 수 없다.",
    action: "재현으로 바꾸지 않았다. 키를 준비한 뒤 다시 시도하라.",
  };

  const SETUP_KEY = "kg-harness-setup";
  const PRESENTATION_PATH = "/plaza/api/presentation";

  const view = {
    state: {
      seed: 42,
      owners: OWNERS.slice(),
      attached: {},
      steps: [],
      next: null,
      done: false,
    },
    audit: { rows: [], summary: { ok: false, nodes: {}, links: 0, rows: 0 } },
    selection: {},
    notices: blankNotices(),
    trace: {},
    cardNotice: null,
    assistantMode: "replay",
    modeNotice: null,
    setupOpen: false,
    busy: false,
  };
  let loading = false;
  let reasonApi = null;

  function reasons() {
    if (reasonApi) return reasonApi;
    if (typeof HarnessReasons === "object" && HarnessReasons && typeof HarnessReasons.text === "function") {
      reasonApi = HarnessReasons;
      return reasonApi;
    }
    if (typeof require === "function" && typeof __dirname === "string") {
      try {
        reasonApi = require(__dirname + "/reasons.js");
        return reasonApi;
      } catch (error) {
        reasonApi = { text: function () { return ""; }, stepOf: function () { return null; } };
        return reasonApi;
      }
    }
    reasonApi = { text: function () { return ""; }, stepOf: function () { return null; } };
    return reasonApi;
  }

  function blankNotices() {
    return { page: null, owners: null, steps: null, confirms: null, audit: null };
  }

  function esc(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function plain(value, limit) {
    if (typeof value !== "string") return "";
    return esc(value.replace(/[\u0000-\u001f\u007f]/g, "").slice(0, limit));
  }

  const TAINT_LABEL = /^(.*), owner-([ABC]) taint L3$/;

  function labelHtml(value, limit) {
    if (typeof value !== "string") return "";
    const clean = value.replace(/[\u0000-\u001f\u007f]/g, "").slice(0, limit);
    const match = TAINT_LABEL.exec(clean);
    if (!match) return esc(clean);
    const head = match[1].endsWith(" 읽기") ? match[1].slice(0, -3) + "을 읽어" : match[1];
    const ko = head + " 주인 " + match[2] + "의 세션 오염도가 개인 기밀이 됨";
    const codeText = "owner-" + match[2] + " taint L3";
    return '<span class="label-ko">' + esc(ko) + '</span> <span class="label-code">' + esc(codeText) + "</span>";
  }

  function num(value) {
    return Number.isInteger(value) && value >= 0 && value <= 1000000000 ? String(value) : "";
  }

  function pad2(value) {
    const text = num(value);
    if (!text) return "";
    return text.length >= 2 ? text : "0" + text;
  }

  function code(value, pattern) {
    return typeof value === "string" && pattern.test(value) ? value : "";
  }

  function hash8(record) {
    if (!record || typeof record !== "object") return "";
    const raw = record.attach_hash;
    if (typeof raw !== "string") return "";
    const head = raw.slice(0, 8);
    return /^[0-9a-f]{8}$/.test(head) ? head : "";
  }

  function hexBody(value) {
    if (typeof value !== "string") return "";
    const bare = value.slice(0, 7) === "sha256:" ? value.slice(7) : value;
    return /^[0-9a-f]{8,64}$/.test(bare) ? bare : "";
  }

  function root16(value) {
    const bare = hexBody(value);
    if (!bare || /^0+$/.test(bare.slice(0, 16))) return "";
    return bare.slice(0, 16);
  }

  function flag(on) {
    return on ? ' data-enabled="true"' : ' data-enabled="false" disabled';
  }

  function confirmEnabled(state, owner) {
    if (!OWNERS.includes(owner)) return false;
    const steps = state && Array.isArray(state.steps) ? state.steps : [];
    return steps.some((step) => step && step.status === "waiting_confirm" && step.confirm_by === owner);
  }

  function attachEnabled(state) {
    if (!state || state.done === true) return false;
    const steps = Array.isArray(state.steps) ? state.steps : [];
    return !steps.some((step) => step && (step.status === "done" || step.status === "waiting_confirm"));
  }

  function advanceEnabled(state) {
    if (!state || state.done === true) return false;
    const attached = state.attached && typeof state.attached === "object" ? state.attached : {};
    const listed = Array.isArray(state.owners) ? state.owners.filter((owner) => OWNERS.includes(owner)) : [];
    const required = listed.length >= 2 ? listed : OWNERS;
    if (!required.every((owner) => hash8(attached[owner]))) return false;
    const steps = Array.isArray(state.steps) ? state.steps : [];
    if (steps.some((step) => step && step.status === "waiting_confirm")) return false;
    return steps.some((step) => step && step.status === "ready");
  }

  function errorNotice(codeName) {
    const pair = Object.prototype.hasOwnProperty.call(ERRORS, codeName) ? ERRORS[codeName] : ERRORS.unreadable;
    return { cause: pair[0], action: pair[1] };
  }

  function liveNotice(status) {
    if (status === 409) return { keepMode: true, notice: { cause: LIVE_NOTICE.cause, action: LIVE_NOTICE.action } };
    return { keepMode: true, notice: null };
  }

  function runMeta(state) {
    const parts = [];
    if (Number.isInteger(state.seed) && state.seed >= 0 && state.seed <= 1000000000) {
      parts.push("시드 " + state.seed);
    }
    if (typeof state.run_id === "string" && /^[a-z0-9-]{1,32}$/.test(state.run_id)) {
      parts.push("실행 " + state.run_id);
    }
    return parts.join(" · ");
  }

  function confirmMark(state, owner) {
    const steps = state && Array.isArray(state.steps) ? state.steps : [];
    const waiting = steps.some((step) => step && step.status === "waiting_confirm" && step.confirm_by === owner);
    if (waiting) return ["waiting", "⏳ 확인 대기"];
    if (state && state.done === true) return ["done", "✓ 확인"];
    return ["idle", "· 미진행"];
  }

  function waitingOwner(state) {
    const steps = state && Array.isArray(state.steps) ? state.steps : [];
    for (const step of steps) {
      if (!step || step.status !== "waiting_confirm") continue;
      if (OWNERS.includes(step.confirm_by)) return step.confirm_by;
    }
    return "";
  }

  function ownerSlot(state) {
    const attached = state.attached;
    const owners = state.owners;
    if (!attached || typeof attached !== "object" || Array.isArray(attached)) return "";
    let total = "";
    if (Number.isInteger(owners) && owners >= 0 && owners <= 1000000000) total = String(owners);
    else if (Array.isArray(owners)) total = String(owners.length);
    else return "";
    let count = 0;
    for (const key of Object.keys(attached)) {
      const record = attached[key];
      if (record && typeof record === "object" && !Array.isArray(record)) count += 1;
    }
    return "주인 " + count + "/" + total + " 꽂힘";
  }

  function stepSlot(state) {
    const steps = state.steps;
    if (!Array.isArray(steps) || steps.length === 0) return "";
    const total = steps.length;
    let current = null;
    if (Number.isInteger(state.next) && state.next >= 0 && state.next <= 1000000000) current = state.next;
    else if (state.done === true) current = total;
    if (current === null) return "";
    return "단계 " + current + "/" + total;
  }

  function chainHash(summary) {
    const nodes = summary.nodes;
    if (!nodes || typeof nodes !== "object" || Array.isArray(nodes)) return "";
    const names = Object.keys(nodes).sort();
    for (const name of names) {
      const bare = hexBody(nodes[name]);
      if (!bare) continue;
      const head = bare.slice(0, 8);
      if (/^0+$/.test(head)) continue;
      return head;
    }
    return "";
  }

  function root9(summary) {
    const nodes = summary && summary.nodes;
    if (!nodes || typeof nodes !== "object" || Array.isArray(nodes)) return "";
    const names = Object.keys(nodes).sort();
    for (const name of names) {
      const bare = hexBody(nodes[name]);
      if (!bare || bare.length < 9) continue;
      const head = bare.slice(0, 9);
      if (/^0+$/.test(head)) continue;
      return head;
    }
    return "";
  }

  function chainSlot(audit) {
    const summary = audit.summary;
    if (!summary || typeof summary !== "object" || Array.isArray(summary)) return "";
    const hash = chainHash(summary);
    if (summary.ok === true) return hash ? "감사 체인 ✓ " + hash : "감사 체인 ✓";
    if (summary.ok === false) return hash ? "감사 체인 fail " + hash : "감사 체인 fail";
    return hash ? "감사 체인 " + hash : "";
  }

  function seedSlot(state) {
    if (Number.isInteger(state.seed) && state.seed >= 0 && state.seed <= 1000000000) {
      return "seed " + state.seed;
    }
    return "";
  }

  function letterOf(owner) {
    return owner.slice(6);
  }

  function verdictFor(step, trace) {
    if (!step || !trace || typeof trace !== "object") return null;
    const item = trace[String(step.n)] || trace[step.n];
    if (!item || typeof item !== "object") return null;
    if (item.decision !== "allow" && item.decision !== "deny" && item.decision !== "pending") return null;
    return {
      decision: item.decision,
      reason: typeof item.reason === "string" ? item.reason : "",
      op: typeof item.op === "string" ? item.op : "",
    };
  }

  /* 새로 연 화면은 서버 presentation.decisions의 판정 문자열을 배지로 옮긴다. */
  function traceFromDecisions(presentation) {
    const nested = presentation && typeof presentation === "object" && !Array.isArray(presentation) && presentation.decisions;
    const source = nested && typeof nested === "object" && !Array.isArray(nested) ? nested : presentation;
    if (!source || typeof source !== "object" || Array.isArray(source)) return {};
    const trace = {};
    for (const key of Object.keys(source)) {
      if (!/^[0-9]{1,10}$/.test(key)) continue;
      const item = source[key];
      if (!item || typeof item !== "object" || Array.isArray(item)) continue;
      if (item.decision !== "allow" && item.decision !== "deny" && item.decision !== "pending") continue;
      const reason = typeof item.reason === "string" && /^[a-z0-9_-]{1,64}$/.test(item.reason) ? item.reason : "";
      const op = typeof item.op === "string" && /^[a-z0-9._-]{1,64}$/.test(item.op) ? item.op : "";
      trace[String(Number(key))] = { decision: item.decision, reason: reason, op: op };
    }
    return trace;
  }

  function resetRequest(mode, owners) {
    const count = owners === 2 ? 2 : 3;
    return { assistant_mode: mode === "live" ? "live" : "replay", owners: count };
  }

  function badgeView(status, verdict) {
    const known = STATUSES.includes(status) ? status : "unknown";
    if (known === "waiting_confirm") return { status: known, mark: "wait", text: "⏳ 확인 대기" };
    if (known === "ready") return { status: known, mark: "info", text: "ℹ 준비" };
    if (known === "blocked") return { status: known, mark: "info", text: "ℹ 막힘" };
    if (known === "done" && verdict && verdict.decision === "deny") return { status: known, mark: "deny", text: "✕ 거부" };
    if (known === "done" && verdict && verdict.decision === "allow") return { status: known, mark: "ok", text: "✓ 허용" };
    if (known === "done" && verdict && verdict.decision === "pending") return { status: known, mark: "wait", text: "⏳ 확인 대기" };
    if (known === "done") return { status: known, mark: "info", text: "ℹ 마침" };
    return { status: known, mark: "info", text: "ℹ" };
  }

  function reasonLine(reason) {
    const clean = code(reason, /^[a-z0-9_-]{1,64}$/);
    if (!clean) return "";
    const ko = reasons().text(clean);
    const koHtml = ko ? ` <span class="reason-ko">${esc(ko)}</span>` : "";
    return `<span class="reason-line"><span class="reason-code">${esc(clean)}</span>${koHtml}</span>`;
  }

  function confirmReasonLine(reason) {
    const clean = code(reason, /^[a-z0-9_-]{1,64}$/);
    if (!clean) return "";
    const ko = reasons().text(clean);
    if (!ko) return `<span class="reason-line"><span class="reason-code">${esc(clean)}</span></span>`;
    return `<span class="reason-line"><span class="reason-ko">${esc(ko)}</span> <span class="reason-code">${esc(clean)}</span></span>`;
  }

  function currentStepNumber(state) {
    const steps = state && Array.isArray(state.steps) ? state.steps : [];
    for (const step of steps) {
      if (step && step.status === "waiting_confirm" && Number.isInteger(step.n)) return step.n;
    }
    for (const step of steps) {
      if (step && step.status === "ready" && Number.isInteger(step.n)) return step.n;
    }
    if (state && Number.isInteger(state.next)) return state.next;
    return null;
  }

  function ownersIn(label) {
    const match = /주인 ([A-C](?:·[A-C])*)/.exec(label);
    if (!match) return { author: "", confirmers: "" };
    const names = match[1].split("·").map((letter) => "주인 " + letter);
    return { author: names[0], confirmers: names.join(", ") };
  }

  function sharedItems(state, trace) {
    const steps = state && Array.isArray(state.steps) ? state.steps : [];
    const items = [];
    for (const step of steps) {
      if (!step || step.status !== "done" || typeof step.label !== "string") continue;
      const verdict = verdictFor(step, trace);
      if (verdict && verdict.decision !== "allow") continue;
      if (step.label.indexOf("공용") < 0) continue;
      const quote = /'([^']{1,120})'/.exec(step.label);
      if (!quote) continue;
      const who = ownersIn(step.label);
      if (!who.author) continue;
      items.push({
        line: step.n,
        summary: quote[1],
        author: who.author,
        confirmers: who.confirmers,
      });
    }
    return items;
  }

  function renderStatusBar(state, audit, mode) {
    const sourceState = state && typeof state === "object" ? state : {};
    const sourceAudit = audit && typeof audit === "object" ? audit : {};
    const summary = sourceAudit.summary && typeof sourceAudit.summary === "object" ? sourceAudit.summary : {};
    const fields = [mode === "live" ? "실제 AI" : "재현", "하네스"];
    const owners = ownerSlot(sourceState);
    const step = stepSlot(sourceState);
    const chain = chainSlot(sourceAudit);
    const seed = seedSlot(sourceState);
    const root = root9(summary);
    if (owners) fields.push(owners);
    if (step) fields.push(step);
    if (chain) fields.push(chain);
    if (seed) fields.push(seed);
    if (root) fields.push("루트 " + root);
    const parts = ['<span class="statusbar-mark">π</span>'];
    for (const value of fields) {
      parts.push('<span class="statusbar-separator">›</span>', "<span>" + esc(value) + "</span>");
    }
    return '<footer id="statusbar" class="statusbar" aria-label="상태 표시줄" tabindex="0">' + parts.join("") + "</footer>";
  }

  function renderNotice(notice) {
    if (!notice || typeof notice.cause !== "string" || typeof notice.action !== "string") return "";
    if (!notice.cause || !notice.action) return "";
    return `<p class="banner" role="alert"><span class="cause">${esc(notice.cause)}</span> <span class="action">${esc(notice.action)}</span></p>`;
  }

  function renderHeader(busy, state) {
    return [
      `<header class="page-header span-2">`,
      `<h1>하네스 광장</h1>`,
      `<div class="toolbar" role="group" aria-label="실행 조작">`,
      `<button type="button" id="advance" data-action="advance"${flag(advanceEnabled(state) && !busy)}>실행</button>`,
      `<button type="button" id="reset" data-action="reset"${flag(!busy)}>처음부터</button>`,
      `</div>`,
      `</header>`,
    ].join("\n");
  }

  function selectedAdapter(owner, selection, attached) {
    if (ADAPTERS.includes(selection[owner])) return selection[owner];
    const adapter = attached[owner] && attached[owner].adapter;
    return ADAPTERS.includes(adapter) ? adapter : ADAPTERS[0];
  }

  function setupSummary(state, selection, mode) {
    const attached = state.attached || {};
    const choices = OWNERS.map((owner) =>
      `주인 ${letterOf(owner)} ${selectedAdapter(owner, selection, attached)}`);
    return [mode === "live" ? "실제 AI" : "재현", runMeta(state), ...choices].filter(Boolean).join(" · ");
  }

  function renderSetup(state, selection, busy, mode, open, notice) {
    const attached = state.attached && typeof state.attached === "object" ? state.attached : {};
    const live = mode === "live";
    const canAttach = attachEnabled(state) && !busy;
    const columns = OWNERS.map((owner) => {
      const letter = letterOf(owner);
      const chosen = selectedAdapter(owner, selection, attached);
      const options = ADAPTERS.map((name) => {
        const selected = name === chosen ? " selected" : "";
        return `<option value="${name}"${selected}>${name}</option>`;
      }).join("");
      const record = attached[owner];
      const head = hash8(record);
      const adapter = code(record && record.adapter, /^[a-z0-9_-]{1,32}$/);
      const badge = head
        ? `<p class="attach-badge" data-state="attached">꽂힘 <span class="hash-chip hash8">${head}</span></p>`
        : `<p class="attach-badge" data-state="waiting">대기</p>`;
      const mark = confirmMark(state, owner);
      const lines = [
        `<section class="owner-column" data-owner="${owner}" aria-labelledby="owner-${letter}-title">`,
        `<div class="card-title">`,
        `<h3 id="owner-${letter}-title">주인 ${letter}</h3>`,
      ];
      if (adapter) lines.push(`<span class="adapter-chip">${esc(adapter)}</span>`);
      lines.push(
        badge,
        `<span class="confirm-chip" data-confirm="${mark[0]}">${mark[1]}</span>`,
        `</div>`,
        `<div class="card-body">`,
        `<label for="adapter-${owner}">어댑터</label>`,
        `<select id="adapter-${owner}" data-owner="${owner}">${options}</select>`,
        `<button type="button" data-action="attach" data-owner="${owner}"${flag(canAttach)}>꽂기</button>`,
        `</div>`,
        `</section>`,
      );
      return lines.join("\n");
    }).join("\n");
    return [
      `<section class="setup" aria-labelledby="setup-title">`,
      `<div class="setup-header">`,
      `<h2 id="setup-title">실행 설정</h2>`,
      `<p id="setup-summary" class="run-meta">${setupSummary(state, selection, mode)}</p>`,
      `<button type="button" id="setup-toggle" aria-controls="setup-controls" aria-expanded="${open}">${open ? "접기" : "펼치기"}</button>`,
      `</div>`,
      renderNotice(notice),
      `<div id="setup-controls"${open ? "" : " hidden"}>`,
      `<div class="mode-box">`,
      `<label for="assistant-mode">비서</label>`,
      `<select id="assistant-mode">`,
      `<option value="replay"${live ? "" : " selected"}>재현(기본)</option>`,
      `<option value="live"${live ? " selected" : ""}>실제 AI</option>`,
      `</select>`,
      `</div>`,
      `<section id="owners" class="span-2" aria-labelledby="owners-title">`,
      `<h2 id="owners-title">주인</h2>`,
      `<div class="owner-columns">`,
      columns,
      `</div>`,
      `</section>`,
      `</div>`,
      `</section>`,
    ].filter(Boolean).join("\n");
  }

  function confirmButton(owner, busy, state) {
    const letter = letterOf(owner);
    const on = confirmEnabled(state, owner) && !busy;
    return `<button type="button" data-action="confirm" data-owner="${owner}" aria-label="주인 ${letter} 확인"${flag(on)}>주인 ${letter} 확인</button>`;
  }

  function renderConfirmCard(state, busy, cardNotice, confirmNotice) {
    const banner = renderNotice(confirmNotice);
    const turn = waitingOwner(state);
    if (!turn) return banner;
    const steps = Array.isArray(state.steps) ? state.steps : [];
    const step = steps.find((item) => item && item.status === "waiting_confirm");
    const summary = labelHtml(step && step.label, 240);
    const buttons = OWNERS.map((owner) => confirmButton(owner, busy, state)).join("\n");
    const other = OWNERS.find((owner) => owner !== turn) || "";
    const demo = other
      ? `<button type="button" id="confirm-other" data-action="confirm-other" data-owner="${other}"${flag(!busy)}>다른 주인이 대신 확인 시도</button>`
      : "";
    const note = cardNotice && typeof cardNotice.code === "string"
      ? `<p class="card-reason" role="status">${confirmReasonLine(cardNotice.code) || esc(cardNotice.text || "")}</p>`
      : "";
    return [
      `<article class="confirm-card" aria-labelledby="confirm-card-title">`,
      `<h3 id="confirm-card-title">⏳ 확인 대기</h3>`,
      banner,
      `<p class="confirm-summary">${summary}</p>`,
      `<div class="confirm-actions" role="group" aria-label="인라인 확인">`,
      buttons,
      demo,
      `</div>`,
      note,
      `</article>`,
    ].filter((line) => line !== "").join("\n");
  }

  function renderShared(state, trace) {
    const items = sharedItems(state, trace);
    const body = items.length
      ? items.map((item) => [
        `<article class="memory-card">`,
        `<dl>`,
        `<div><dt>내용 요약</dt><dd>${esc(item.summary)}</dd></div>`,
        `<div><dt>올린 주인</dt><dd>${esc(item.author)}</dd></div>`,
        `<div><dt>확인한 주인</dt><dd>${esc(item.confirmers)}</dd></div>`,
        `<div><dt>줄 번호</dt><dd>${num(item.line)}</dd></div>`,
        `</dl>`,
        `</article>`,
      ].join("\n")).join("\n")
      : `<p class="empty">기록 없음</p>`;
    return [
      `<aside id="shared-memory" aria-labelledby="shared-title">`,
      `<h2 id="shared-title">하네스 공용 메모리</h2>`,
      body,
      `</aside>`,
    ].join("\n");
  }

  function renderSteps(state, trace, busy, cardNotice, confirmNotice) {
    const steps = Array.isArray(state.steps) ? state.steps : [];
    const current = currentStepNumber(state);
    const items = [];
    for (const step of steps) {
      if (!step || typeof step !== "object") continue;
      const verdict = verdictFor(step, trace);
      const badge = badgeView(step.status, verdict);
      const on = step.n === current;
      const reason = verdict && verdict.decision === "deny" ? reasonLine(verdict.reason) : "";
      items.push(
        `<li class="step-row${on ? " is-current" : ""}" data-n="${num(step.n)}" data-current="${on ? "true" : "false"}"><span class="step-n">${pad2(step.n)}</span> <span class="step-sep">▸</span> <span class="step-label">${labelHtml(step.label, 240)}</span> <span class="step-ellipsis">…</span> <span class="badge" data-status="${badge.status}" data-mark="${badge.mark}">${badge.text}</span>${reason ? " " + reason : ""}</li>`,
      );
    }
    if (!items.length) items.push(`<li class="empty">기록 없음</li>`);
    const card = renderConfirmCard(state, busy, cardNotice, confirmNotice);
    return [
      `<div class="stage">`,
      `<section id="steps" aria-labelledby="steps-title">`,
      `<h2 id="steps-title">단계</h2>`,
      `<p class="status-legend">상태 <span class="badge" data-status="done" data-mark="ok">✓ 허용</span> <span class="badge" data-status="ready" data-mark="info">ℹ 준비</span> <span class="badge" data-status="waiting_confirm" data-mark="wait">⏳ 확인 대기</span> <span class="badge" data-status="blocked" data-mark="info">ℹ 막힘</span></p>`,
      `<div class="step-scroll">`,
      `<ol class="step-list">`,
      ...items,
      `</ol>`,
      `</div>`,
      card,
      `</section>`,
      renderShared(state, trace),
      `<div id="plaza-game"></div>`,
      `</div>`,
    ].filter((line) => line !== "").join("\n");
  }

  function renderConfirms(state) {
    const turn = waitingOwner(state);
    const items = OWNERS.map((owner) => {
      const letter = letterOf(owner);
      const reason = turn && turn !== owner ? `<p class="confirm-reason">주인 ${letterOf(turn)} 차례</p>` : "";
      return [
        `<div class="confirm-item">`,
        `<span class="confirm-owner">주인 ${letter}</span>`,
        reason,
        `</div>`,
      ].filter((line) => line !== "").join("\n");
    }).join("\n");
    return [
      `<section id="confirms" class="span-2" aria-labelledby="confirms-title">`,
      `<h2 id="confirms-title">확인</h2>`,
      `<div class="confirm-row" role="group" aria-label="주인 확인">`,
      items,
      `</div>`,
      `</section>`,
    ].join("\n");
  }

  function orderedAudit(rows) {
    const list = [];
    rows.forEach((row, index) => {
      if (row && typeof row === "object") list.push({ row: row, index: index });
    });
    list.sort((a, b) => {
      const sa = Number.isInteger(a.row.seq) ? a.row.seq : 0;
      const sb = Number.isInteger(b.row.seq) ? b.row.seq : 0;
      if (sa !== sb) return sa - sb;
      const na = typeof a.row.node === "string" ? a.row.node : "";
      const nb = typeof b.row.node === "string" ? b.row.node : "";
      if (na < nb) return -1;
      if (na > nb) return 1;
      const ia = Number.isInteger(a.row.n) ? a.row.n : 0;
      const ib = Number.isInteger(b.row.n) ? b.row.n : 0;
      if (ia !== ib) return ia - ib;
      return a.index - b.index;
    });
    return list;
  }

  function auditStep(row) {
    if (row && Number.isInteger(row.step) && row.step >= 0 && row.step <= 1000000000) return String(row.step);
    const op = code(row.op, /^[a-z0-9._-]{1,64}$/);
    const decision = code(row.decision, /^[a-z_]{1,32}$/);
    const reason = code(row.reason, /^[a-z0-9_-]{1,64}$/);
    const known = reasons().stepOf(op, decision, reason);
    return Number.isInteger(known) ? String(known) : "기록 없음";
  }

  function renderRow(row, order) {
    if (!row || typeof row !== "object") return "";
    const reason = code(row.reason, /^[a-z0-9_-]{1,64}$/);
    const ko = reason ? reasons().text(reason) : "";
    const reasonCell = reason
      ? `<span class="reason-code">${esc(reason)}</span>${ko ? ` <span class="reason-ko">${esc(ko)}</span>` : ""}`
      : "";
    const hash = code(row.hash8, /^[0-9a-f]{8}$/);
    const peer = code(row.peer8, /^[0-9a-f]{8}$/);
    const cells = [
      num(order),
      esc(auditStep(row)),
      code(row.node, /^[A-Za-z0-9_-]{1,32}$/),
      num(row.seq),
      code(row.actor, /^[A-Za-z0-9_-]{1,32}$/),
      code(row.op, /^[a-z0-9._-]{1,64}$/),
      code(row.decision, /^[a-z_]{1,32}$/),
      reasonCell,
      hash ? `<span class="hash-chip">${hash}</span>` : "기록 없음",
      peer ? `<span class="hash-chip">${peer}</span>` : "기록 없음",
    ];
    return `<tr>${cells.map((field) => `<td>${field}</td>`).join("")}</tr>`;
  }

  function renderAudit(audit) {
    const summary = audit.summary && typeof audit.summary === "object" ? audit.summary : {};
    const rows = Array.isArray(audit.rows) ? audit.rows : [];
    const verdict = summary.ok === true ? "ok" : "fail";
    const verdictText = summary.ok === true ? "✓ 허용" : "✕ 거부";
    const nodes = summary.nodes && typeof summary.nodes === "object" ? summary.nodes : {};
    const nodeLines = Object.keys(nodes).sort().map((name) => {
      if (!/^[A-Za-z0-9_-]{1,32}$/.test(name)) return "";
      const value = nodes[name];
      const bare = hexBody(value);
      if (!bare && value !== "비공개") return "";
      const text = value === "비공개" ? value : /^0+$/.test(bare.slice(0, 16)) ? "기록 없음" : bare.slice(0, 16);
      return `<li><span class="node-name">${name}</span> <code class="hash-chip">${text}</code></li>`;
    }).filter((line) => line !== "");
    const nodeBlock = nodeLines.length
      ? `<ul class="node-roots">\n${nodeLines.join("\n")}\n</ul>`
      : `<p class="empty">기록 없음</p>`;
    const ordered = orderedAudit(rows);
    const rendered = ordered.map((item, index) => renderRow(item.row, index + 1)).filter((line) => line !== "");
    const body = rendered.length ? rendered.join("\n") : `<tr><td colspan="10">기록 없음</td></tr>`;
    return [
      `<section id="audit" class="span-2" aria-labelledby="audit-title">`,
      `<h2 id="audit-title">감사</h2>`,
      `<dl class="audit-summary chain-line">`,
      `<div><dt>체인 검증</dt><dd data-verdict="${verdict}">${verdictText}</dd></div>`,
      `<div><dt>교차 연결</dt><dd>${num(summary.links)}</dd></div>`,
      `<div><dt>행 수</dt><dd>${num(summary.rows)}</dd></div>`,
      `</dl>`,
      nodeBlock,
      `<div class="table-wrap" tabindex="0" role="region" aria-label="감사 기록 표">`,
      `<table>`,
      `<caption>감사 기록</caption>`,
      `<thead>`,
      `<tr><th scope="col">전체 순번</th><th scope="col">단계</th><th scope="col">노드</th><th scope="col">노드 내 순번</th><th scope="col">actor</th><th scope="col">op</th><th scope="col">decision</th><th scope="col">reason</th><th scope="col">hash8</th><th scope="col">peer8</th></tr>`,
      `</thead>`,
      `<tbody>`,
      body,
      `</tbody>`,
      `</table>`,
      `</div>`,
      `</section>`,
    ].join("\n");
  }

  function renderHarness(model) {
    const input = model && typeof model === "object" ? model : {};
    const state = input.state && typeof input.state === "object" ? input.state : {};
    const audit = input.audit && typeof input.audit === "object" ? input.audit : {};
    const selection = input.selection && typeof input.selection === "object" ? input.selection : {};
    const notices = input.notices && typeof input.notices === "object" ? input.notices : {};
    const trace = input.trace && typeof input.trace === "object" ? input.trace : {};
    const busy = input.busy === true;
    const mode = input.assistantMode === "live" ? "live" : "replay";
    const cardNotice = input.cardNotice && typeof input.cardNotice === "object" ? input.cardNotice : null;
    return [
      renderHeader(busy, state),
      mode === "live" ? `<p id="live-banner" class="live-banner" role="status">실제 AI: 재현 보장 없음</p>` : "",
      renderNotice(notices.page),
      renderSetup(state, selection, busy, mode, input.setupOpen === true, notices.owners),
      renderNotice(notices.steps),
      renderSteps(state, trace, busy, cardNotice, notices.confirms),
      renderConfirms(state),
      renderNotice(notices.audit),
      renderAudit(audit),
      renderStatusBar(state, audit, mode),
    ].filter((line) => line !== "").join("\n") + "\n";
  }

  function scrollCurrent() {
    const row = document.querySelector("#steps .is-current");
    if (!row || typeof row.scrollIntoView !== "function") return;
    let reduce = false;
    if (typeof window.matchMedia === "function") {
      reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    }
    row.scrollIntoView({ block: "nearest", behavior: reduce ? "auto" : "smooth", container: "nearest" });
  }

  function syncPlaza(state) {
    const slot = document.getElementById("plaza-game");
    const game = typeof window !== "undefined" ? window.PlazaGame : null;
    if (!slot || !game) return;
    try {
      if (slot.getAttribute("data-mounted") !== "true" && typeof game.mount === "function") {
        game.mount(slot);
        slot.setAttribute("data-mounted", "true");
      }
      if (typeof game.update === "function") game.update(state);
    } catch (error) {
      slot.setAttribute("data-mounted", "true");
    }
  }

  function paint(focusSelector) {
    const main = document.getElementById("harness");
    if (!main) return;
    main.innerHTML = renderHarness(view);
    const bar = main.querySelector("#statusbar");
    if (bar) {
      for (const old of document.body.querySelectorAll(":scope > #statusbar")) old.remove();
      document.body.appendChild(bar);
    }
    syncPlaza(view.state);
    scrollCurrent();
    const node = focusSelector ? main.querySelector(focusSelector) : null;
    if (node && !node.disabled && !node.closest("[hidden]")) {
      node.focus();
      return;
    }
    if (!focusSelector) return;
    const advance = main.querySelector("#advance");
    if (advance && !advance.disabled) {
      advance.focus();
      return;
    }
    const reset = main.querySelector("#reset");
    if (reset) reset.focus();
  }

  function routeOf(name) {
    if (Object.prototype.hasOwnProperty.call(ROUTE_INDEX, name)) return ROUTES[ROUTE_INDEX[name]];
    if (name === PRESENTATION_PATH) return ["GET", PRESENTATION_PATH];
    return null;
  }

  async function callRoute(name, body) {
    const route = routeOf(name);
    if (!route) return { ok: false, status: 0, payload: null, notice: errorNotice("not_found") };
    let response;
    try {
      response = await fetch(route[1], {
        method: route[0],
        headers: body === undefined
          ? { Accept: "application/json" }
          : { Accept: "application/json", "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (error) {
      return { ok: false, status: 0, payload: null, notice: errorNotice("network") };
    }
    let payload = null;
    try {
      payload = await response.json();
    } catch (error) {
      return { ok: false, status: response.status, payload: null, notice: errorNotice("unreadable") };
    }
    if (!response.ok || (payload && payload.ok === false)) {
      return { ok: false, status: response.status, payload: payload, notice: errorNotice(knownCode(payload) || "unreadable") };
    }
    return { ok: true, status: response.status, payload: payload, notice: null };
  }

  function knownCode(payload) {
    if (!payload || typeof payload !== "object") return "";
    if (typeof payload.error === "string" && Object.prototype.hasOwnProperty.call(ERRORS, payload.error)) {
      return payload.error;
    }
    if (payload.ok === false && typeof payload.reason === "string" && Object.prototype.hasOwnProperty.call(ERRORS, payload.reason)) {
      return payload.reason;
    }
    return "";
  }

  async function pullAudit() {
    const result = await callRoute("audit");
    if (result.ok) view.audit = result.payload;
    else view.notices.audit = result.notice;
  }

  function takeState(result) {
    if (result.payload && result.payload.state && typeof result.payload.state === "object") {
      view.state = result.payload.state;
    }
  }

  function takeTrace(result) {
    const steps = result && result.payload && Array.isArray(result.payload.steps) ? result.payload.steps : [];
    for (const step of steps) {
      if (!step || typeof step !== "object" || !Number.isInteger(step.n)) continue;
      if (step.decision !== "allow" && step.decision !== "deny" && step.decision !== "pending") continue;
      view.trace[String(step.n)] = {
        decision: step.decision,
        reason: typeof step.reason_code === "string" ? step.reason_code : "",
        op: typeof step.op === "string" ? step.op : "",
      };
    }
  }

  async function doAttach(owner) {
    const select = document.getElementById("adapter-" + owner);
    const fromSelect = select && ADAPTERS.includes(select.value) ? select.value : "";
    const chosen = fromSelect || (ADAPTERS.includes(view.selection[owner]) ? view.selection[owner] : ADAPTERS[0]);
    view.selection[owner] = chosen;
    const result = await callRoute("attach", { owner: owner, adapter: chosen });
    if (!result.ok) {
      view.notices.owners = result.notice;
      return;
    }
    const stateResult = await callRoute("state");
    if (stateResult.ok) view.state = stateResult.payload;
    else view.notices.owners = stateResult.notice;
    await pullAudit();
  }

  async function doAdvance() {
    const result = await callRoute("advance");
    takeState(result);
    takeTrace(result);
    if (!result.ok) {
      view.notices.steps = result.notice;
      return;
    }
    await pullAudit();
  }

  async function doConfirm(owner) {
    const result = await callRoute("confirm", { owner: owner });
    takeState(result);
    takeTrace(result);
    if (!result.ok) {
      view.notices.confirms = result.notice;
      return;
    }
    view.cardNotice = null;
    await pullAudit();
  }

  async function doConfirmOther(owner) {
    const result = await callRoute("confirm", { owner: owner });
    takeState(result);
    if (!result.ok) {
      const reason = result.payload && typeof result.payload.reason === "string" ? result.payload.reason : "";
      view.cardNotice = { code: reason, text: reasons().text(reason) };
      view.notices.confirms = result.notice;
      return;
    }
    takeTrace(result);
    view.cardNotice = null;
    await pullAudit();
  }

  async function doReset() {
    const mode = view.assistantMode === "live" ? "live" : "replay";
    const owners = Array.isArray(view.state.owners) ? view.state.owners.length : 3;
    const result = await callRoute("reset", resetRequest(mode, owners));
    if (!result.ok) {
      if (result.status === 409) {
        view.modeNotice = liveNotice(409).notice;
        view.notices.steps = view.modeNotice;
      } else view.notices.page = result.notice;
      return;
    }
    view.selection = {};
    view.trace = {};
    view.cardNotice = null;
    view.modeNotice = null;
    view.state = result.payload;
    if (view.state && typeof view.state === "object") view.state.assistant_mode = mode;
    view.assistantMode = mode;
    await pullAudit();
  }

  function focusSelector(action, owner) {
    if (action === "confirm-other") return "#confirm-other";
    if (owner) return `button[data-action="${action}"][data-owner="${owner}"]`;
    return `button[data-action="${action}"]`;
  }

  async function onClick(event) {
    const target = event.target;
    if (!target || !target.closest) return;
    const toggle = target.closest("#setup-toggle");
    if (toggle) {
      view.setupOpen = !view.setupOpen;
      toggle.setAttribute("aria-expanded", String(view.setupOpen));
      toggle.textContent = view.setupOpen ? "접기" : "펼치기";
      document.getElementById("setup-controls").hidden = !view.setupOpen;
      try {
        window.localStorage.setItem(SETUP_KEY, view.setupOpen ? "open" : "closed");
      } catch (error) {
        /* 저장소를 쓸 수 없는 경우 현재 화면에서 접힘 상태를 유지한다. */
      }
      return;
    }
    if (loading || view.busy) return;
    const button = target.closest("button[data-action]");
    if (!button || button.disabled || button.getAttribute("data-enabled") === "false") return;
    const action = button.getAttribute("data-action");
    const owner = button.getAttribute("data-owner") || "";
    if (!["advance", "reset", "attach", "confirm", "confirm-other"].includes(action)) return;
    if ((action === "attach" || action === "confirm" || action === "confirm-other") && !OWNERS.includes(owner)) return;
    const focus = focusSelector(action, owner);
    view.notices = blankNotices();
    if (view.modeNotice && ["advance", "confirm", "confirm-other"].includes(action)) {
      view.notices.steps = view.modeNotice;
      paint(focus);
      return;
    }
    view.busy = true;
    paint(focus);
    try {
      if (action === "attach") await doAttach(owner);
      else if (action === "advance") await doAdvance();
      else if (action === "confirm") await doConfirm(owner);
      else if (action === "confirm-other") await doConfirmOther(owner);
      else await doReset();
    } finally {
      view.busy = false;
      paint(focus);
    }
  }

  async function onChange(event) {
    const select = event.target;
    if (!select || select.tagName !== "SELECT") return;
    if (select.id === "assistant-mode") {
      if (loading || view.busy) {
        select.value = view.assistantMode;
        return;
      }
      const mode = select.value === "live" ? "live" : "replay";
      view.assistantMode = mode;
      view.modeNotice = null;
      view.notices = blankNotices();
      view.busy = true;
      paint("#assistant-mode");
      try {
        if (mode === (view.state.assistant_mode || "replay")) return;
        const result = await callRoute("run", { assistant_mode: mode, owners: view.state.owners.length });
        if (!result.ok) {
          view.modeNotice = liveNotice(result.status).notice || result.notice;
          return;
        }
        view.state = result.payload;
        view.trace = {};
        view.cardNotice = null;
        await pullAudit();
      } finally {
        view.busy = false;
        paint("#assistant-mode");
      }
      return;
    }
    const owner = select.getAttribute("data-owner");
    if (!OWNERS.includes(owner) || !ADAPTERS.includes(select.value)) return;
    view.selection[owner] = select.value;
    document.getElementById("setup-summary").textContent = setupSummary(view.state, view.selection, view.assistantMode);
  }

  function sidebarOpen() {
    const sidebar = document.getElementById("sidebar");
    if (!sidebar || !sidebar.classList.contains("is-open")) return false;
    if (typeof window.matchMedia !== "function") return false;
    return window.matchMedia("(max-width: 799px)").matches;
  }

  function focusable(root) {
    return Array.prototype.filter.call(root.querySelectorAll("a, button, select, input"), (node) => {
      return !node.disabled;
    });
  }

  function closeSidebar() {
    const sidebar = document.getElementById("sidebar");
    const toggle = document.getElementById("nav-toggle");
    const app = document.getElementById("app");
    if (sidebar) sidebar.classList.remove("is-open");
    if (app) app.classList.remove("menu-open");
    if (toggle) {
      toggle.setAttribute("aria-expanded", "false");
      toggle.focus();
    }
  }

  function openSidebar() {
    const sidebar = document.getElementById("sidebar");
    const toggle = document.getElementById("nav-toggle");
    const app = document.getElementById("app");
    if (sidebar) sidebar.classList.add("is-open");
    if (app) app.classList.add("menu-open");
    if (toggle) toggle.setAttribute("aria-expanded", "true");
    const items = sidebar ? focusable(sidebar) : [];
    if (items[0]) items[0].focus();
  }

  function onKeyDown(event) {
    if (event.key === "Escape" && sidebarOpen()) {
      closeSidebar();
      event.preventDefault();
      return;
    }
    if (event.key === "Tab" && sidebarOpen()) {
      const sidebar = document.getElementById("sidebar");
      const items = focusable(sidebar);
      if (items.length) {
        const first = items[0];
        const last = items[items.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          last.focus();
          event.preventDefault();
          return;
        }
        if (!event.shiftKey && document.activeElement === last) {
          first.focus();
          event.preventDefault();
          return;
        }
      }
    }
    const wrap = event.target && event.target.closest ? event.target.closest(".table-wrap, .statusbar, .step-scroll") : null;
    if (!wrap || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "ArrowRight") wrap.scrollLeft += 48;
    else if (event.key === "ArrowLeft") wrap.scrollLeft -= 48;
    else if (event.key === "Home") wrap.scrollLeft = 0;
    else if (event.key === "End") wrap.scrollLeft = wrap.scrollWidth;
    else return;
    event.preventDefault();
  }

  async function loadAll() {
    loading = true;
    const stateResult = await callRoute("state");
    const auditResult = await callRoute("audit");
    const presentationResult = await callRoute(PRESENTATION_PATH);
    loading = false;
    view.notices = blankNotices();
    if (stateResult.ok) {
      view.state = stateResult.payload;
      view.assistantMode = view.state.assistant_mode || "replay";
    } else view.notices.page = stateResult.notice;
    if (auditResult.ok) view.audit = auditResult.payload;
    else view.notices.audit = auditResult.notice;
    if (presentationResult.ok) {
      view.trace = traceFromDecisions(presentationResult.payload);
    }
    paint("");
  }

  function bindShell() {
    const toggle = document.getElementById("nav-toggle");
    if (toggle) {
      toggle.addEventListener("click", () => {
        if (sidebarOpen() || document.getElementById("sidebar").classList.contains("is-open")) closeSidebar();
        else openSidebar();
      });
    }
    const collapse = document.getElementById("sidebar-collapse");
    if (collapse) {
      collapse.addEventListener("click", () => {
        const app = document.getElementById("app");
        const sidebar = document.getElementById("sidebar");
        const narrow = app ? app.classList.toggle("sidebar-narrow") : false;
        if (sidebar) sidebar.classList.toggle("is-narrow", narrow);
        collapse.textContent = narrow ? "펼치기" : "접기";
        collapse.setAttribute("aria-expanded", narrow ? "false" : "true");
      });
    }
    const theme = document.getElementById("theme-toggle");
    if (theme) {
      theme.addEventListener("click", () => {
        if (window.kgTheme && typeof window.kgTheme.toggle === "function") window.kgTheme.toggle();
      });
    }
    const backdrop = document.getElementById("sidebar-backdrop");
    if (backdrop) backdrop.addEventListener("click", closeSidebar);
  }

  function start() {
    const main = document.getElementById("harness");
    if (!main) return;
    try {
      view.setupOpen = window.localStorage.getItem(SETUP_KEY) === "open";
    } catch (error) {
      view.setupOpen = false;
    }
    bindShell();
    main.addEventListener("click", onClick);
    main.addEventListener("change", onChange);
    document.addEventListener("keydown", onKeyDown);
    loadAll();
  }

  return {
    ADAPTERS: ADAPTERS,
    OWNERS: OWNERS,
    ROUTES: ROUTES,
    confirmEnabled: confirmEnabled,
    advanceEnabled: advanceEnabled,
    errorNotice: errorNotice,
    liveNotice: liveNotice,
    traceFromDecisions: traceFromDecisions,
    badgeView: badgeView,
    resetRequest: resetRequest,
    sharedItems: sharedItems,
    renderHarness: renderHarness,
    renderStatusBar: renderStatusBar,
    start: start,
  };
});
