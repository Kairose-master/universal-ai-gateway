function scenarioChipTitle(id, rows) {
  const api = globalThis.harnessComposer;
  if (api && typeof api.scenarioChipTitle === "function") return api.scenarioChipTitle(id, rows);
  if (!Array.isArray(rows)) return "";
  for (const row of rows) {
    if (!row || (row.scenario !== id && row.id !== id)) continue;
    const title = typeof row.title === "string" ? row.title.trim() : "";
    if (title) return title;
  }
  return "";
}

function markEmptyThread() {
  if (!document.querySelector) return;
  const thread = document.querySelector(".thread");
  if (thread && thread.classList) thread.classList.add("is-empty");
  if (globalThis.harnessComposer && typeof harnessComposer.syncEmpty === "function") {
    harnessComposer.syncEmpty();
  }
}

function renderEmptyState() {
  const content = document.querySelector("#empty-state").content.cloneNode(true);
  const section = content.querySelector("[data-empty-state]");
  const choices = content.querySelector("[data-empty-state-scenarios]");
  const guide = content.querySelector("[data-empty-state-guide]");
  const welcome = document.createElement("h2");
  welcome.className = "empty-welcome";
  welcome.textContent = "무엇을 할까요?";
  section.insertBefore(welcome, section.firstChild);
  const stock = section.querySelector("p:not([data-empty-state-guide])");
  if (stock) stock.hidden = true;
  const slot = document.createElement("div");
  slot.className = "empty-composer-slot";
  slot.setAttribute("data-composer-slot", "");
  section.insertBefore(slot, choices);
  if (guide) section.append(guide);
  choices.className = (choices.className ? choices.className + " " : "") + "suggest-chips";

  if (state.exampleId && liveSelected()) {
    renderTryChips(content, choices);
    els.messages.replaceChildren(content);
    markEmptyThread();
    return;
  }
  const chipIds = ["W1", "W2", "W3", "M1"];
  for (const scenario of chipIds) {
    const chipTitle = scenarioChipTitle(scenario, state.conversations);
    if (!chipTitle) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "suggest-chip";
    button.textContent = scenario;
    button.addEventListener("click", () => openScenario(scenario));
    button.textContent = chipTitle;
    choices.append(button);
  }
  if (!choices.children.length) {
    guide.textContent = "선택할 수 있는 시나리오가 없습니다.";
    guide.hidden = false;
  } else if (guide) {
    guide.hidden = true;
  }
  els.messages.replaceChildren(content);
  markEmptyThread();
}

// 라이브 새 대화의 시작 예시. 누르면 입력창만 채우고 보내지는 않는다.
function renderTryChips(content, choices) {
  content.querySelector("[data-empty-state-guide]").textContent = "이런 문장으로 시작해 보세요. 누르면 입력창에 채워져요.";
  choices.classList.add("try-chips");
  for (const line of TRY_LINES) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "try-chip";
    button.textContent = line;
    button.addEventListener("click", () => {
      els.draft.value = line;
      els.draft.focus();
    });
    choices.append(button);
  }
}
