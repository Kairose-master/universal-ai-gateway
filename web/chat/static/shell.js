"use strict";

(() => {
  const narrow = matchMedia("(width < 800px)");
  const menu = document.getElementById("open-sidebar");
  const history = document.getElementById("conversation-history");
  const panel = document.getElementById("panel");
  const panelLink = document.getElementById("panel-plaza-link");
  const announcement = document.getElementById("plaza-unavailable");
  const connection = document.getElementById("shell-connection");
  const statusbar = document.getElementById("statusbar");
  const links = [document.getElementById("nav-plaza"), document.getElementById("nav-audit"), panelLink];
  const paths = links.map((link) => link.getAttribute("href"));

  els.theme.removeEventListener("click", toggleTheme);
  gatewayTheme.bind(els.theme);

  const sidebarKey = "kg-sidebar";

  function setRail(collapsed) {
    els.app.classList.toggle("sidebar-collapsed", collapsed);
    try {
      localStorage.setItem(sidebarKey, collapsed ? "collapsed" : "open");
    } catch {
      // 저장이 막혀도 현재 화면의 접힘은 유지한다.
    }
    if (narrow.matches) return;
    menu.setAttribute("aria-expanded", String(!collapsed));
    menu.setAttribute("aria-label", collapsed ? "사이드바 펼치기" : "사이드바 접기");
  }

  if (!narrow.matches) {
    try {
      if (localStorage.getItem(sidebarKey) === "collapsed") setRail(true);
    } catch {
      // 저장소를 읽지 못하면 펼친 상태로 연다.
    }
  }

  menu.addEventListener("click", (event) => {
    event.stopImmediatePropagation();
    if (narrow.matches) {
      setDrawer("sidebar", true);
    } else {
      setRail(!els.app.classList.contains("sidebar-collapsed"));
    }
  }, true);

  document.getElementById("toggle-panel").addEventListener("click", (event) => {
    event.stopImmediatePropagation();
    const collapsed = els.app.classList.toggle("panel-collapsed");
    event.currentTarget.setAttribute("aria-expanded", String(!collapsed));
    event.currentTarget.textContent = collapsed ? "세션 펼치기" : "세션 접기";
  }, true);

  function syncMenu() {
    if (narrow.matches) {
      menu.setAttribute("aria-label", "메뉴 열기");
    } else {
      setRail(els.app.classList.contains("sidebar-collapsed"));
    }
  }

  narrow.addEventListener("change", syncMenu);
  document.addEventListener("DOMContentLoaded", syncMenu);
  syncMenu();

  function focusSearch() {
    if (narrow.matches && !els.sidebar.classList.contains("open")) setDrawer("sidebar", true);
    setRail(false);
    mountConvSearch(els.convList);
    history.querySelector("#conv-search").focus();
  }

  document.getElementById("nav-chat").addEventListener("click", focusSearch);
  document.addEventListener("keydown", (event) => {
    if (event.isComposing || event.defaultPrevented || !shortcutHelp().hidden || panel.classList.contains("open")) return;
    if (event.altKey && !event.ctrlKey && !event.metaKey && event.code === "KeyK") {
      event.preventDefault();
      focusSearch();
      return;
    }
    if (event.altKey && !event.ctrlKey && !event.metaKey && event.code === "Backslash") {
      const target = event.target;
      if (target && (target.tagName === "TEXTAREA" || target.tagName === "INPUT")) return;
      event.preventDefault();
      if (narrow.matches) return;
      setRail(!els.app.classList.contains("sidebar-collapsed"));
    }
  });

  function setPlazaAvailability(available) {
    links.forEach((link, index) => {
      if (available) {
        link.setAttribute("href", paths[index]);
        link.removeAttribute("aria-disabled");
        link.removeAttribute("aria-describedby");
      } else {
        link.removeAttribute("href");
        link.setAttribute("aria-disabled", "true");
        link.setAttribute("aria-describedby", "plaza-unavailable");
      }
    });
  }

  setPlazaAvailability(false);
  async function checkPlaza() {
    let available = false;
    try {
      const options = { redirect: "error", signal: AbortSignal.timeout(5000) };
      const response = await fetch("/plaza/", options);
      const type = response.headers.get("content-type");
      if (response.ok && type?.includes("text/html")) {
        const data = await fetch("/plaza/api/state", options);
        available = data.ok && Array.isArray((await data.json()).steps);
      }
    } catch {
      // 같은 출처에 광장 응답이 없으면 링크를 비활성 상태로 표시한다.
    }
    setPlazaAvailability(available);
    announcement.hidden = available;
    panelLink.textContent = available ? "하네스 광장 열기" : "하네스 광장 사용 불가";
    connection.dataset.available = String(available);
    connection.lastElementChild.textContent = available ? "광장 연결됨" : "광장 연결 없음";
  }

  // 기존 세션 탭의 패널과 판정 렌더러를 유지하며 광장 진입을 링크로 제공한다.
  const { mount } = window.harnessPanel;
  window.harnessPanel.observePlaza = () => {};
  window.harnessPanel.mount = (root) => {
    const tabs = mount(root);
    const bar = root.querySelector(".harness-panel-tabs");
    const plaza = bar.querySelector("#harness-tab-plaza");
    plaza.hidden = true;
    const remaining = Array.from(bar.querySelectorAll('[role="tab"]:not([hidden])'));
    bar.addEventListener("keydown", (event) => {
      const selected = remaining.indexOf(event.target);
      if (selected < 0) return;
      const next = { ArrowLeft: 1 - selected, ArrowRight: 1 - selected, Home: 0, End: 1 }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      remaining[next].click();
      remaining[next].focus();
    }, true);
    const actions = document.createElement("div");
    actions.className = "panel-navigation";
    bar.before(actions);
    actions.append(bar, panelLink);
    return tabs;
  };

  const renderDetails = renderHarnessStatus;
  renderHarnessStatus = (target, detail) => {
    if (state.screen?.demo_mode === "replay") {
      renderDetails(target, { ...detail, example: null });
    } else {
      renderDetails(target, detail);
    }
  };

  function renderStatus(detail = {}) {
    const screen = state.screen;
    const mode = screen?.demo_mode === "replay" ? "재생"
      : detail.example === false ? "실제" : detail.example === true || screen ? "예시" : null;
    const verified = screen?.checks?.chains_ok;
    const root = detail.auditRoot?.replace(/^sha256:/, "");
    const chain = verified === true ? "✓ 정상" : verified === false ? "✕ 확인 필요" : null;
    const fields = [
      ["모드", mode],
      ["모델", mode === "실제" ? state.live.model : null],
      ["실행 ID", screen?.run_id ?? screen?.run?.id ?? screen?.id ?? state.exampleId],
      ["루트", root && /[^0]/.test(root) ? root.slice(0, 9) : null],
      ["체인 검증", chain],
    ];
    const nodes = fields.map(([label, value]) => {
      const node = document.createElement("span");
      node.className = "shell-status-field";
      node.textContent = label + " " + (value || "기록 없음");
      return node;
    });
    statusbar.prepend(...nodes);
  }

  renderStatus();
  document.addEventListener("gw:view", ({ detail }) => renderStatus(detail));
  checkPlaza();
})();
