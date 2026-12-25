(function (factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
    return;
  }
  globalThis.harnessComposer = api;
  api.install();
  if (typeof renderThread !== "function") {
    document.addEventListener("DOMContentLoaded", function () {
      api.install();
    });
  }
})(function () {
  const CHIP_IDS = ["W1", "W2", "W3", "M1"];
  const SCENARIO_IDS = ["W1", "W2", "W3", "S1", "S2", "S3", "M1"];
  const NOTICE_EXAMPLE = "예시 응답입니다. 서명은 오너 CLI가 합니다.";
  const NOTICE_LIVE = "실제 비서 응답입니다. 서명은 오너 CLI가 합니다.";
  const LIVE_NOTE = "실제 AI: 재현 보장 없음";
  const paletteState = { items: [], index: 0, dismissed: false };
  let homes = null;

  function composerKeyAction(event, context) {
    const ctx = context || {};
    const keyCode = Number(event && event.keyCode);
    const key = event && event.key;
    // 한글 IME는 isComposing이 비고 keyCode만 229인 Enter를 보낸다.
    const composing = Boolean(event && event.isComposing) || keyCode === 229;
    if (composing && (key === "Enter" || keyCode === 229)) return "ignore";
    if (key === "Escape") return ctx.paletteOpen ? "close-palette" : "none";
    if (ctx.paletteOpen && key === "ArrowDown") return "palette-next";
    if (ctx.paletteOpen && key === "ArrowUp") return "palette-prev";
    if (key === "Enter" && event.shiftKey) return "newline";
    if (key === "Enter") return ctx.paletteOpen ? "palette-run" : "send";
    return "none";
  }

  function sendEnabled(text) {
    return String(text || "").trim().length > 0;
  }

  function noticeFor(live) {
    return live ? NOTICE_LIVE : NOTICE_EXAMPLE;
  }

  function draftRowCount(measured, breaks) {
    const fromMeasure = Number(measured);
    const fromBreaks = Number(breaks);
    const lines = Number.isFinite(fromMeasure) && fromMeasure > 0
      ? Math.ceil(fromMeasure)
      : (Number.isFinite(fromBreaks) && fromBreaks > 0 ? Math.ceil(fromBreaks) : 1);
    if (lines < 1) return 1;
    if (lines > 8) return 8;
    return lines;
  }

  function composerChrome(env) {
    const live = Boolean(env && env.live);
    const raw = env && typeof env.model === "string" ? env.model.trim() : "";
    const model = raw || "기록 없음";
    return {
      fieldMinPx: 52,
      maxLines: 8,
      dataLive: live ? "true" : "false",
      modeChip: live ? "모드 실제" : "모드 예시",
      modelChip: "모델 " + model,
      liveNote: LIVE_NOTE,
      liveNoteShown: live,
    };
  }

  function composerInset(narrow, keyboardPx, composerHeightPx) {
    const keyboard = Math.max(0, Math.round(Number(keyboardPx) || 0));
    const height = Math.max(0, Math.round(Number(composerHeightPx) || 0));
    if (!narrow) return { bottom: "", paddingBottom: "" };
    return {
      bottom: "calc(" + keyboard + "px + var(--statusbar-h, 28px) + env(safe-area-inset-bottom, 0px))",
      paddingBottom: height > 0 ? (height + keyboard + 8) + "px" : "",
    };
  }

  function keyboardInsetPx() {
    if (typeof window === "undefined" || !window.visualViewport) return 0;
    const viewport = window.visualViewport;
    const inner = Number(window.innerHeight) || 0;
    const height = Number(viewport.height) || 0;
    const offset = Number(viewport.offsetTop) || 0;
    return Math.max(0, Math.round(inner - height - offset));
  }

  function readMetaEnv() {
    let model = "";
    if (typeof state !== "undefined" && state && state.live && typeof state.live.model === "string") {
      model = state.live.model;
    }
    return {
      live: typeof liveSelected === "function" && Boolean(liveSelected()),
      model: model,
    };
  }

  function scenarioChipTitle(id, rows) {
    if (!Array.isArray(rows)) return "";
    for (const row of rows) {
      if (!row || (row.scenario !== id && row.id !== id)) continue;
      const title = typeof row.title === "string" ? row.title.trim() : "";
      if (title) return title;
    }
    return "";
  }

  function suggestChips(rows) {
    const chips = [];
    for (const id of CHIP_IDS) {
      const title = scenarioChipTitle(id, rows);
      if (!title) continue;
      chips.push({ id: id, title: title });
    }
    return chips;
  }

  function emptyStateLines(rows) {
    const chips = suggestChips(rows);
    const lines = ["welcome:무엇을 할까요?"];
    if (chips.length === 0) lines.push("guide:선택할 수 있는 시나리오가 없습니다.");
    for (const chip of chips) lines.push("chip:" + chip.id + ":" + chip.title);
    return lines.join("\n");
  }

  function filterConversationRows(rows, query) {
    const source = Array.isArray(rows) ? rows : [];
    const needle = String(query || "").trim().toLowerCase();
    if (!needle) return source.slice();
    return source.filter(function (row) {
      return String(row && row.title || "").toLowerCase().includes(needle);
    });
  }

  function conversationLines(rows, currentId, query) {
    const filtered = filterConversationRows(rows, query);
    const lines = [];
    let group = null;
    for (const row of filtered) {
      const rowGroup = row.group === "workflow" ? "workflow" : row.example ? "example" : "official";
      if (rowGroup !== group) {
        group = rowGroup;
        const title = { workflow: "재생 워크플로", official: "공식 시나리오", example: "내 대화" }[group];
        lines.push("group:" + title);
      }
      const current = row.id === currentId ? ":current" : "";
      lines.push("row:" + row.id + ":" + row.title + current);
    }
    return lines.join("\n");
  }

  function baseCommands(env) {
    const plaza = Boolean(env && env.plaza);
    const audit = Boolean(env && env.audit);
    const exportReady = Boolean(env && env.exportReady);
    return [
      { id: "scenario", command: "/시나리오", label: "/시나리오", detail: "시나리오를 연다", disabled: false, run: "submenu" },
      { id: "assistant", command: "/비서", label: "/비서", detail: "연결된 비서를 바꾼다", disabled: !(env && env.assistants && env.assistants.length), run: "submenu" },
      { id: "plaza", command: "/광장", label: "/광장", detail: plaza ? "광장 탭을 연다" : "사용할 수 없음", disabled: !plaza, run: "plaza" },
      { id: "audit", command: "/감사", label: "/감사", detail: audit ? "감사 탭을 연다" : "사용할 수 없음", disabled: !audit, run: "audit" },
      { id: "export", command: "/내보내기", label: "/내보내기", detail: exportReady ? "대화를 내보낸다" : "사용할 수 없음", disabled: !exportReady, run: "export" },
    ];
  }

  function scenarioItems(rows, filter) {
    const needle = String(filter || "").trim().toLowerCase();
    const items = [];
    for (const id of SCENARIO_IDS) {
      const title = scenarioChipTitle(id, rows);
      const label = title || id;
      if (needle && (id + " " + label).toLowerCase().indexOf(needle) === -1) continue;
      items.push({
        id: "scenario-" + id,
        command: "/시나리오",
        label: label,
        detail: title ? id : "사용할 수 없음",
        disabled: !title,
        run: "scenario",
        scenarioId: id,
      });
    }
    return items;
  }

  function assistantItems(assistants, filter) {
    const needle = String(filter || "").trim().toLowerCase();
    const items = [];
    for (const row of assistants || []) {
      if (!row || !row.id) continue;
      const role = typeof row.role === "string" ? row.role : "";
      const blob = (row.id + " " + role).toLowerCase();
      if (needle && blob.indexOf(needle) === -1) continue;
      items.push({
        id: "assistant-" + row.id,
        command: "/비서",
        label: row.id,
        detail: role,
        disabled: false,
        run: "assistant",
        assistantId: row.id,
      });
    }
    return items;
  }

  function paletteItems(text, env) {
    const value = String(text || "");
    if (value.charAt(0) !== "/") return [];
    const safe = env || {};
    const body = value.slice(1);
    if (body === "시나리오" || body.indexOf("시나리오 ") === 0) {
      return scenarioItems(safe.scenarios, body.slice("시나리오".length));
    }
    if (body === "비서" || body.indexOf("비서 ") === 0) {
      return assistantItems(safe.assistants, body.slice("비서".length));
    }
    return baseCommands(safe).filter(function (item) {
      return item.command.slice(1).indexOf(body) === 0;
    });
  }

  function draftNode() {
    return document.getElementById("draft");
  }

  function composerNode() {
    return document.getElementById("composer");
  }

  function rememberHomes() {
    if (homes) return homes;
    const composer = composerNode();
    if (!composer || !composer.parentNode) return null;
    homes = {
      error: document.getElementById("chat-error"),
      demo: document.getElementById("demo-error"),
      composer: composer,
      parent: composer.parentNode,
      next: composer.nextSibling,
    };
    return homes;
  }

  function restoreHome() {
    const spot = rememberHomes();
    if (!spot || !spot.parent) return;
    const nodes = [spot.error, spot.demo, spot.composer].filter(Boolean);
    for (const node of nodes) spot.parent.insertBefore(node, spot.next);
  }

  function syncEmpty() {
    const thread = document.querySelector(".thread");
    const empty = document.querySelector("#messages [data-empty-state]");
    const slot = empty && empty.querySelector("[data-composer-slot]");
    const spot = rememberHomes();
    if (empty && slot && spot) {
      const nodes = [spot.error, spot.demo, spot.composer].filter(Boolean);
      for (const node of nodes) slot.append(node);
      if (thread && thread.classList) thread.classList.add("is-empty");
      return;
    }
    restoreHome();
    if (thread && thread.classList) thread.classList.remove("is-empty");
  }

  function syncNotice() {
    const composer = composerNode();
    if (!composer) return;
    let note = composer.querySelector(".composer-notice");
    if (!note) {
      note = document.createElement("p");
      note.className = "composer-notice";
      note.setAttribute("role", "note");
      composer.append(note);
    }
    const live = typeof liveSelected === "function" && liveSelected();
    note.textContent = noticeFor(Boolean(live));
    applyChrome(ensureMeta(composer), readMetaEnv());
    syncComposerOffset();
  }

  function syncComposerOffset() {
    const composer = composerNode();
    if (!composer || typeof matchMedia !== "function" || typeof document.querySelector !== "function") return;
    const thread = document.querySelector(".thread");
    if (!thread || !thread.style || !composer.style) return;
    const narrow = Boolean(matchMedia("(max-width: 860px)").matches);
    const inset = composerInset(narrow, narrow ? keyboardInsetPx() : 0, composer.offsetHeight || 0);
    thread.style.paddingBottom = inset.paddingBottom;
    composer.style.bottom = inset.bottom;
  }

  function ensureMeta(composer) {
    let meta = composer.querySelector(".composer-meta");
    if (meta) return meta;
    meta = document.createElement("div");
    meta.className = "composer-meta";
    const mode = document.createElement("span");
    mode.className = "composer-chip";
    mode.setAttribute("data-chip", "mode");
    const model = document.createElement("span");
    model.className = "composer-chip";
    model.setAttribute("data-chip", "model");
    const liveNote = document.createElement("p");
    liveNote.className = "composer-live-note";
    liveNote.id = "composer-live-note";
    liveNote.textContent = LIVE_NOTE;
    meta.append(mode, model, liveNote);
    const notice = composer.querySelector(".composer-notice");
    if (notice) composer.insertBefore(meta, notice);
    else composer.append(meta);
    return meta;
  }

  function applyChrome(meta, env) {
    const chrome = composerChrome(env || {});
    meta.setAttribute("data-live", chrome.dataLive);
    const mode = meta.querySelector('[data-chip="mode"]');
    const model = meta.querySelector('[data-chip="model"]');
    if (mode) mode.textContent = chrome.modeChip;
    if (model) model.textContent = chrome.modelChip;
  }

  function syncSend() {
    const draft = draftNode();
    const button = document.querySelector("#composer button");
    if (!draft || !button) return;
    button.disabled = !sendEnabled(draft.value);
  }

  function fitDraft(draft) {
    if (!draft || typeof getComputedStyle !== "function") return;
    const style = getComputedStyle(draft);
    const line = parseFloat(style.lineHeight);
    const breaks = String(draft.value || "").split("\n").length;
    if (!Number.isFinite(line) || line <= 0) {
      draft.rows = draftRowCount(0, breaks);
      syncComposerOffset();
      return;
    }
    draft.rows = 1;
    const pad = (parseFloat(style.paddingTop) || 0) + (parseFloat(style.paddingBottom) || 0);
    const measured = Math.ceil((draft.scrollHeight - pad) / line);
    draft.rows = draftRowCount(measured || breaks || 1, breaks);
    syncComposerOffset();
  }

  function findTab(name) {
    const tabs = document.querySelectorAll('[role="tab"]');
    for (const tab of tabs) {
      if (tab.textContent.trim() === name) return tab;
    }
    return null;
  }

  function exportControl() {
    const known = document.getElementById("export-transcript");
    if (known) return known;
    const nodes = document.querySelectorAll("button, a");
    for (const node of nodes) {
      if (node.textContent.trim() === "내보내기") return node;
    }
    return null;
  }

  function readEnv() {
    const scenarios = (typeof state !== "undefined" && state.conversations) || [];
    const assistants = [];
    const inputs = document.querySelectorAll("#assistant-list input");
    if (inputs.length) {
      inputs.forEach(function (input) {
        const li = input.closest ? input.closest("li") : null;
        const role = li && li.querySelector(".role");
        assistants.push({ id: input.value, role: role ? role.textContent : "" });
      });
    } else if (typeof state !== "undefined" && Array.isArray(state.assistantRows)) {
      for (const row of state.assistantRows) assistants.push(row);
    }
    return {
      scenarios: scenarios,
      assistants: assistants,
      plaza: Boolean(findTab("광장")),
      audit: Boolean(findTab("감사")),
      exportReady: Boolean(exportControl()),
    };
  }

  function hidePalette() {
    const box = document.getElementById("command-palette");
    const draft = draftNode();
    if (box) box.hidden = true;
    if (draft) {
      draft.removeAttribute("aria-activedescendant");
      draft.setAttribute("aria-expanded", "false");
    }
  }

  function paletteOpen() {
    const box = document.getElementById("command-palette");
    return Boolean(box && !box.hidden && paletteState.items.length);
  }

  function renderPalette() {
    const draft = draftNode();
    const list = document.getElementById("command-list");
    const box = document.getElementById("command-palette");
    if (!draft || !list || !box) return;
    if (paletteState.dismissed || draft.value.charAt(0) !== "/") {
      paletteState.items = [];
      hidePalette();
      list.replaceChildren();
      return;
    }
    const items = paletteItems(draft.value, readEnv());
    paletteState.items = items;
    if (!items.length) {
      hidePalette();
      list.replaceChildren();
      return;
    }
    if (paletteState.index >= items.length) paletteState.index = 0;
    if (paletteState.index < 0) paletteState.index = 0;
    box.hidden = false;
    draft.setAttribute("aria-expanded", "true");
    draft.setAttribute("aria-controls", "command-list");
    list.className = "command-list";
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", "명령");
    list.replaceChildren();
    items.forEach(function (item, index) {
      const option = document.createElement("div");
      option.className = "command-option" + (index === paletteState.index ? " is-active" : "");
      option.id = "command-option-" + index;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", index === paletteState.index ? "true" : "false");
      if (item.disabled) option.setAttribute("aria-disabled", "true");
      if (index === paletteState.index) {
        const mark = document.createElement("span");
        mark.className = "command-mark";
        mark.setAttribute("aria-hidden", "true");
        mark.textContent = "›";
        option.append(mark);
      }
      const name = document.createElement("span");
      name.className = "command-name";
      name.textContent = item.label;
      const detail = document.createElement("span");
      detail.className = "command-detail";
      detail.textContent = item.detail;
      option.append(name, detail);
      option.addEventListener("click", function () {
        paletteState.index = index;
        runActive();
      });
      list.append(option);
    });
    const activeId = "command-option-" + paletteState.index;
    list.setAttribute("aria-activedescendant", activeId);
    draft.setAttribute("aria-activedescendant", activeId);
  }

  function cssEscape(value) {
    if (globalThis.CSS && typeof CSS.escape === "function") return CSS.escape(value);
    return String(value).replace(/["\\]/g, "\\$&");
  }

  function clearDraft() {
    const draft = draftNode();
    if (!draft) return;
    draft.value = "";
    paletteState.dismissed = false;
    paletteState.index = 0;
    syncSend();
    fitDraft(draft);
    renderPalette();
  }

  function runActive() {
    const item = paletteState.items[paletteState.index];
    if (!item || item.disabled) return;
    if (item.run === "submenu") {
      const draft = draftNode();
      draft.value = item.command + " ";
      paletteState.dismissed = false;
      paletteState.index = 0;
      syncSend();
      fitDraft(draft);
      renderPalette();
      return;
    }
    if (item.run === "scenario" && typeof openScenario === "function") {
      openScenario(item.scenarioId);
    } else if (item.run === "assistant") {
      const input = document.querySelector('#assistant-list input[value="' + cssEscape(item.assistantId) + '"]');
      if (input) {
        input.checked = true;
        input.dispatchEvent(new Event("change", { bubbles: true }));
      }
    } else if (item.run === "plaza" || item.run === "audit") {
      const tab = findTab(item.run === "plaza" ? "광장" : "감사");
      if (tab) tab.click();
    } else if (item.run === "export") {
      const node = exportControl();
      if (node) node.click();
    }
    clearDraft();
  }

  function requestSend() {
    const draft = draftNode();
    const composer = composerNode();
    if (!draft || !sendEnabled(draft.value)) return;
    if (composer && composer.tagName === "FORM" && typeof composer.requestSubmit === "function") {
      const button = composer.querySelector("button");
      if (button) button.disabled = false;
      composer.requestSubmit();
      return;
    }
    if (typeof sendDraft === "function") sendDraft({ preventDefault: function () {} });
  }

  function onKey(event) {
    const action = composerKeyAction(event, { paletteOpen: paletteOpen() });
    if (action === "ignore") {
      event.stopImmediatePropagation();
      return;
    }
    if (action === "newline") return;
    if (action === "none") return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (action === "close-palette") {
      paletteState.dismissed = true;
      hidePalette();
      return;
    }
    if (action === "palette-next" || action === "palette-prev") {
      const delta = action === "palette-next" ? 1 : -1;
      const next = paletteState.index + delta;
      if (next >= 0 && next < paletteState.items.length) paletteState.index = next;
      renderPalette();
      return;
    }
    if (action === "palette-run") {
      if (!event.repeat) runActive();
      return;
    }
    if (action === "send" && !event.repeat) requestSend();
  }

  function onInput() {
    const draft = draftNode();
    paletteState.dismissed = false;
    paletteState.index = 0;
    syncSend();
    fitDraft(draft);
    renderPalette();
  }

  function enhanceOnce() {
    if (enhanceOnce.done) return;
    const draft = draftNode();
    const composer = composerNode();
    if (!draft || !composer) return;
    enhanceOnce.done = true;
    rememberHomes();
    let field = composer.querySelector(".composer-field");
    const button = composer.querySelector("button");
    if (!field) {
      field = document.createElement("div");
      field.className = "composer-field";
      composer.insertBefore(field, draft);
      field.append(draft);
      if (button) field.append(button);
    }
    if (button) {
      button.classList.add("send-button");
      button.setAttribute("aria-label", "보내기");
      button.textContent = "↑";
    }
    let box = document.getElementById("command-palette");
    if (!box) {
      box = document.createElement("div");
      box.id = "command-palette";
      box.className = "command-palette";
      box.hidden = true;
      const list = document.createElement("div");
      list.id = "command-list";
      box.append(list);
      composer.insertBefore(box, composer.firstChild);
    }
    draft.setAttribute("aria-autocomplete", "list");
    draft.setAttribute("aria-expanded", "false");
    draft.setAttribute("enterkeyhint", "send");
    draft.addEventListener("keydown", onKey, true);
    draft.addEventListener("input", onInput);
    syncNotice();
    syncSend();
    fitDraft(draft);
    if (typeof matchMedia === "function") {
      const narrow = matchMedia("(max-width: 860px)");
      if (narrow.addEventListener) narrow.addEventListener("change", syncComposerOffset);
    }
    if (typeof window !== "undefined" && window.visualViewport && window.visualViewport.addEventListener) {
      window.visualViewport.addEventListener("resize", syncComposerOffset);
    }
    const messages = document.getElementById("messages");
    if (messages && !messages.__composerPatched) {
      const original = messages.replaceChildren.bind(messages);
      messages.replaceChildren = function () {
        restoreHome();
        return original.apply(messages, arguments);
      };
      messages.__composerPatched = true;
    }
    const assistants = document.getElementById("assistant-list");
    if (assistants) assistants.addEventListener("change", syncNotice);
  }

  function wrap(name) {
    const prev = globalThis[name];
    if (typeof prev !== "function" || prev.__hc) return;
    const wrapped = function () {
      const result = prev.apply(this, arguments);
      syncEmpty();
      syncNotice();
      return result;
    };
    wrapped.__hc = true;
    globalThis[name] = wrapped;
  }

  function wrapOnce() {
    if (wrapOnce.done || typeof renderThread !== "function") return;
    wrapOnce.done = true;
    wrap("renderThread");
    wrap("renderExampleMessages");
    wrap("renderEmptyState");
    wrap("refreshExampleMeta");
    syncEmpty();
    syncNotice();
  }

  function install() {
    if (typeof document === "undefined" || !document.getElementById) return;
    enhanceOnce();
    wrapOnce();
  }

  function afterSend() {
    const draft = draftNode();
    paletteState.dismissed = false;
    paletteState.index = 0;
    syncSend();
    if (draft) fitDraft(draft);
    renderPalette();
    syncEmpty();
  }

  return {
    composerKeyAction: composerKeyAction,
    sendEnabled: sendEnabled,
    noticeFor: noticeFor,
    draftRowCount: draftRowCount,
    composerChrome: composerChrome,
    composerInset: composerInset,
    scenarioChipTitle: scenarioChipTitle,
    suggestChips: suggestChips,
    emptyStateLines: emptyStateLines,
    filterConversationRows: filterConversationRows,
    conversationLines: conversationLines,
    paletteItems: paletteItems,
    install: install,
    syncEmpty: syncEmpty,
    syncNotice: syncNotice,
    afterSend: afterSend,
  };
});
