"use strict";

const harnessAssistantRoles = new Map();

function harnessViewDetail() {
  const screen = state.screen;
  const messages = screen?.messages ?? state.drafts[state.exampleId] ?? [];
  const panel = screen?.end_panel ?? state.panels[state.exampleId]?.panel;
  const decisions = screen
    ? screen.trace?.records ?? (panel?.audit?.length === panel?.audit_count ? panel?.audit : null)
    : messages.flatMap((message) => message.gateway ?? []);
  const counts = { allow: null, pending: null, deny: null };
  for (const decision of Object.keys(counts)) {
    counts[decision] = decisions?.filter((row) => row.decision === decision).length ?? null;
  }
  const assistantId = state.assistantId ?? null;
  return {
    scenarioId: screen?.scenario ?? null,
    assistantId,
    assistantRole: harnessAssistantRoles.get(assistantId) ?? null,
    example: screen?.example ?? (state.exampleId ? !liveSelected() : null),
    counts,
    auditRoot: screen?.roots?.find((row) => row.key === "audit_root")?.value ?? panel?.audit_root ?? null,
    flowAuditRoot: screen?.roots?.find((row) => row.key === "flow_audit_root")?.value ?? null,
    maxTaint: panel?.max_taint ?? null,
    seed: screen?.seed ?? null,
    messageCount: messages.length,
  };
}

function renderHarnessStatus(target, detail) {
  function span(text, className) {
    const node = document.createElement("span");
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  const { assistantId, example, scenarioId, counts, auditRoot, maxTaint, seed } = detail;
  const assistant = [assistantId, example == null ? null : example ? "예시" : "실제"];
  const decisions = [["허용", counts?.allow], ["대기", counts?.pending], ["거부", counts?.deny]];
  const fields = [
    assistant.filter((value) => value != null).join(" · "),
    scenarioId,
    decisions.filter(([, value]) => value != null).map(([label, value]) => `${label} ${value}`).join(" · "),
    auditRoot == null ? null : `감사 체인 ${auditRoot.replace(/^sha256:/, "").slice(0, 8)}`,
    maxTaint == null ? null : `오염 최고 ${maxTaint}`,
    seed == null ? null : `seed ${seed}`,
  ];
  const children = [span("π", "statusbar-mark")];
  for (const value of fields) {
    if (value == null || value === "") continue;
    children.push(span("›", "statusbar-separator"), span(value));
  }
  target.replaceChildren(...children);
}

(() => {
  const statusbar = document.getElementById("statusbar");
  const assistant = document.getElementById("header-assistant");
  document.addEventListener("gw:view", ({ detail }) => {
    renderHarnessStatus(statusbar, detail);
    assistant.textContent = detail.assistantId ?? "";
    assistant.hidden = detail.assistantId == null;
  });

  const renderAssistantList = renderAssistants;
  renderAssistants = (rows) => {
    harnessAssistantRoles.clear();
    for (const row of rows) {
      harnessAssistantRoles.set(row.id, row.role);
    }
    renderAssistantList(rows);
  };

  function publishView() {
    document.dispatchEvent(new CustomEvent("gw:view", { detail: harnessViewDetail() }));
  }

  const renderMessages = renderExampleMessages;
  let exampleUpdateQueued = false;
  renderExampleMessages = () => {
    renderMessages();
    if (exampleUpdateQueued) return;
    exampleUpdateQueued = true;
    // 메시지를 그린 호출에서 패널도 갱신한 뒤 같은 화면의 값을 읽는다.
    queueMicrotask(() => {
      exampleUpdateQueued = false;
      if (state.exampleId) publishView();
    });
  };
  els.assistantList.addEventListener("change", publishView);

  const narrow = matchMedia("(max-width: 860px)");
  const sidebarToggle = document.getElementById("open-sidebar");
  function syncSidebar() {
    if (!narrow.matches) {
      sidebarToggle.setAttribute("aria-expanded", String(!els.app.classList.contains("sidebar-collapsed")));
    }
  }

  // 기존 토글은 좁은 화면에서 서랍을 연다. 넓은 화면에서는 레일의 열림 상태를 바꾼다.
  sidebarToggle.addEventListener("click", () => {
    if (narrow.matches) return;
    closeDrawers();
    els.app.classList.toggle("sidebar-collapsed");
    syncSidebar();
  });
  document.addEventListener("DOMContentLoaded", () => {
    narrow.addEventListener("change", syncSidebar);
    syncSidebar();
  });

  // 전송은 입력창의 기존 JSON 요청 경로를 쓴다.
  document.getElementById("send-draft").addEventListener("click", sendDraft);
  els.draft.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.stopImmediatePropagation();
    event.preventDefault();
    if (!event.repeat) sendDraft(event);
  });

  // 작은 화면에서도 키보드로 상태 표시줄을 좌우로 읽을 수 있다.
  statusbar.tabIndex = 0;
  if (statusbar.classList && statusbar.classList.add) statusbar.classList.add("is-terminal");
  if (typeof statusbar.setAttribute === "function") statusbar.setAttribute("aria-live", "polite");
})();
