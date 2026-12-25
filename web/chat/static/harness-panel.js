"use strict";

(function () {
  const tabs = [["status", "상태"], ["plaza", "광장"], ["audit", "감사"]];
  const replay = new URLSearchParams(window.location.search).get("scenario") === "M9";

  function mount(root) {
    const bar = document.createElement("div");
    bar.className = "harness-panel-tabs";
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "세션");
    const panels = {};
    const buttons = [];
    const pending = document.createElement("span");
    pending.className = "harness-panel-chip harness-panel-pending";
    let selected = 0;

    function activate(index) {
      selected = index;
      tabs.forEach(([key], i) => {
        const active = i === selected;
        buttons[i].setAttribute("aria-selected", String(active));
        buttons[i].tabIndex = active ? 0 : -1;
        panels[key].hidden = !active;
      });
    }

    tabs.forEach(([key, label], index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.id = `harness-tab-${key}`;
      button.textContent = label;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-controls", `harness-content-${key}`);
      button.addEventListener("click", () => activate(index));
      if (key === "status") button.append(pending);
      bar.append(button);
      buttons.push(button);

      const panel = document.createElement("div");
      panel.id = `harness-content-${key}`;
      panel.className = "harness-panel-content";
      panel.tabIndex = 0;
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", button.id);
      panels[key] = panel;
    });

    bar.addEventListener("keydown", (event) => {
      const next = {
        ArrowLeft: (selected + tabs.length - 1) % tabs.length,
        ArrowRight: (selected + 1) % tabs.length,
        Home: 0,
        End: tabs.length - 1,
      }[event.key];
      if (typeof next !== "number") return;
      event.preventDefault();
      activate(next);
      buttons[next].focus();
    });

    root.replaceChildren(bar, ...Object.values(panels));
    activate(selected);
    return {
      ...panels,
      setPending(count) {
        pending.hidden = count === 0;
        pending.textContent = count ? `대기 ${count}` : "";
      },
    };
  }

  function ownerIds(data) {
    if (!data) return [];
    return [...new Set([
      ...(data.owners || []),
      ...(data.nodes || []).map((node) => node.owner),
      ...Object.keys(data.taint || {}),
    ].filter((owner) => typeof owner === "string" && owner.length))];
  }

  async function read(path) {
    try {
      const response = await fetch(path);
      if (response.ok) return await response.json();
    } catch {
      return null;
    }
    return null;
  }

  function observePlaza(update) {
    let last;
    const recorded = replay ? read("/api/mesh/state") : Promise.resolve(null);
    async function apply(live) {
      const fixture = await recorded;
      const m9 = fixture?.run_id === "m9" ? fixture : null;
      const data = m9 || live;
      const owners = ownerIds(data);
      const cards = owners.length >= 3 ? owners.map((owner) => {
        const node = data.nodes?.find((item) => item.owner === owner);
        return {
          actor_id: owner,
          blp: node?.label,
          taint: data.taint?.[owner],
          adapter: node?.adapter ?? data.attached?.[owner]?.adapter,
          confirmation: node?.confirmation ??
            (data.steps?.some((step) => step.status === "waiting_confirm" && step.confirm_by === owner)
              ? "pending" : data.meetup?.signed_by?.includes(owner) ? "complete" : null),
        };
      }) : null;
      const plaza = { cards, chain: data?.checks?.chains_ok };
      const key = JSON.stringify(plaza);
      if (key !== last) {
        last = key;
        update(plaza);
      }
    }
    liveStateUi.onPlaza = apply;
    if (liveStateUi.lastFetched && !liveStateUi.inflight) apply(liveStateUi.last);
    ensureLiveStateLoop();
  }

  document.addEventListener("gw:view", () => {
    if (typeof paintLiveStateNotice === "function") paintLiveStateNotice();
  });

  window.harnessPanel = { mount, observePlaza };
})();
