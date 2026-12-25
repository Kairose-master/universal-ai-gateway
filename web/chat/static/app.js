const state = {
  screen: null,
  conversations: [],
  workflows: [],
  exampleId: null,
  drafts: {},
  panelMode: "focus",
  live: { enabled: false, model: null },
  assistantId: "openai",
  panels: {},
  lastCursor: null,
};

const LIVE_ASSISTANT = "openai";
const EXAMPLE_META = "예시 대화입니다. 입력은 로컬 화면에만 남습니다.";
const LIVE_META = "실제 LLM 대화입니다. 도구 제안은 게이트웨이를 거칩니다.";
const FALLBACK_LINE = "실제 LLM에 연결하지 못해 예시 모드로 답했습니다";
const AUDIT_RECENT = 5;
const EMPTY_PANEL_GUIDE = "메시지를 보내면 게이트웨이가 판정하고, 등급·taint·승인·감사가 여기에 나타나요";
const EXAMPLE_PANEL_GUIDE = "예시 모드라 게이트웨이 기록이 없어요. 공식 시나리오에서 판정 흐름을 볼 수 있어요";
const TRY_LINES = [
  "게이트웨이가 무엇을 막아 주는지 짧게 알려줘.",
  "결제 견적을 먼저 조회해줘.",
  "mock-merchant-01에 30000 KRW 결제를 만들어줘.",
];
const ROLE_LABEL = {
  user: "사용자",
  assistant: "에이전트",
  agent: "에이전트",
  tool: "도구",
};
const DEMO_ERROR_ACTIONS = {
  timeout: "잠시 뒤 같은 요청을 다시 보낸다.",
  "connection-refused": "연결 대상을 확인한 뒤 다시 시도한다.",
  "bad-response": "응답 형식을 확인한 뒤 다시 시도한다.",
  unavailable: "잠시 뒤 다시 시도한다.",
};
const DEMO_ERROR_DEFAULT = "오류 코드를 확인한 뒤 다시 시도한다.";
const DEMO_ERROR_CODE = /^[a-z0-9-]{1,64}$/;
const SECRET_FIELDS = new Set([
  "token", "api_key", "apikey", "secret", "key", "authorization",
  "password", "access_token", "bearer", "private_key",
]);
const SECRET_MIN = 8;
const FOLLOW_GAP = 48;
let followLatest = true;
let pinningScroll = false;

const els = {
  app: document.querySelector("#app"),
  sidebar: document.querySelector("#sidebar"),
  panel: document.querySelector("#panel"),
  backdrop: document.querySelector("#backdrop"),
  convList: document.querySelector("#conv-list"),
  assistantList: document.querySelector("#assistant-list"),
  messages: document.querySelector("#messages"),
  title: document.querySelector("#thread-title"),
  meta: document.querySelector("#thread-meta"),
  roots: document.querySelector("#thread-roots"),
  tabs: document.querySelector("#workflow-tabs"),
  panelBody: document.querySelector("#panel-body"),
  draft: document.querySelector("#draft"),
  theme: document.querySelector("#theme"),
};

document.querySelector("#new-chat").addEventListener("click", createConversation);
document.querySelector("#composer").addEventListener("submit", sendDraft);
document.querySelector("#theme").addEventListener("click", toggleTheme);
document.querySelector("#toggle-panel").addEventListener("click", togglePanel);
document.querySelector("#open-sidebar").addEventListener("click", () => setDrawer("sidebar", true));
document.querySelector("#open-panel").addEventListener("click", () => setDrawer("panel", true));
document.querySelector("#show-end").addEventListener("click", showEnd);
document.querySelector("#close-sidebar").addEventListener("click", closeDrawers);
document.querySelector("#close-panel").addEventListener("click", closeDrawers);
els.backdrop.addEventListener("click", closeDrawers);
els.messages.addEventListener("scroll", rememberFollow);
const jumpLatest = document.querySelector("#jump-latest");
if (jumpLatest) {
  jumpLatest.addEventListener("click", () => {
    followLatest = true;
    stickToBottom();
  });
}
if (typeof window.addEventListener === "function") {
  window.addEventListener("resize", () => syncJumpLatest());
}
document.querySelector("#close-shortcut-help").addEventListener("click", () => setShortcutHelp(false));
document.addEventListener("keydown", onShortcutKey);
if (typeof renderEmptyState === "function") {
  const renderEmptyStateDirect = renderEmptyState;
  renderEmptyState = function renderEmptyState() {
    withPinnedScroll(renderEmptyStateDirect);
  };
}

function attachCardsCss() {
  if (!document.head || typeof document.head.append !== "function") {
    return;
  }
  if (typeof document.getElementById === "function" && document.getElementById("chat-cards-css")) {
    return;
  }
  const link = document.createElement("link");
  link.id = "chat-cards-css";
  link.rel = "stylesheet";
  link.href = "/static/cards.css";
  document.head.append(link);
}

function ensureReasons() {
  if (typeof window !== "undefined" && window.GatewayReasons) {
    return Promise.resolve();
  }
  if (!document.head || typeof document.head.append !== "function") {
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    const script = document.createElement("script");
    script.src = "/static/reasons.js";
    script.onload = () => resolve();
    script.onerror = () => resolve();
    document.head.append(script);
  });
}

attachCardsCss();
applyStoredTheme();
document.addEventListener("DOMContentLoaded", boot);


function shortcutHelp() {
  return document.querySelector("#shortcut-help");
}

function isTypingTarget(node) {
  if (!node || node.isContentEditable) {
    return Boolean(node && node.isContentEditable);
  }
  const tag = node.tagName;
  return tag === "TEXTAREA" || tag === "INPUT" || tag === "SELECT";
}

function setShortcutHelp(open) {
  const dialog = shortcutHelp();
  if (!dialog) {
    return;
  }
  dialog.hidden = !open;
  if (open) {
    document.querySelector("#close-shortcut-help").focus();
  }
}

function onShortcutKey(event) {
  if (event.isComposing) {
    return;
  }
  const dialog = shortcutHelp();
  if (event.key === "Escape" && dialog && !dialog.hidden) {
    event.preventDefault();
    event.stopImmediatePropagation();
    setShortcutHelp(false);
    return;
  }
  if (
    event.key === "?"
    && !event.repeat
    && !event.ctrlKey
    && !event.metaKey
    && !event.altKey
    && !isTypingTarget(event.target)
  ) {
    event.preventDefault();
    setShortcutHelp(!dialog || dialog.hidden);
  }
}

function visiblePart(value) {
  if (value === null || value === undefined) {
    return null;
  }
  const text = String(value).trim();
  if (!text || text === "None" || text === "null" || text === "none") {
    return null;
  }
  return text;
}

function joinParts(...values) {
  return values.map(visiblePart).filter(Boolean).join(" · ");
}

function sanitizeCallText(text) {
  if (!text) {
    return text;
  }
  const newline = text.indexOf("\n");
  const first = newline === -1 ? text : text.slice(0, newline);
  const rest = newline === -1 ? "" : text.slice(newline);
  const pieces = first.split(" · ");
  if (pieces.length < 2) {
    return text;
  }
  return joinParts(...pieces) + rest;
}

function renderRelayErrors(errors, recovered = []) {
  const banner = document.querySelector("#relay-errors");
  if (!banner || !Array.isArray(errors)) return;
  const rows = errors.map(({node, label, action}) => {
    const row = document.createElement("li");
    row.textContent = [node, label, action].join(" · ");
    return row;
  });
  if (recovered.length > 0) {
    const row = document.createElement("li");
    row.textContent = `중계 복구 · ${recovered.join(", ")}`;
    rows.push(row);
  }
  banner.replaceChildren(...rows);
  banner.hidden = rows.length === 0;
}

var liveStateUi = {
  notice: "",
  closed: false,
  delay: 1000,
  inflight: false,
  started: false,
  lastFetched: false,
  last: null,
  onPlaza: null,
};

function liveStatePollPlan(status, previousDelayMs, baseDelayMs) {
  const base = Number.isFinite(baseDelayMs) && baseDelayMs > 0 ? baseDelayMs : 1000;
  const previous = Number.isFinite(previousDelayMs) && previousDelayMs > 0 ? previousDelayMs : base;
  if (status === 404) {
    return { stop: true, delayMs: 0, notice: "실시간 상태 없음" };
  }
  if (status === 503) {
    const start = previous < base ? base : previous;
    return { stop: false, delayMs: Math.min(30000, start * 2), notice: "" };
  }
  return { stop: false, delayMs: base, notice: "" };
}

function runLivePoll(statuses, baseDelayMs) {
  const steps = [];
  const base = Number.isFinite(baseDelayMs) && baseDelayMs > 0 ? baseDelayMs : 1000;
  let delay = base;
  const list = Array.isArray(statuses) ? statuses : [];
  for (const status of list) {
    const plan = liveStatePollPlan(status, delay, base);
    steps.push(plan);
    if (plan.stop) {
      break;
    }
    delay = plan.delayMs;
  }
  return steps;
}

function paintLiveStateNotice() {
  if (typeof document.getElementById !== "function") {
    return;
  }
  const bar = document.getElementById("statusbar");
  if (!bar) {
    return;
  }
  let note = typeof bar.querySelector === "function" ? bar.querySelector("[data-live-state]") : null;
  if (!liveStateUi.notice) {
    if (note && typeof note.remove === "function") note.remove();
    return;
  }
  if (!note) {
    note = document.createElement("span");
    note.className = "statusbar-live";
    note.dataset.liveState = "missing";
    bar.append(note);
  }
  note.textContent = liveStateUi.notice;
}

function ensureLiveStateLoop() {
  if (liveStateUi.started) {
    return;
  }
  liveStateUi.started = true;
  refreshRelayErrors();
}

async function refreshRelayErrors() {
  if (liveStateUi.closed || liveStateUi.inflight) {
    return;
  }
  liveStateUi.inflight = true;
  let status = 0;
  let data = null;
  try {
    const response = await fetch("/api/live-state");
    status = Number.isInteger(response.status) ? response.status : 0;
    if (response.ok) data = await response.json();
  } catch {
    status = 0;
  }
  liveStateUi.inflight = false;
  const plan = liveStatePollPlan(status, liveStateUi.delay, 1000);
  if (plan.notice) liveStateUi.notice = plan.notice;
  else if (status === 200) liveStateUi.notice = "";
  paintLiveStateNotice();
  liveStateUi.lastFetched = true;
  liveStateUi.last = data;
  if (typeof liveStateUi.onPlaza === "function") liveStateUi.onPlaza(data);
  if (plan.stop) {
    liveStateUi.closed = true;
    renderRelayErrors([]);
    return;
  }
  liveStateUi.delay = plan.delayMs;
  if (data) renderRelayErrors(data.relay_errors, data.recovered);
  window.setTimeout(refreshRelayErrors, plan.delayMs);
}

async function boot() {
  attachCardsCss();
  await ensureReasons();
  const data = await getJSON("/api/bootstrap").catch(handleChatError);
  if (!data) return;
  renderRelayErrors(data.relay_errors, data.recovered);
  ensureLiveStateLoop();
  state.conversations = data.conversations;
  state.workflows = data.workflows || [];
  state.live = data.live || state.live;
  renderAssistants(data.assistants);
  const first = initialScenario(data);
  renderConversations(data.conversations, first);
  if (data.conversations.length === 0) {
    renderEmptyState();
    return;
  }
  await openScenario(first);
}

function initialScenario(data) {
  const asked = new URLSearchParams(window.location.search).get("scenario");
  const known = data.conversations.filter((row) => row.scenario).map((row) => row.scenario);
  if (asked && known.includes(asked)) {
    return asked;
  }
  return (data.workflows && data.workflows[0]) || "S1";
}

async function openScenario(scenario) {
  try {
    state.screen = await getJSON("/api/sessions/" + scenario);
  } catch (error) {
    handleChatError(error);
    return;
  }
  state.exampleId = null;
  state.panelMode = "focus";
  state.lastCursor = null;
  renderConversations(state.conversations, scenario);
  renderTabs(scenario);
  renderThread();
  closeDrawers();
  if (window.history && window.history.replaceState) {
    window.history.replaceState(null, "", "?scenario=" + encodeURIComponent(scenario));
  }
}

function renderTabs(currentId) {
  if (!els.tabs) {
    return;
  }
  const restoreFocus = chatA11y.preserveListFocus(els.tabs);
  els.tabs.replaceChildren();
  const label = document.createElement("span");
  label.className = "tabs-label";
  label.textContent = "재생";
  els.tabs.append(label);
  for (const id of state.workflows) {
    const row = state.conversations.find((item) => item.id === id);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tab";
    button.dataset.id = id;
    button.textContent = id;
    if (row) {
      button.title = row.title;
    }
    if (id === currentId) {
      button.setAttribute("aria-current", "true");
    }
    button.addEventListener("click", () => openScenario(id));
    els.tabs.append(button);
  }
  // 재생 탭은 공식 시나리오·재생 화면에서만 보인다. 새 대화(예시·라이브)에서는 숨긴다.
  els.tabs.hidden = !state.screen || Boolean(state.exampleId);
  restoreFocus();
}

function renderRoots(target, roots) {
  target.replaceChildren();
  for (const row of roots || []) {
    const wrap = document.createElement("div");
    wrap.className = "root-row " + (row.key === "audit_root" ? "primary" : "secondary");
    const dt = document.createElement("dt");
    dt.textContent = row.label;
    const dd = document.createElement("dd");
    dd.textContent = row.value;
    wrap.append(dt, dd);
    target.append(wrap);
  }
}

async function createConversation() {
  const item = await sendJSON("/api/conversations", {}).catch(handleChatError);
  if (!item) return;
  const data = await getJSON("/api/bootstrap").catch(handleChatError);
  if (!data) return;
  state.drafts[item.id] = [];
  state.exampleId = item.id;
  state.screen = null;
  state.panelMode = "focus";
  state.conversations = data.conversations;
  state.live = data.live || state.live;
  renderAssistants(data.assistants);
  renderTabs(null);
  renderConversations(data.conversations, item.id);
  renderExampleThread(item);
  closeDrawers();
}

async function sendDraft(event) {
  event.preventDefault();
  if (globalThis.harnessComposer && harnessComposer.install) harnessComposer.install();
  const text = els.draft.value;
  if (!text.trim()) {
    return;
  }
  const conversationId = state.exampleId || (state.screen && state.screen.id);
  if (!conversationId) {
    return;
  }
  const result = await sendJSON("/api/messages", { conversation_id: conversationId, text }).catch(handleChatError);
  if (!result) return;
  els.draft.value = "";
  if (globalThis.harnessComposer && harnessComposer.afterSend) harnessComposer.afterSend();
  if (state.exampleId) {
    const assistant = {
      ...result.assistant,
      live: result.live === true,
      gateway: result.gateway,
      fallback: result.fallback,
    };
    state.drafts[state.exampleId].push(result.user, assistant);
    renderExampleMessages();
    if (result.panel) {
      const saved = state.panels[state.exampleId];
      state.panels[state.exampleId] = {
        panel: result.panel,
        lattice: result.lattice,
        previous: saved ? saved.panel : emptyPanel(),
      };
      renderExamplePanel();
    }
  } else {
    appendLocal(result.user);
    appendLocal(result.assistant);
  }
  if (result.assistant.open_scenario) {
    await openScenario(result.assistant.open_scenario);
  }
}

function renderAssistants(rows) {
  if (globalThis.harnessComposer && harnessComposer.install) harnessComposer.install();
  state.assistantRows = Array.isArray(rows) ? rows : [];
  els.assistantList.replaceChildren();
  const selected = state.assistantId;
  for (const row of rows) {
    const li = document.createElement("li");
    li.className = "assistant-row";
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = "radio";
    input.name = "connected-assistant";
    input.value = row.id;
    input.checked = row.id === selected;
    input.addEventListener("change", () => {
      if (!input.checked) return;
      state.assistantId = input.value;
      refreshExampleMeta();
    });
    const name = document.createElement("span");
    name.className = "assistant-name";
    name.textContent = row.id;
    label.append(input, name);
    const role = document.createElement("span");
    role.className = "role";
    role.textContent = row.role;
    li.append(label, role);
    els.assistantList.append(li);
  }
  if (globalThis.harnessComposer && harnessComposer.syncNotice) harnessComposer.syncNotice();
}

function renderConversations(rows, currentId) {
  if (globalThis.harnessComposer && harnessComposer.install) harnessComposer.install();
  const restoreFocus = chatA11y.preserveListFocus(els.convList);
  const query = mountConvSearch(els.convList);
  const visible = filterConversationRows(rows, query);
  const exampleGroup = "내 대화";
  renderConversationList(els.convList, visible, currentId, { openScenario, openExample, badge, exampleGroup });
  restoreFocus();
  if (globalThis.harnessComposer && harnessComposer.syncNotice) harnessComposer.syncNotice();
}

function openExample(row) {
  state.screen = null;
  state.exampleId = row.id;
  renderTabs(null);
  renderRoots(els.roots, []);
  state.exampleId = row.id;
  if (!state.drafts[row.id]) {
    state.drafts[row.id] = [];
  }
  renderConversations(state.conversations, row.id);
  renderExampleThread(row);
  closeDrawers();
}

function renderExampleThread(row) {
  renderRoots(els.roots, []);
  refreshExampleMeta();
  renderExampleMessages();
  renderExamplePanel();
}

function renderExampleTitle() {
  const row = state.conversations.find((item) => item.id === state.exampleId);
  els.title.textContent = row ? row.title : "새 대화";
  els.title.append(document.createTextNode(" "));
  els.title.append(badge(row || { example: true }));
}

function liveSelected() {
  return Boolean(state.live && state.live.enabled) && state.assistantId === LIVE_ASSISTANT;
}

// 비서 선택이 바뀌어도 불린다(server.py의 선택 스크립트). 머리 문구·배지·목록 묶음 제목·빈 화면을 맞춘다.
function refreshExampleMeta() {
  const currentId = state.exampleId || (state.screen && state.screen.id);
  if (currentId && state.conversations.length) {
    renderConversations(state.conversations, currentId);
  }
  if (!state.exampleId) {
    return;
  }
  els.meta.textContent = liveSelected() ? LIVE_META : EXAMPLE_META;
  renderExampleTitle();
  if ((state.drafts[state.exampleId] || []).length === 0) {
    renderExampleMessages();
    renderExamplePanel();
  }
}

function renderExamplePanel() {
  const saved = state.panels[state.exampleId];
  if (saved) {
    renderPanel(saved.panel, { lattice: saved.lattice }, saved.previous);
  } else {
    renderPanel(emptyPanel(), null);
  }
}

function renderExampleMessages() {
  const messages = state.drafts[state.exampleId] || [];
  withPinnedScroll(() => {
    els.messages.replaceChildren();
    renderDemoErrors(messages);
    if (messages.length === 0) {
      renderEmptyState();
      return;
    }
    for (const message of messages) {
      els.messages.append(renderMessage(message, null));
    }
  });
  stickToBottom();
}

function renderThread() {
  const screen = state.screen;
  els.title.textContent = screen.title;
  const run = screen.run;
  els.meta.textContent =
    `${screen.demo_mode === "replay" ? "재생 · " : ""}seed ${screen.seed} · auto ${run.steps_auto} · held ${run.steps_held} · pass ${run.pass} · marking ${run.marking}`;
  renderRoots(els.roots, screen.roots);
  withPinnedScroll(() => {
    els.messages.replaceChildren();
    for (const [index, message] of screen.messages.entries()) {
      const node = renderMessage(message, screen.focus_message_id);
      chatA11y.makeMessageSelectable(node, index + 1, () => selectMessage(message.id));
      els.messages.append(node);
    }
    if (screen.messages.length === 0) {
      renderEmptyState();
    }
    renderDemoErrors(screen.messages);
  });
  selectMessage(screen.focus_message_id);
  document.dispatchEvent(new CustomEvent("gw:view", { detail: harnessViewDetail() }));
}

function roleLabel(role) {
  return ROLE_LABEL[role] || "에이전트";
}

function collectSecrets(value, found) {
  if (Array.isArray(value)) {
    for (const item of value) {
      collectSecrets(item, found);
    }
    return;
  }
  if (!value || typeof value !== "object") {
    return;
  }
  for (const [key, item] of Object.entries(value)) {
    if (SECRET_FIELDS.has(String(key).toLowerCase()) && typeof item === "string" && item.length >= SECRET_MIN) {
      found.add(item);
    }
    collectSecrets(item, found);
  }
}

function redactText(text, secrets) {
  const ordered = [...secrets].filter((item) => item.length >= SECRET_MIN).sort((a, b) => b.length - a.length || (a < b ? -1 : a > b ? 1 : 0));
  let next = text;
  for (const secret of ordered) {
    next = next.split(secret).join("");
  }
  return next;
}

function scrubJson(value, secrets) {
  if (typeof value === "string") {
    return redactText(value, secrets);
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value === "boolean" || value === null) {
    return value;
  }
  if (Array.isArray(value)) {
    return value.map((item) => scrubJson(item, secrets));
  }
  if (value && typeof value === "object") {
    const out = {};
    for (const [key, item] of Object.entries(value)) {
      if (SECRET_FIELDS.has(String(key).toLowerCase())) {
        continue;
      }
      out[key] = scrubJson(item, secrets);
    }
    return out;
  }
  return null;
}

function sortJson(value) {
  if (Array.isArray(value)) {
    return value.map(sortJson);
  }
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value).sort()) {
      out[key] = sortJson(value[key]);
    }
    return out;
  }
  return value;
}

function toolCallList(message) {
  return Array.isArray(message.tool_calls) ? message.tool_calls.filter((call) => call && typeof call === "object") : [];
}

function toolCallBlock(call, secrets, gatewayRow = false) {
  if (window.GatewayStream) {
    const clean = (value) => typeof value === "string" ? redactText(value, secrets) : "";
    const exact = (value) => clean(value) === value ? value : "";
    const rawArgs = gatewayRow ? call.args : call.arguments ?? call.args ?? {};
    const args = rawArgs === undefined ? undefined : JSON.stringify(
      sortJson(scrubJson(rawArgs, secrets)),
      (_key, value) => value && typeof value === "object" && !Array.isArray(value)
        ? Object.fromEntries(Object.entries(value).map(([key, item]) => [clean(key), item]))
        : value,
      2
    );
    const hash = exact(call.action_hash ?? call.approval_action_hash);
    return window.GatewayStream.toolFrame({
      name: clean(gatewayRow ? call.tool : call.name || call.tool) || (gatewayRow ? "게이트웨이" : "도구"),
      decision: gatewayRow ? exact(call.decision) : "",
      risk: gatewayRow ? exact(call.risk_tier) : "",
      reason: gatewayRow ? exact(call.reason_code) : "",
      args,
      quote: gatewayRow && call.withheld !== true && call.quote
        ? scrubJson(call.quote, secrets) : undefined,
      summary: gatewayRow ? [
        clean(call.owner_id ?? call.actor_id),
        clean(call.transition_id),
        hash.replace(/^sha256:/, "").slice(0, 8),
      ].filter(Boolean).join(" · ") : "",
    });
  }

  const details = document.createElement("details");
  details.className = "tool-call";
  const summary = document.createElement("summary");
  const rawName = typeof call.name === "string" && call.name ? call.name : (typeof call.tool === "string" && call.tool ? call.tool : "도구");
  const name = redactText(rawName, secrets) || "도구";
  summary.textContent = `도구 호출 · ${name}`;
  const pre = document.createElement("pre");
  const rawArgs = call.arguments !== undefined ? call.arguments : call.args;
  pre.textContent = JSON.stringify(sortJson(scrubJson(rawArgs === undefined ? {} : rawArgs, secrets)));
  details.append(summary, pre);
  details.addEventListener("click", (event) => {
    event.stopPropagation();
  });
  summary.addEventListener("keydown", (event) => {
    if ((event.key !== "Enter" && event.key !== " ") || event.isComposing || event.repeat) {
      return;
    }
    event.preventDefault();
    details.open = !details.open;
  });
  return details;
}

function demoErrorNotice(error) {
  let record = error;
  if (typeof record === "string") {
    record = { code: record };
  }
  if (!record || typeof record !== "object" || Array.isArray(record)) {
    return null;
  }
  const secrets = new Set();
  collectSecrets(record, secrets);
  const raw = typeof record.code === "string" ? record.code : (typeof record.kind === "string" ? record.kind : "");
  let code = DEMO_ERROR_CODE.test(raw) ? raw : "unknown";
  if ([...secrets].some((secret) => secret.length >= SECRET_MIN && code.includes(secret))) {
    code = "unknown";
  }
  return { code, action: DEMO_ERROR_ACTIONS[code] || DEMO_ERROR_DEFAULT };
}

function demoErrorLine(notice) {
  const line = document.createElement("p");
  const code = document.createElement("code");
  code.className = "error-code";
  code.textContent = notice.code;
  line.append(code, document.createTextNode(` ${notice.action}`));
  return line;
}

function renderDemoErrors(messages) {
  const region = document.querySelector("#demo-error");
  if (!region) {
    return;
  }
  region.replaceChildren();
  for (const message of messages || []) {
    const notice = demoErrorNotice(message && message.error);
    if (notice) {
      region.append(demoErrorLine(notice));
    }
  }
}

function appendDemoError(message) {
  const notice = demoErrorNotice(message && message.error);
  const region = document.querySelector("#demo-error");
  if (!notice || !region) {
    return;
  }
  region.append(demoErrorLine(notice));
}

const ATTEMPT_ERROR_TEXT = Object.freeze({
  timeout: "AI 응답 시간이 초과됐다.",
  connection: "AI 서비스에 연결하지 못했다.",
  http_429: "AI 서비스의 요청 한도에 도달했다.",
  http_502: "AI 서비스의 중계 응답에 오류가 있다.",
  http_503: "AI 서비스를 일시적으로 사용할 수 없다.",
  http_504: "AI 서비스의 중계 응답 시간이 초과됐다.",
  llm_unavailable: "AI 응답을 받지 못했다.",
  bad_response: "AI 응답 형식이 올바르지 않다.",
  invalid_response: "AI 응답 형식이 올바르지 않다.",
  invalid_ai_proposal: "AI 도구 제안이 단계의 요구와 일치하지 않는다.",
  unknown: "분류되지 않은 오류가 발생했다.",
});

function renderAttemptSummary(attempts) {
  const count = attempts?.count;
  if (!Number.isSafeInteger(count) || count < 1 || !Array.isArray(attempts.errors)) return null;

  const codes = attempts.errors.slice(0, count).map((value) =>
    typeof value === "string" && Object.hasOwn(ATTEMPT_ERROR_TEXT, value) ? value : "unknown");
  const details = document.createElement("details");
  details.className = "attempt-summary";
  details.open = codes.length <= 2;
  const summary = document.createElement("summary");
  summary.textContent = `시도 ${count}회 · 오류 ${codes.length}건`;
  const list = document.createElement("ul");
  if (codes.length === 0) {
    const empty = document.createElement("li");
    empty.textContent = "오류 없음";
    list.append(empty);
  }
  for (const value of codes) {
    const item = document.createElement("li");
    const code = document.createElement("code");
    code.textContent = value;
    item.append(code, document.createTextNode(` ${ATTEMPT_ERROR_TEXT[value]}`));
    list.append(item);
  }
  details.append(summary, list);
  return details;
}

function renderMessage(message, focusId) {
  const article = document.createElement("article");
  article.className = "message " + message.role;
  article.dataset.id = message.id || "";
  if (message.id && message.id === focusId) {
    article.classList.add("selected");
  }
  const secrets = new Set();
  collectSecrets(message, secrets);
  const who = document.createElement("div");
  who.className = "who";
  who.textContent = roleLabel(message.role);
  const badgeNode = message.example ? exampleBadge() : null;
  const stream = window.GatewayStream;
  const assistant = message.role === "assistant" || message.role === "agent";
  const replayId = state.screen?.demo_mode === "replay" && state.screen.id;
  const replayRow = stream && replayId && assistant &&
    message.cursor?.audit?.find((row) => message.id === replayId + ":" + row.seq);
  const bodyMessage = replayRow
    ? { ...message, text: (message.text || "").split("\n").slice(2).join("\n") }
    : message;
  const body = messageBody(bodyMessage, secrets);
  if (stream) {
    article.classList.add("stream-message");
  }
  if (stream && assistant) {
    const id = typeof message.assistant_id === "string" ? redactText(message.assistant_id, secrets) : "";
    const name = typeof message.assistant_name === "string" ? redactText(message.assistant_name, secrets) : "";
    const header = stream.author(name || id || roleLabel(message.role), id || "에이전트");
    if (badgeNode) header.append(badgeNode);
    article.append(header, body);
  } else if (message.role === "user") {
    who.classList.add("sr-only");
    const bubble = document.createElement("div");
    bubble.className = "user-bubble";
    bubble.append(body);
    article.append(who);
    if (badgeNode) article.append(badgeNode);
    article.append(bubble);
  } else if (assistant) {
    const avatar = document.createElement("span");
    avatar.className = "assistant-avatar";
    avatar.setAttribute("aria-hidden", "true");
    const initial = Array.from(who.textContent || "에")[0];
    avatar.textContent = initial;
    if (badgeNode) who.append(document.createTextNode(" "), badgeNode);
    article.append(avatar, who, body);
  } else {
    if (badgeNode) who.append(document.createTextNode(" "), badgeNode);
    article.append(who, body);
  }
  const gatewayRows = replayRow ? [{
    ...replayRow,
    args: message.cards?.find((card) => card.tool === replayRow.tool &&
      card.action_hash && card.action_hash === replayRow.approval_action_hash)?.args,
  }] : message.gateway;
  const frames = gatewayCards({ role: message.role, gateway: gatewayRows }, secrets);
  if (!stream || frames.length === 0) {
    for (const call of toolCallList(message)) {
      article.append(toolCallBlock(call, secrets));
    }
  }
  article.append(...frames);
  if (assistant && message.live_ai_attempts) {
    const attempts = renderAttemptSummary(message.live_ai_attempts);
    if (attempts) article.append(attempts);
  }
  if (message.fallback && state.live && state.live.enabled) {
    const line = document.createElement("p");
    line.className = "fallback-line";
    line.setAttribute("role", "note");
    line.textContent = FALLBACK_LINE;
    article.append(line);
  }
  for (const card of message.cards || []) {
    article.append(mountApprovalCard(card));
  }
  if (stream && assistant) {
    const rows = Array.isArray(gatewayRows) ? gatewayRows : [];
    const hashes = [message.action_hash,
      ...rows.map((row) => row?.action_hash ?? row?.approval_action_hash),
      ...(message.cards || []).map((card) => card.action_hash)]
      .filter((hash) => typeof hash === "string" && hash && redactText(hash, secrets) === hash);
    if (body.textContent || hashes.length) {
      article.append(stream.actions(body, [...new Set(hashes)]));
    }
  }
  return article;
}

// LIVE-P104: 판정 카드는 게이트웨이 행(message.gateway)만 읽는다. 모델 본문은 보지 않는다.
function gatewayCards(message, secrets) {
  const rows = Array.isArray(message.gateway) ? message.gateway : [];
  if (message.role !== "assistant") return [];
  if (window.GatewayStream) {
    return rows.filter((row) => row && typeof row === "object")
      .map((row) => toolCallBlock(row, secrets, true));
  }
  if (typeof window.renderVerdictCard !== "function") return [];
  return rows.map((row) => window.renderVerdictCard(row));
}

// LIVE-P103: 마크다운은 라이브 비서 말풍선에만 쓴다. 나머지는 textContent다.
function messageBody(message, secrets) {
  const raw = sanitizeCallText(message.text);
  const text = typeof raw === "string" ? redactText(raw, secrets || new Set()) : raw;
  if (message.live === true && message.role === "assistant" && typeof window.renderMarkdown === "function") {
    const fragment = window.renderMarkdown(text || "");
    const body = window.GatewayStream?.body("", fragment) || document.createElement("div");
    if (!window.GatewayStream) {
      body.className = "md";
      body.append(fragment);
    }
    return body;
  }
  if (window.GatewayStream) return window.GatewayStream.body(text || "");
  const body = document.createElement("p");
  body.textContent = text;
  return body;
}

function mountApprovalCard(card) {
  if (card?.withheld !== true && typeof window.renderApprovalView === "function") {
    const node = window.renderApprovalView(card);
    if (!node.querySelector("form, button:not([data-copy]), input, textarea, select, a")) {
      return node;
    }
  }
  const fallback = document.createElement("p");
  fallback.textContent = "확인 대기";
  return fallback;
}

function selectMessage(id) {
  const screen = state.screen;
  if (!screen) {
    return;
  }
  state.panelMode = "focus";
  for (const node of els.messages.querySelectorAll(".message")) {
    const current = node.dataset.id === id;
    node.classList.toggle("selected", current);
    node.querySelector(".message-session")?.setAttribute("aria-current", String(current));
  }
  const message = screen.messages.find((item) => item.id === id);
  const cursor = message ? message.cursor : screen.panel;
  renderPanel(cursor, screen, state.lastCursor);
  state.lastCursor = cursor;
  const selected = els.messages.querySelector(".message.selected");
  if (selected) {
    selected.scrollIntoView({ block: "start" });
  }
}

function showEnd() {
  if (!state.screen) {
    return;
  }
  state.panelMode = "end";
  renderPanel(state.screen.end_panel, state.screen, state.lastCursor);
  state.lastCursor = state.screen.end_panel;
}

function renderPanel(cursor, screen, previous) {
  const root = els.panelBody;
  const before = previous ? panelSnapshot(previous) : null;
  const after = panelSnapshot(cursor);
  const status = sectionStatus(cursor, screen, before, after);
  if (!window.harnessPanel) {
    root.replaceChildren(status, sectionAudit(cursor.audit || [], before, screen));
    const memoryHtml = cursor.memory?.html;
    if (memoryHtml) {
      const template = document.createElement("template");
      template.innerHTML = memoryHtml;
      root.append(template.content);
    }
    return;
  }
  if (!root.harnessTabs) {
    root.harnessTabs = window.harnessPanel.mount(root);
    window.harnessPanel.observePlaza((data) => {
      root.harnessPlaza = data;
      root.renderPlaza();
    });
  }
  const tabs = root.harnessTabs;
  root.renderPlaza = () => {
    const restoreLink = document.activeElement?.classList.contains("harness-panel-map");
    tabs.plaza.replaceChildren(sectionPlaza(cursor, root.harnessPlaza));
    if (restoreLink) tabs.plaza.querySelector(".harness-panel-map").focus({ preventScroll: true });
  };
  tabs.setPending(after.pending);
  tabs.status.replaceChildren(status);
  root.renderPlaza();

  const focused = document.activeElement?.closest("[data-audit-message]");
  tabs.audit.replaceChildren(sectionAudit(cursor.audit || [], before, screen));
  if (focused && !tabs.audit.hidden) {
    const row = [...tabs.audit.querySelectorAll("[data-audit-message]")]
      .find((item) => item.dataset.auditMessage === focused.dataset.auditMessage);
    (row || tabs.audit).focus({ preventScroll: true });
  }
}

function sectionStatus(cursor, screen, before, after) {
  const section = document.createElement("div");
  if (cursor.pending_t2?.length) {
    section.append(sectionPending("대기 중 T2 승인", cursor.pending_t2));
  }
  if (cursor.pending_other?.length) {
    section.append(sectionPending("확인 대기", cursor.pending_other));
  }
  section.append(statRow(before, after));
  if (!screen && isEmptyPanel(cursor)) {
    const guide = document.createElement("p");
    guide.className = "panel-guide";
    guide.textContent = state.exampleId && !liveSelected() ? EXAMPLE_PANEL_GUIDE : EMPTY_PANEL_GUIDE;
    section.append(guide);
  }
  const memory = screen?.run?.memory;
  if (memory) {
    const counts = ["l3_labeled_in_shared", "hospital_plaintext_in_shared"]
      .filter((key) => memory[key] != null)
      .map((key) => `${key} ${memory[key]}`);
    if (counts.length) section.append(mutedLine(`런 종료 메모리 · ${counts.join(" · ")}`));
  }
  section.append(sectionLattice(screen), sectionActors(cursor, before, after));
  if (window.harnessPanel && Array.isArray(cursor.memory?.entries)) {
    section.append(sectionMemory(cursor.memory.entries));
  }
  return section;
}

function sectionMemory(entries) {
  const section = panelSection("런 종료 메모리 항목");
  section.dataset.readonly = "true";
  if (!entries.length) {
    section.append(mutedLine("0건"));
    return section;
  }
  const list = document.createElement("dl");
  for (const entry of entries) {
    const key = document.createElement("dt");
    key.append(panelText("code", "", entry.key));
    list.append(key, panelText("dd", "", entry.value));
  }
  section.append(list);
  return section;
}

function isEmptyPanel(cursor) {
  return !cursor.marking && !(cursor.audit || []).length && !(cursor.actors || []).length;
}

// 직전 패널과 비교할 값. 표시 전용이며 서버 값을 바꾸지 않는다.
function panelSnapshot(cursor) {
  const audit = cursor.audit || [];
  const actors = Object.fromEntries((cursor.actors || []).map((actor) => [
    actor.actor_id, panelActorFields(actor),
  ]));
  return {
    marking: visiblePart(cursor.marking) || "—",
    audit: cursor.audit_count ?? audit.length,
    pending: (cursor.pending_t2 || []).length + (cursor.pending_other || []).length,
    lastSeq: audit.length ? Math.max(...audit.map((row) => Number(row.seq))) : -1,
    actors,
  };
}

function statRow(before, after) {
  const row = document.createElement("div");
  row.className = "stat-row";
  row.append(
    statCell("marking", after.marking, before && before.marking, "stat-marking"),
    statCell("감사", String(after.audit), before && String(before.audit)),
    statCell("대기", String(after.pending), before && String(before.pending)),
  );
  return row;
}

function statCell(label, value, beforeValue, extra) {
  const cell = document.createElement("div");
  cell.className = "stat" + (extra ? " " + extra : "");
  const name = document.createElement("span");
  name.className = "stat-label";
  name.textContent = label;
  const number = document.createElement("span");
  number.className = "stat-value mono";
  number.textContent = value;
  cell.append(name, number);
  markChange(cell, beforeValue, value);
  return cell;
}

// 값이 바뀐 칸에 "이전 → 다음" 칩과 강조 클래스를 단다. 애니메이션은 CSS가 맡는다.
function markChange(node, beforeValue, afterValue) {
  if (beforeValue === null || beforeValue === undefined || beforeValue === false || beforeValue === afterValue) {
    return;
  }
  node.classList.add("changed");
  const chip = document.createElement("span");
  chip.className = "change-chip mono";
  chip.textContent = `${beforeValue} → ${afterValue}`;
  chip.title = chip.textContent;
  node.append(chip);
}

function panelText(tag, className, value) {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = value;
  return node;
}

function panelSection(heading) {
  const section = document.createElement("section");
  section.className = "panel-section";
  section.append(panelText("h3", "", heading));
  return section;
}

function sectionRoots(screen) {
  const roots = screen?.roots || [];
  const auditRoot = roots.find((row) => row.key === "audit_root")?.value ?? screen?.run?.audit_root;
  const resultHash = screen?.trace?.result_hash;
  const summary = typeof auditRoot === "string"
    ? `audit_root ${auditRoot.replace(/^sha256:/, "").slice(0, 16)}` : "감사 루트";
  const details = document.createElement("div");
  if (!roots.length && !auditRoot && !resultHash) return details;
  const fold = document.createElement("details");
  fold.append(panelText("summary", "mono", summary));
  const list = document.createElement("dl");
  list.className = "roots";
  renderRoots(list, roots.length ? roots : auditRoot ? [
    { key: "audit_root", label: "audit_root", value: auditRoot },
  ] : []);
  fold.append(list);
  if (resultHash) fold.append(panelText("p", "lattice mono", `result_hash ${resultHash}`));
  details.append(fold);
  return details;
}

function mutedLine(text) {
  return panelText("p", "lattice empty-note", text);
}

function sectionLattice(screen) {
  const section = document.createElement("div");
  const lattice = screen?.lattice;
  if (lattice?.blp?.length) section.append(latticeLine("BLP", lattice.blp));
  if (lattice?.biba?.length) section.append(latticeLine("Biba", lattice.biba));
  return section;
}

function latticeLine(name, levels) {
  return panelText("p", "lattice", `${name} ${levels.map((item) => item.level).join(" < ")}`);
}

function panelActorFields(actor) {
  const conf = actor.labels?.conf ?? actor.blp;
  const integ = actor.labels?.integ ?? actor.biba;
  const taint = [actor.taint?.conf, actor.taint?.integ].filter(visiblePart);
  return [
    visiblePart(conf) ? `BLP ${conf}` : null,
    visiblePart(integ) ? `Biba ${integ}` : null,
    taint.length ? `오염 ${taint.join("·")}` : null,
  ];
}

function sectionActors(cursor, before, after) {
  const section = panelSection("등급 및 오염");
  const list = document.createElement("ul");
  list.className = "harness-panel-actors";
  for (const actor of cursor.actors || []) {
    if (!visiblePart(actor.actor_id)) continue;
    const item = document.createElement("li");
    item.append(panelText("strong", "", actor.actor_id));
    after.actors[actor.actor_id].forEach((value, index) => {
      if (!value) return;
      const chip = panelText("span", "harness-panel-chip", value);
      const old = before && Object.hasOwn(before.actors, actor.actor_id)
        ? before.actors[actor.actor_id][index] : null;
      markChange(chip, before ? old ?? "—" : null, value);
      item.append(chip);
    });
    list.append(item);
  }
  section.append(list.childElementCount ? list : mutedLine("행위자 기록 없음"));
  return section;
}

function sectionChain(verified) {
  const line = document.createElement("div");
  if (typeof verified === "boolean") {
    line.append(panelText("p", `harness-panel-chain ${verified ? "allow" : "deny"}`,
      verified ? "체인 ✓ 정상" : "체인 ✕ 확인 필요"));
  }
  return line;
}

function sectionPlaza(cursor, plaza) {
  const section = panelSection("주인별 상태");
  const list = document.createElement("ul");
  list.className = "harness-panel-owners";
  for (const actor of plaza?.cards || cursor.actors || []) {
    if (!visiblePart(actor.actor_id)) continue;
    const card = document.createElement("li");
    card.append(panelText("h4", "", actor.actor_id));
    const confirmation = { pending: "⏳ 확인 대기", complete: "✓ 완료", 대기: "⏳ 확인 대기", 완료: "✓ 완료" };
    const label = Object.hasOwn(confirmation, actor.confirmation)
      ? confirmation[actor.confirmation] : null;
    const values = [...panelActorFields(actor), actor.adapter, label];
    for (const value of values.filter(visiblePart)) {
      card.append(panelText("span", "harness-panel-chip", value));
    }
    list.append(card);
  }
  section.append(list.childElementCount ? list : mutedLine("주인 기록 없음"));
  section.append(sectionChain(plaza?.chain));
  const link = panelText("a", "harness-panel-map", "메모리 지도 열기");
  link.href = "/mesh/";
  section.append(link);
  return section;
}

// 대기 승인은 판정 카드와 같은 조회 전용 승인 카드로 그린다. 있는 필드만 보인다.
function sectionPending(heading, rows) {
  const section = document.createElement("section");
  section.className = "panel-section";
  const title = document.createElement("h3");
  title.textContent = heading;
  section.append(title);
  if (!rows.length) {
    section.append(mutedLine("대기 중인 승인이 없어요"));
    return section;
  }
  const list = document.createElement("ul");
  list.className = "pending-list";
  for (const row of rows) {
    const li = document.createElement("li");
    if (row.withheld === true || typeof window.renderApprovalView !== "function") {
      li.textContent = joinParts(row.transition_id, row.tool, row.risk_tier, row.reason_code, row.actor_id);
    } else {
      li.append(window.renderApprovalView(row));
    }
    list.append(li);
  }
  section.append(list);
  return section;
}

function shortHash(value) {
  const text = visiblePart(value);
  if (!text) {
    return "";
  }
  return text.replace(/^sha256:/, "").slice(0, 8);
}

const DECISION_LABEL = { allow: "✓ 허용", pending: "⏳ 확인 대기", deny: "✕ 거부" };

function sectionAudit(rows, before, screen) {
  const section = panelSection("최근 감사 기록");
  section.append(sectionChain(screen?.checks?.chains_ok), sectionRoots(screen));
  if (!rows.length) {
    section.append(mutedLine("감사 기록 없음"));
    return section;
  }
  const messages = new Map();
  for (const message of screen?.messages || []) {
    const record = message.cursor?.audit?.at(-1);
    if (record?.record_hash) messages.set(record.record_hash, message.id);
  }
  const items = rows.map((row) => auditItem(row, before,
    row.message_id ?? messages.get(row.record_hash))).reverse();
  const list = document.createElement("ol");
  list.className = "audit harness-panel-timeline";
  list.append(...items.slice(0, AUDIT_RECENT));
  section.append(list);
  const older = items.slice(AUDIT_RECENT);
  if (older.length) {
    const fold = document.createElement("details");
    fold.className = "audit-older";
    const summary = panelText("summary", "", `이전 ${older.length}건`);
    const olderList = document.createElement("ol");
    olderList.className = list.className;
    olderList.append(...older);
    fold.append(summary, olderList);
    section.append(fold);
  }
  return section;
}

function auditItem(row, before, messageId) {
  const li = document.createElement("li");
  const line = document.createElement("div");
  line.className = "audit-line";
  if (row.seq != null) line.append(panelText("span", "seq", row.seq));
  const tool = visiblePart(row.tool) ? row.tool : row.transition_id;
  if (visiblePart(tool)) line.append(panelText("code", "", tool));
  if (visiblePart(row.decision)) {
    const known = Object.hasOwn(DECISION_LABEL, row.decision);
    line.append(panelText("span", `decision-badge ${known ? row.decision : "other"}`,
      known ? DECISION_LABEL[row.decision] : row.decision));
  }
  const hash = shortHash(row.record_hash);
  if (hash) line.append(panelText("span", "hash-short mono harness-panel-chip", hash));
  if (messageId) {
    line.dataset.auditMessage = messageId;
    line.setAttribute("role", "link");
    line.tabIndex = 0;
    line.addEventListener("click", () => selectMessage(messageId));
    line.addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;
      event.preventDefault();
      selectMessage(messageId);
    });
  }
  li.append(line);
  const detail = document.createElement("details");
  detail.className = "audit-detail";
  if (visiblePart(row.reason_code)) detail.append(panelText("p", "", row.reason_code));
  for (const [key, value] of [["record_hash", row.record_hash], ["prev_hash", row.prev_hash]]) {
    if (visiblePart(value)) detail.append(panelText("p", "hash mono", `${key} ${value}`));
  }
  if (detail.childElementCount) {
    detail.prepend(panelText("summary", "", "감사 상세"));
    li.append(detail);
  }
  if (before && Number(row.seq) > before.lastSeq) li.classList.add("changed", "audit-new");
  return li;
}

function appendLocal(message) {
  els.messages.querySelector("[data-empty-state]")?.remove();
  els.messages.append(renderMessage(message, null));
  appendDemoError(message);
  stickToBottom();
}

function nearBottom(node) {
  return node.scrollHeight - node.scrollTop - node.clientHeight <= FOLLOW_GAP;
}

function syncJumpLatest() {
  const button = document.getElementById("jump-latest");
  if (!button || !els.messages) return;
  const overflow = els.messages.scrollHeight - els.messages.clientHeight > FOLLOW_GAP;
  button.hidden = followLatest || !overflow;
  const composer = document.getElementById("composer");
  const thread = document.querySelector(".thread");
  if (!composer || !thread) return;
  const gap = Math.round(thread.getBoundingClientRect().bottom - composer.getBoundingClientRect().top) + 8;
  button.style.bottom = Math.max(8, gap) + "px";
}

function rememberFollow() {
  if (pinningScroll) {
    return;
  }
  followLatest = nearBottom(els.messages);
  syncJumpLatest();
}

function withPinnedScroll(draw) {
  const keep = followLatest;
  pinningScroll = true;
  try {
    draw();
  } finally {
    pinningScroll = false;
    followLatest = keep;
  }
}

function stickToBottom() {
  if (!followLatest) {
    syncJumpLatest();
    return;
  }
  const node = els.messages;
  pinningScroll = true;
  node.scrollTop = node.scrollHeight;
  window.requestAnimationFrame(() => {
    pinningScroll = false;
    followLatest = nearBottom(node);
    syncJumpLatest();
  });
}

// 새 대화 배지: 실제 LLM과 openai 비서면 '실제 AI', 그 밖의 예시 행은 '예시'. 공식 행은 배지가 없다.
function badge(row) {
  if (row && !row.example) {
    return null;
  }
  return liveSelected() ? liveBadge() : exampleBadge();
}

function exampleBadge() {
  const span = document.createElement("span");
  span.className = "badge";
  span.textContent = "예시";
  return span;
}

function liveBadge() {
  const span = document.createElement("span");
  span.className = "badge badge-live";
  const dot = document.createElement("span");
  dot.className = "live-dot";
  dot.setAttribute("aria-hidden", "true");
  span.append(dot, document.createTextNode("실제 AI"));
  return span;
}

function emptyPanel() {
  return { actors: [], pending_t2: [], pending_other: [], audit: [] };
}

function toggleTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("kg-theme", next);
  els.theme.textContent = next === "dark" ? "라이트" : "다크";
}

function applyStoredTheme() {
  const stored = localStorage.getItem("kg-theme");
  const theme = stored || (typeof matchMedia === "function" && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.dataset.theme = theme;
  els.theme.textContent = theme === "dark" ? "라이트" : "다크";
}

function togglePanel() {
  const button = document.querySelector("#toggle-panel");
  if (window.matchMedia("(max-width: 860px)").matches) {
    setDrawer("panel", !els.panel.classList.contains("open"));
    return;
  }
  const collapsed = els.app.classList.toggle("panel-collapsed");
  button.setAttribute("aria-expanded", String(!collapsed));
  button.textContent = collapsed ? "펼치기" : "접기";
}

function setDrawer(name, open) {
  const node = name === "sidebar" ? els.sidebar : els.panel;
  els.sidebar.classList.toggle("open", name === "sidebar" && open);
  els.panel.classList.toggle("open", name === "panel" && open);
  if (name === "sidebar" && open) {
    els.panel.classList.remove("open");
  }
  if (name === "panel" && open) {
    els.sidebar.classList.remove("open");
  }
  const any = els.sidebar.classList.contains("open") || els.panel.classList.contains("open");
  els.backdrop.hidden = !any;
  node.setAttribute("data-open", String(open));
  chatA11y.syncDrawers();
}

function closeDrawers() {
  els.sidebar.classList.remove("open");
  els.panel.classList.remove("open");
  els.backdrop.hidden = true;
  chatA11y.syncDrawers();
}

async function getJSON(url) {
  const response = await fetch(url);
  return readChatJSON(response);
}

async function sendJSON(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });
  return readChatJSON(response);
}
