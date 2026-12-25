/* 감사 영역에 필터, 행 상세, 교차 연결 이동을 더한다.
   판정, 체인 검증, 연결 수는 GET /plaza/api/audit 응답 값을 그대로 쓰고 다시 계산하지 않는다.
   응답 행의 아홉 필드 밖 값은 읽지 않는다.
   공개 연출의 제공자 오류 코드만 같은 단계의 기존 거부 행 사유 칸에 붙인다. */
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

  const NODE_FILTERS = ["all", "gateway", "shared", "private-A", "private-B", "private-C"];
  const DECISION_FILTERS = ["all", "allow", "deny", "pending"];
  const DECISION_TEXT = { allow: "✓ 허용", deny: "✕ 거부", pending: "⏳ 확인 대기" };
  const AUDIT_ROUTE = "/plaza/api/audit";
  const PRESENTATION_ROUTE = "/plaza/api/presentation";
  const NAME_RE = /^[A-Za-z0-9_-]{1,32}$/;
  const OP_RE = /^[a-z0-9._-]{1,64}$/;
  const DECISION_RE = /^[a-z_]{1,32}$/;
  const REASON_RE = /^[a-z0-9_-]{1,64}$/;
  const HEX8_RE = /^[0-9a-f]{8}$/;
  const HTTP_CODE_RE = /^http_[0-9]{3}$/;
  const PROVIDER_TEXT = {
    timeout: "AI 응답 시간이 초과됐다.",
    connection: "AI 서비스에 연결하지 못했다.",
    http_429: "AI 서비스의 요청 한도에 도달했다.",
    http_502: "AI 서비스의 중계 응답에 오류가 있다.",
    http_503: "AI 서비스를 일시적으로 사용할 수 없다.",
    http_504: "AI 서비스의 중계 응답 시간이 초과됐다.",
    llm_unavailable: "AI 응답을 받지 못했다.",
    bad_response: "AI 응답 형식이 올바르지 않다.",
    invalid_response: "AI 응답 형식이 올바르지 않다.",
  };

  function esc(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function obj(value) {
    return value && typeof value === "object" && !Array.isArray(value) ? value : {};
  }

  function count(value) {
    return Number.isInteger(value) && value >= 0 && value <= 1000000000 ? value : null;
  }

  function code(value, pattern) {
    return typeof value === "string" && pattern.test(value) ? value : "";
  }

  function rowKey(node, seq) {
    return node + "-" + seq;
  }

  function cleanRow(row) {
    const input = obj(row);
    const node = code(input.node, NAME_RE);
    const seq = count(input.seq);
    if (!node || seq === null) return null;
    const n = count(input.n);
    return {
      key: rowKey(node, seq),
      n: n === null ? 0 : n,
      node: node,
      seq: seq,
      actor: code(input.actor, NAME_RE),
      op: code(input.op, OP_RE),
      decision: code(input.decision, DECISION_RE),
      reason: code(input.reason, REASON_RE),
      hash8: code(input.hash8, HEX8_RE),
      peer8: code(input.peer8, HEX8_RE) || null,
    };
  }

  function normFilter(filter) {
    const input = obj(filter);
    return {
      node: NODE_FILTERS.includes(input.node) ? input.node : "all",
      decision: DECISION_FILTERS.includes(input.decision) ? input.decision : "all",
    };
  }

  function tally(rows, names, field) {
    const out = {};
    for (const name of names) out[name] = 0;
    out.all = rows.length;
    for (const row of rows) {
      if (row[field] !== "all" && Object.prototype.hasOwnProperty.call(out, row[field])) out[row[field]] += 1;
    }
    return out;
  }

  function chainText(verdict, nodes, links, total) {
    const facts = `노드 ${nodes}개, 교차 연결 ${links}건, 행 ${total}개.`;
    if (verdict === "ok") return `체인 검증 통과. ${facts}`;
    return `체인 검증 실패. ${facts} 검증에 실패한 노드 체인의 행은 표에서 빠진다.`;
  }

  /* 같은 auditJson과 filter면 같은 결과를 낸다. 시각, 무작위, 화면 상태를 읽지 않는다. */
  function providerCode(value) {
    if (typeof value !== "string") return "";
    if (Object.prototype.hasOwnProperty.call(PROVIDER_TEXT, value)) return value;
    return HTTP_CODE_RE.test(value) ? value : "";
  }

  /* 공개 연출에 있는 제공자 오류만 모은다. 같은 코드는 한 번 둔다. */
  function publicProviderErrors(steps, decisions, row) {
    if (row.reason !== "live_ai_unavailable") return [];
    const step = count(steps[row.node + ":" + row.seq]);
    if (step === null) return [];
    const decision = obj(decisions[String(step)]);
    if (decision.reason !== "live_ai_unavailable") return [];
    const attempts = obj(decision.live_ai_attempts);
    const raw = Array.isArray(attempts.errors) ? attempts.errors : [];
    const found = [];
    for (const item of raw) {
      const value = providerCode(item);
      if (value && !found.includes(value)) found.push(value);
    }
    return found;
  }

  function viewModel(auditJson, filter) {
    const audit = obj(auditJson);
    const summary = obj(audit.summary);
    const steps = obj(audit.audit_steps);
    const decisions = obj(audit.decisions);
    const input = Array.isArray(audit.rows) ? audit.rows : [];
    const rows = [];
    const seen = new Set();
    for (const raw of input) {
      const row = cleanRow(raw);
      if (!row || seen.has(row.key)) continue;
      seen.add(row.key);
      rows.push(row);
    }
    const byHash = new Map();
    for (const row of rows) {
      if (row.hash8 && !byHash.has(row.hash8)) byHash.set(row.hash8, row);
    }
    const chosen = normFilter(filter);
    const shown = (row) =>
      (chosen.node === "all" || row.node === chosen.node) &&
      (chosen.decision === "all" || row.decision === chosen.decision);
    let unresolved = 0;
    const visible = [];
    for (const row of rows) {
      const target = row.peer8 ? byHash.get(row.peer8) : undefined;
      const peer = target && target.key !== row.key ? target : null;
      if (row.peer8 && !peer) unresolved += 1;
      if (!shown(row)) continue;
      const linkedFrom = rows
        .filter((other) => row.hash8 && other.peer8 === row.hash8 && other.key !== row.key)
        .map((other) => ({ key: other.key, node: other.node, seq: other.seq, visible: shown(other) }));
      const item = {
        key: row.key,
        step: count(steps[row.node + ":" + row.seq]),
        n: row.n,
        node: row.node,
        seq: row.seq,
        actor: row.actor,
        op: row.op,
        decision: row.decision,
        reason: row.reason,
        hash8: row.hash8,
        peer8: row.peer8,
        peer: peer ? { key: peer.key, node: peer.node, seq: peer.seq, visible: shown(peer) } : null,
        linkedFrom: linkedFrom,
      };
      const errors = publicProviderErrors(steps, decisions, row);
      if (errors.length) item.providerErrors = errors;
      visible.push(item);
    }
    const verdict = summary.ok === true ? "ok" : "fail";
    const nodeCount = Object.keys(obj(summary.nodes)).filter((name) => NAME_RE.test(name)).length;
    const links = count(summary.links) === null ? 0 : summary.links;
    const total = count(summary.rows) === null ? rows.length : summary.rows;
    let chain = chainText(verdict, nodeCount, links, total);
    if (unresolved) chain += ` 연결 대상을 표에서 찾지 못한 행 ${unresolved}개.`;
    let emptyText = "";
    if (!visible.length) emptyText = rows.length ? "고른 필터에 맞는 행이 없다." : "감사 기록이 없다.";
    return {
      filter: chosen,
      rows: visible,
      total: rows.length,
      counts: {
        node: tally(rows, NODE_FILTERS, "node"),
        decision: tally(rows, DECISION_FILTERS, "decision"),
      },
      verdict: verdict,
      unresolved: unresolved,
      chainText: chain,
      emptyText: emptyText,
    };
  }

  function reasonTable() {
    if (typeof HarnessReasons === "object" && HarnessReasons && typeof HarnessReasons.stepOf === "function") {
      return HarnessReasons;
    }
    if (typeof require === "function" && typeof __dirname === "string") {
      try {
        return require(__dirname + "/reasons.js");
      } catch (error) {
        return null;
      }
    }
    return null;
  }

  function stepLabel(row) {
    return Number.isInteger(row.step) && row.step > 0 ? String(row.step) : "기록 없음";
  }

  /* 리허설 표의 단계 칸은 공개 audit_steps의 node:seq 양의 정수만 쓴다. */
  function fillLegacySteps(section, auditSteps) {
    if (!section || typeof section.querySelector !== "function") return;
    const wrap = section.querySelector(":scope > .table-wrap");
    if (!wrap) return;
    const headers = Array.from(wrap.querySelectorAll("thead th"), (cell) => cell.textContent.trim());
    if (headers[1] !== "단계" || headers[2] !== "노드" || headers[3] !== "노드 내 순번") return;
    const steps = obj(auditSteps);
    for (const tr of wrap.querySelectorAll("tbody tr")) {
      const cells = tr.children;
      if (!cells || cells.length < 4) continue;
      const step = count(steps[cells[2].textContent.trim() + ":" + cells[3].textContent.trim()]);
      if (!Number.isInteger(step) || step <= 0) continue;
      const label = String(step);
      if (cells[1].textContent !== label) cells[1].textContent = label;
    }
  }

  function syncLegacySteps(section) {
    if (!ui.audit) return;
    fillLegacySteps(section, ui.audit.audit_steps);
  }

  function orderedRows(rows) {
    return rows.slice().sort(function (a, b) {
      if (a.seq !== b.seq) return a.seq - b.seq;
      if (a.node < b.node) return -1;
      if (a.node > b.node) return 1;
      if (a.n !== b.n) return a.n - b.n;
      return 0;
    });
  }

  function decisionBadge(decision) {
    if (!decision) return "";
    const kind = Object.prototype.hasOwnProperty.call(DECISION_TEXT, decision) ? decision : "unknown";
    return `<span class="av-decision" data-decision="${kind}">${esc(DECISION_TEXT[kind] || decision)}</span>`;
  }

  function place(ref) {
    return `${esc(ref.node)} seq ${ref.seq}`;
  }

  function goButton(ref, text) {
    const hint = ref.visible ? "" : " (필터를 풀고 이동)";
    return `<button type="button" class="av-link" data-av-go="${esc(ref.key)}" aria-label="${place(ref)} 행으로 이동${hint}">${text}</button>`;
  }

  function filterSelect(id, label, names, counts, current, allText) {
    const options = names.map((name) => {
      const selected = name === current ? " selected" : "";
      const text = name === "all" ? allText : name;
      return `<option value="${esc(name)}"${selected}>${esc(text)} (${counts[name]})</option>`;
    }).join("");
    return `<div class="av-field"><label for="${id}">${label}</label><select id="${id}" data-av-filter="${id === "av-node" ? "node" : "decision"}">${options}</select></div>`;
  }

  function copyButton(value, label) {
    return `<button type="button" class="av-copy" data-av-copy="${esc(value)}" aria-label="${label} ${esc(value)} 복사">복사</button>`;
  }

  function hashValue(value, label, rendered) {
    if (!value) return "";
    return `<span class="av-hash">${rendered || `<code>${esc(value)}</code>`}${copyButton(value, label)}</span>`;
  }

  /* 사유 본문만 점·밑줄 뒤에 줄바꿈 기회를 넣는다. 동작 코드와 미리보기는 한 덩어리다. */
  function foldedValue(value, description = "", breaks = false) {
    if (value.length <= 14 && !description) return `<code>${esc(value)}</code>`;
    const preview = value.length > 14 ? value.slice(0, 13) + "…" : value;
    const shown = breaks ? esc(value).replace(/[._]/g, (mark) => `${mark}<wbr>`) : esc(value);
    const content = breaks ? `<code title="${esc(value)}">${shown}</code>` : `<code>${shown}</code>`;
    return `<details class="av-fold"><summary><code>${esc(preview)}</code></summary><div>${content}${description ? `<p>${esc(description)}</p>` : ""}</div></details>`;
  }

  function providerMarkup(codes) {
    if (!Array.isArray(codes) || !codes.length) return "";
    return codes.map((value) => {
      const ko = Object.prototype.hasOwnProperty.call(PROVIDER_TEXT, value) ? PROVIDER_TEXT[value] : "";
      const koHtml = ko ? ` <span class="reason-ko">${esc(ko)}</span>` : "";
      return `<span class="reason-line"><span class="reason-code">${esc(value)}</span>${koHtml}</span>`;
    }).join("");
  }

  function renderDetail(row) {
    if (!row) {
      return [
        `<section id="av-detail" class="av-detail" aria-labelledby="av-detail-title" tabindex="-1">`,
        `<h3 id="av-detail-title">행 상세</h3>`,
        `<p class="av-hint">표에서 행의 보기 버튼을 누르면 상세가 열린다.</p>`,
        `</section>`,
      ].join("\n");
    }
    const peer = row.peer
      ? `<p class="av-links">연결 대상: ${goButton(row.peer, `${place(row.peer)} 행으로 이동`)}</p>`
      : row.peer8
        ? `<p class="av-links">연결 대상 행이 표에 없다.</p>`
        : "";
    const back = row.linkedFrom.length
      ? `<p class="av-links">이 행을 가리키는 행: ${row.linkedFrom.map((ref) => goButton(ref, place(ref))).join(" ")}</p>`
      : "";
    return [
      `<section id="av-detail" class="av-detail" aria-labelledby="av-detail-title" tabindex="-1" data-av-key="${esc(row.key)}">`,
      `<h3 id="av-detail-title">행 상세 ${place(row)}</h3>`,
      `<dl class="av-fields">`,
      `<div><dt>노드</dt><dd>${esc(row.node)}</dd></div>`,
      `<div><dt>seq</dt><dd>${row.seq}</dd></div>`,
      `<div><dt>행위자</dt><dd>${esc(row.actor)}</dd></div>`,
      `<div><dt>동작</dt><dd>${esc(row.op)}</dd></div>`,
      `<div><dt>판정</dt><dd>${decisionBadge(row.decision)}</dd></div>`,
      `<div><dt>사유</dt><dd>${esc(row.reason)}${providerMarkup(row.providerErrors)}</dd></div>`,
      `<div><dt>해시 앞 8자</dt><dd>${hashValue(row.hash8, "해시")}</dd></div>`,
      `<div><dt>연결 대상 해시 앞 8자</dt><dd>${row.peer8 ? hashValue(row.peer8, "연결 대상 해시") : "없음"}</dd></div>`,
      `</dl>`,
      peer,
      back,
      `<button type="button" class="av-close" data-av-close="1">상세 닫기</button>`,
      `</section>`,
    ].filter((line) => line !== "").join("\n");
  }

  function renderRow(row, selected, order) {
    const open = row.key === selected;
    const linkedHash = row.peer ? goButton(row.peer, `<code>${esc(row.peer8)}</code>`) : "";
    const reason = reasonTable()?.text?.(row.reason) || "";
    return [
      `<tr id="av-row-${esc(row.key)}" data-av-key="${esc(row.key)}"${open ? ' class="av-selected" aria-current="true"' : ""}>`,
      `<td><button type="button" class="av-open" data-av-open="${esc(row.key)}" aria-controls="av-detail" aria-expanded="${open}" aria-label="${place(row)} 상세 보기">보기</button></td>`,
      `<td>${order}</td><td>${esc(stepLabel(row))}</td><td>${esc(row.node)}</td><td>${row.seq}</td><td>${esc(row.actor)}</td><td>${foldedValue(row.op)}</td>`,
      `<td>${decisionBadge(row.decision)}</td><td>${foldedValue(row.reason, reason, true)}${providerMarkup(row.providerErrors)}</td><td>${hashValue(row.hash8, "해시")}</td><td>${hashValue(row.peer8, "연결 대상 해시", linkedHash)}</td>`,
      `</tr>`,
    ].join("");
  }

  /* 같은 model과 selected면 같은 마크업을 낸다. */
  function renderPanel(model, selected) {
    const m = obj(model);
    const rows = Array.isArray(m.rows) ? m.rows : [];
    const counts = obj(m.counts);
    const filter = normFilter(m.filter);
    const picked = rows.find((row) => row.key === selected) || null;
    const ordered = orderedRows(rows);
    const body = ordered.length
      ? ordered.map((row, index) => renderRow(row, picked ? picked.key : null, index + 1)).join("\n")
      : `<tr><td colspan="11" class="av-empty">${esc(m.emptyText || "감사 기록이 없다.")}</td></tr>`;
    const verdict = m.verdict === "ok" ? "ok" : "fail";
    const badge = decisionBadge(verdict === "ok" ? "allow" : "deny");
    return [
      `<p class="av-chain" data-verdict="${verdict}">${badge} ${esc(m.chainText || "")}</p>`,
      `<div class="av-filters" role="group" aria-label="감사 필터">`,
      filterSelect("av-node", "노드", NODE_FILTERS, obj(counts.node), filter.node, "전체"),
      filterSelect("av-decision", "판정", DECISION_FILTERS, obj(counts.decision), filter.decision, "전체"),
      `<p class="av-count" role="status">${Number.isInteger(m.total) ? m.total : 0}행 중 ${rows.length}행 표시</p>`,
      `</div>`,
      `<div class="av-table-wrap" tabindex="0" role="region" aria-label="필터를 적용한 감사 기록 표">`,
      `<table class="av-table">`,
      `<caption>감사 기록 (필터 적용)</caption>`,
      `<thead><tr><th scope="col">상세</th><th scope="col">전체 순번</th><th scope="col">단계</th><th scope="col">노드</th><th scope="col">노드 내 순번</th><th scope="col">actor</th><th scope="col">op</th><th scope="col">decision</th><th scope="col">reason</th><th scope="col">hash8</th><th scope="col">peer8</th></tr></thead>`,
      `<tbody>`,
      body,
      `</tbody>`,
      `</table>`,
      `</div>`,
      renderDetail(picked),
      `<p class="av-copy-status" role="status"></p>`,
    ].join("\n") + "\n";
  }

  const ui = { filter: { node: "all", decision: "all" }, selected: null, audit: null, ticket: 0, queued: false };

  function host() {
    const section = document.getElementById("audit");
    if (!section || !section.parentElement) return null;
    let node = document.getElementById("audit-view");
    if (!node) {
      node = document.createElement("div");
      node.id = "audit-view";
      node.className = "av";
      section.append(node);
    }
    return node;
  }

  function focusKey(element) {
    if (!element || !element.getAttribute) return "";
    for (const name of ["data-av-open", "data-av-go", "data-av-filter", "data-av-close"]) {
      const value = element.getAttribute(name);
      if (value !== null) return `[${name}="${value}"]`;
    }
    return "";
  }

  function showState(kind) {
    const node = host();
    if (!node) return;
    const section = node.parentElement;
    if (section) section.classList.add("av-on");
    const box = document.createElement("section");
    box.className = "av-state";
    box.dataset.state = kind;
    const text = document.createElement("p");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "av-retry";
    button.textContent = "다시 시도";
    if (kind === "loading") {
      text.setAttribute("role", "status");
      text.textContent = "감사 기록을 불러오는 중이다.";
      box.append(text);
    } else {
      text.setAttribute("role", "alert");
      text.textContent = "감사 기록을 불러오지 못했다.";
      box.append(text, button);
    }
    node.replaceChildren(box);
  }

  function noteError() {
    const node = host();
    if (!node || node.querySelector(".av-state")) return;
    const box = document.createElement("div");
    box.className = "av-state";
    box.dataset.state = "error";
    const text = document.createElement("p");
    text.setAttribute("role", "alert");
    text.textContent = "감사 기록을 불러오지 못했다.";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "av-retry";
    button.textContent = "다시 시도";
    box.append(text, button);
    node.prepend(box);
  }

  function paintPanel(focusSelector) {
    const node = host();
    if (!node || !ui.audit) return;
    const model = viewModel(ui.audit, ui.filter);
    if (ui.selected && !model.rows.some((row) => row.key === ui.selected)) ui.selected = null;
    const keep = focusSelector || (node.contains(document.activeElement) ? focusKey(document.activeElement) : "");
    const table = node.querySelector(".av-table-wrap");
    const scrollLeft = table?.scrollLeft || 0;
    const scrollTop = table?.scrollTop || 0;
    node.innerHTML = renderPanel(model, ui.selected);
    const nextTable = node.querySelector(".av-table-wrap");
    nextTable.scrollLeft = scrollLeft;
    nextTable.scrollTop = scrollTop;
    const section = node.parentElement;
    section.classList.add("av-on");
    syncLegacySteps(section);
    for (const root of section.querySelectorAll(".node-roots li")) {
      const value = root.querySelector("code")?.textContent;
      if (!value || !/^[0-9a-f]{8,16}$/.test(value) || root.querySelector(".av-copy")) continue;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "av-copy";
      button.dataset.avCopy = value;
      button.setAttribute("aria-label", `${root.querySelector(".node-name").textContent} 루트 ${value} 복사`);
      button.textContent = "복사";
      root.append(button);
    }
    const target = keep ? node.querySelector(keep) : null;
    if (target) target.focus();
  }

  async function readJson(route) {
    try {
      const response = await fetch(route, { method: "GET", headers: { Accept: "application/json" } });
      return response.ok ? await response.json() : null;
    } catch (error) {
      return null;
    }
  }

  async function refresh() {
    const ticket = ++ui.ticket;
    if (!ui.audit) showState("loading");
    const payload = await readJson(AUDIT_ROUTE);
    if (ticket !== ui.ticket) return;
    if (!payload) {
      if (!ui.audit) showState("error");
      else noteError();
      return;
    }
    /* 행은 감사 응답만으로 그리고, 단계 번호와 제공자 오류는 연출 응답이 오면 보강한다. */
    ui.audit = {
      ...payload,
      audit_steps: ui.audit && ui.audit.audit_steps,
      decisions: ui.audit && ui.audit.decisions,
    };
    paintPanel("");
    const presentation = await readJson(PRESENTATION_ROUTE);
    if (ticket !== ui.ticket) return;
    ui.audit = {
      ...payload,
      audit_steps: presentation && presentation.audit_steps,
      decisions: presentation && presentation.decisions,
    };
    paintPanel("");
  }

  function schedule() {
    if (ui.queued) return;
    ui.queued = true;
    Promise.resolve().then(() => {
      ui.queued = false;
      if (!document.getElementById("audit")) return;
      paintPanel("");
      refresh();
    });
  }

  function select(key) {
    ui.selected = key;
    paintPanel("");
    const detail = document.getElementById("av-detail");
    if (detail) detail.focus();
    const row = document.getElementById("av-row-" + key);
    if (row && row.scrollIntoView) row.scrollIntoView({ block: "nearest" });
    settleOpenRow(row, detail);
  }

  /* 상세 포커스가 행을 안내 띠 위로 올린 뒤, 행 여백으로 되돌린 자리에서 상세 닫기가 상태 줄에 들어가면 띠 아래 여유만큼만 다시 올린다. */
  function settleOpenRow(row, detail) {
    const harness = document.getElementById("harness");
    const guide = document.getElementById("guide");
    const close = detail && detail.querySelector ? detail.querySelector(".av-close") : null;
    if (!harness || !guide || !row || !close) return;
    const status = document.getElementById("statusbar");
    const limit = status ? status.getBoundingClientRect().top : window.innerHeight;
    const overflow = close.getBoundingClientRect().bottom - limit;
    if (overflow <= 0.5) return;
    const slack = row.getBoundingClientRect().top - guide.getBoundingClientRect().bottom;
    const give = Math.min(overflow, Math.max(0, slack));
    if (give > 0.5) harness.scrollTop += give;
  }

  function go(key) {
    const model = viewModel(ui.audit, ui.filter);
    if (!model.rows.some((row) => row.key === key)) ui.filter = { node: "all", decision: "all" };
    ui.selected = key;
    paintPanel(`[data-av-open="${key}"]`);
    const row = document.getElementById("av-row-" + key);
    if (row && row.scrollIntoView) row.scrollIntoView({ block: "nearest" });
  }

  async function copyHash(button) {
    const status = document.querySelector("#audit-view .av-copy-status");
    if (!status) return;
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(button.dataset.avCopy);
      status.textContent = "복사했다.";
    } catch (error) {
      status.textContent = "복사할 수 없다. 해시를 선택해 복사한다.";
    }
  }

  function onClick(event) {
    const target = event.target && event.target.closest ? event.target.closest("button") : null;
    if (!target || !target.closest("#audit")) return;
    if (target.hasAttribute("data-av-copy")) {
      copyHash(target);
      return;
    }
    if (target.classList.contains("av-retry")) {
      refresh();
      return;
    }
    if (!target.closest("#audit-view")) return;
    const open = target.getAttribute("data-av-open");
    const goTo = target.getAttribute("data-av-go");
    if (open !== null && open === ui.selected) {
      ui.selected = null;
      paintPanel(`[data-av-open="${open}"]`);
    } else if (open !== null) select(open);
    else if (goTo !== null) go(goTo);
    else if (target.hasAttribute("data-av-close")) {
      const back = ui.selected;
      ui.selected = null;
      paintPanel(back ? `[data-av-open="${back}"]` : "");
    }
  }

  function onChange(event) {
    const field = event.target && event.target.getAttribute ? event.target.getAttribute("data-av-filter") : null;
    if (field !== "node" && field !== "decision") return;
    ui.filter = normFilter({ ...ui.filter, [field]: event.target.value });
    paintPanel(`[data-av-filter="${field}"]`);
  }

  function onKeyDown(event) {
    const target = event.target;
    if (!target || !target.closest || !target.closest("#audit")) return;
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Escape") {
      if (target.closest("select, summary")) return;
      if (!ui.selected) return;
      const back = ui.selected;
      ui.selected = null;
      paintPanel(`[data-av-open="${back}"]`);
      event.preventDefault();
      return;
    }
    if (!target.closest("#audit-view")) return;
    if (!target.hasAttribute("data-av-open") || (event.key !== "ArrowDown" && event.key !== "ArrowUp")) return;
    const buttons = Array.from(document.querySelectorAll("#audit-view [data-av-open]"));
    const index = buttons.indexOf(target) + (event.key === "ArrowDown" ? 1 : -1);
    if (index >= 0 && index < buttons.length) buttons[index].focus();
    event.preventDefault();
  }

  function start() {
    const main = document.getElementById("harness");
    if (!main) return;
    main.addEventListener("click", onClick);
    main.addEventListener("change", onChange);
    main.addEventListener("keydown", onKeyDown);
    new MutationObserver(schedule).observe(main, { childList: true });
    schedule();
  }

  return { NODE_FILTERS, DECISION_FILTERS, AUDIT_ROUTE, viewModel, renderPanel, fillLegacySteps, start };
});
