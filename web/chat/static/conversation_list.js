function filterConversationRows(rows, query) {
  const source = Array.isArray(rows) ? rows : [];
  const needle = String(query || "").trim().toLowerCase();
  if (!needle) return source.slice();
  return source.filter((row) => String(row && row.title || "").toLowerCase().includes(needle));
}

function mountConvSearch(list) {
  const parent = list && list.parentNode;
  if (!parent || typeof parent.insertBefore !== "function" || !document.createElement) return "";
  let input = typeof parent.querySelector === "function" ? parent.querySelector("#conv-search") : null;
  if (!input) {
    const label = document.createElement("label");
    label.className = "sr";
    label.setAttribute("for", "conv-search");
    label.textContent = "대화 검색";
    input = document.createElement("input");
    input.type = "search";
    input.id = "conv-search";
    input.className = "conv-search";
    input.autocomplete = "off";
    input.setAttribute("aria-label", "대화 검색");
    input.placeholder = "대화 검색";
    input.addEventListener("input", () => {
      const current = state.exampleId || (state.screen && state.screen.id);
      renderConversations(state.conversations, current);
    });
    parent.insertBefore(label, list);
    parent.insertBefore(input, list);
  }
  return input.value || "";
}

function loadHarnessComposerAssets() {
  if (typeof document === "undefined" || !document.head || !document.body || typeof document.createElement !== "function") {
    return;
  }
  if (typeof document.querySelector === "function" && !document.querySelector('link[href="/static/harness-composer.css"]')) {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = "/static/harness-composer.css";
    document.head.appendChild(link);
  }
  if (typeof document.querySelector === "function" && !document.querySelector('script[src="/static/harness-composer.js"]')) {
    const script = document.createElement("script");
    script.src = "/static/harness-composer.js";
    script.async = false;
    document.body.appendChild(script);
  }
}

// badge(row)는 행에 붙일 배지 노드나 null을 돌려준다. exampleGroup은 새 대화 묶음 제목이다(기본 "예시").
function renderConversationList(list, rows, currentId, { openScenario, openExample, badge, exampleGroup }) {
  list.replaceChildren();
  if (!rows.length && list.parentNode?.querySelector?.("#conv-search")?.value.trim()) {
    const empty = document.createElement("li");
    empty.className = "conv-group";
    empty.textContent = "검색 결과가 없습니다.";
    list.append(empty);
  }
  let group = null;
  for (const row of rows) {
    const rowGroup = row.group === "workflow" ? "workflow" : row.example ? "example" : "official";
    if (rowGroup !== group) {
      group = rowGroup;
      const head = document.createElement("li");
      head.className = "conv-group";
      head.textContent = { workflow: "재생 워크플로", official: "공식 시나리오", example: exampleGroup || "예시" }[group];
      list.append(head);
    }
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    if (row.id === currentId) {
      button.setAttribute("aria-current", "true");
    }
    button.dataset.id = row.id;
    const title = document.createElement("span");
    title.className = "conv-title";
    title.textContent = row.title;
    button.append(title);
    const mark = row.example ? badge(row) : null;
    if (mark) {
      button.append(mark);
    }
    if (row.id === currentId) {
      const here = document.createElement("span");
      here.className = "conv-current";
      here.textContent = "현재";
      button.append(here);
    }
    button.addEventListener("click", () => {
      if (row.scenario) {
        openScenario(row.scenario);
      } else {
        openExample(row);
      }
    });
    li.append(button);
    list.append(li);
  }
}

loadHarnessComposerAssets();
