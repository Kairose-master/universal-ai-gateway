(function (root) {
  "use strict";

  const shortcuts = { " ": "toggle", ArrowLeft: "previous", ArrowRight: "next" };

  function isReplayCommit({ kind, op, to }) {
    return (to === "shared" && (kind === "declassify" || op === "shared.commit")) ||
      (kind === "write" && to === "gateway" && ["memory.write", "shared.write"].includes(op));
  }

  function replayState(events, requestedStep) {
    const step = Math.max(0, Math.min(events.length,
      Number.isNaN(requestedStep) || typeof requestedStep !== "number" ? 0 : Math.trunc(requestedStep)));
    const steps = events.slice(0, step);
    const sharedCommitCount = steps.filter((item) => item.decision === "allow" && isReplayCommit(item)).length;
    return { step, steps, taint: steps.at(-1)?.taint_after ?? {}, sharedCommitCount };
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function renderFrame(workspace, source, frame, live) {
    const { steps, taint } = frame;
    const map = root.memoryMap;
    const entries = live ? source.shared_entries.slice(0, steps.filter(({ decision, op }) =>
      decision === "allow" && ["shared.commit", "declassify", "declassify.commit"].includes(op)).length)
      : map.visibleEntries(source.shared_entries, steps, isReplayCommit);
    const view = map.layout({ ...source, steps, taint }, frame.step, "?view=trio");
    const timeline = map.layout(source, source.steps.length, "?view=trio").timeline;
    map.updateStatus(source, "재생");
    const owners = view.columns.filter(({ id }) => id !== "shared").map(({ id, nodes }) => {
      const panel = element("section", undefined, "trio-owners");
      for (const machine of id === "left" ? ["A"] : ["B", "C"]) {
        const ownedNodes = nodes.filter((node) => node.machine === machine);
        const events = timeline.filter((item) => item.machine === machine);
        if (!ownedNodes.length && !events.length) continue;
        const owner = element("section", undefined, "panel timeline");
        owner.append(element("h2", `주인 ${machine}`), ...ownedNodes.map(renderNode));
        owner.append(events.length ? map.eventList(view, events) : element("p", "기록 없음"));
        panel.append(owner);
      }
      return panel;
    });
    workspace.show(map.mapPanel(view, false, renderNode), map.sharedPanel(entries), ...owners);
    for (const list of workspace.detail.querySelectorAll(".timeline ol")) map.scrollCurrent(list);
  }

  function renderNode(node) {
    const card = element("div", undefined, "trio-node");
    if (node.active) card.setAttribute("aria-current", "true");
    const taint = node.taintChange?.join(" → ") || node.taint;
    card.append(element("strong", node.title), element("span", `${node.level} · 오염도 ${taint}`));
    return card;
  }

  async function start(params) {
    const controls = document.getElementById("mesh-replay");
    const output = controls.querySelector("output");
    const workspace = root.memoryMap.mapWorkspace(controls.querySelector(".columns"),
      controls.querySelector(".controls"));
    const buttons = Object.fromEntries(Array.from(controls.querySelectorAll("[data-action]"),
      (button) => [button.dataset.action, button]));
    const speedButtons = controls.querySelectorAll("[data-speed]");
    let speed = 1;
    const live = params.get("live") === "1";
    document.getElementById("app").hidden = true;
    controls.hidden = false;
    let source;
    let bound = false;
    async function pull() {
      controls.querySelector(".mesh-retry")?.remove();
      try {
        const response = await fetch(live ? "/api/live-state" : "/api/state");
        if (!response.ok) throw new Error();
        source = await response.json();
        if (!["steps", "nodes", "shared_entries"].every((key) => Array.isArray(source[key]))) {
          throw new Error();
        }
      } catch {
        output.textContent = "재생 기록을 불러오지 못했다.";
        const retry = element("button", "다시 시도", "mesh-retry");
        retry.type = "button";
        retry.addEventListener("click", () => {
          output.textContent = "재생 기록을 불러오는 중…";
          pull();
        });
        output.after(retry);
        return;
      }
      if (bound) return;
      bound = true;

    let step = 0;
    let timer = null;
    const total = source.steps.length;
    function updateControls() {
      buttons.play.disabled = timer !== null || step === total;
      buttons.pause.disabled = timer === null;
      buttons.previous.disabled = step === 0;
      buttons.next.disabled = step === total;
      buttons.restart.disabled = step === 0 && timer === null;
    }

    function pause() {
      root.clearTimeout(timer);
      timer = null;
      updateControls();
    }

    function show(requestedStep) {
      const frame = replayState(source.steps, requestedStep);
      step = frame.step;
      output.textContent = `단계 ${step}/${total}${step ? ` · ${frame.steps.at(-1).summary_ko}` : ""}`;
      renderFrame(workspace, source, frame, live);
      updateControls();
    }

    function play() {
      if (step === total || timer !== null) return;
      timer = root.setTimeout(() => {
        pause();
        show(step + 1);
        play();
      }, 1000 / speed);
      updateControls();
    }

    function seek(delta) {
      pause();
      show(step + delta);
    }

    const actions = {
      play, pause, previous: () => seek(-1), next: () => seek(1),
      restart: () => seek(-step), toggle: () => timer === null ? play() : pause(),
    };
    for (const [name, button] of Object.entries(buttons)) {
      button.addEventListener("click", actions[name]);
    }
    for (const button of speedButtons) {
      button.disabled = false;
      button.addEventListener("click", () => {
        speed = Number(button.dataset.speed);
        for (const option of speedButtons) option.setAttribute("aria-pressed", String(option === button));
        if (timer === null) return;
        pause();
        play();
      });
    }
    root.addEventListener("keydown", (event) => {
      if (event.target.closest?.("#mesh-sidebar, .mesh-filter")) return;
      if (!Object.hasOwn(shortcuts, event.key) || event.altKey || event.ctrlKey || event.metaKey) return;
      const action = shortcuts[event.key];
      if (action === "toggle" && event.target.closest?.("button, a, summary")) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (!event.repeat || action !== "toggle") actions[action]();
    }, true);
    show(0);
    }

    await pull();
  }

  if (typeof module === "object" && module.exports) {
    module.exports = { replayState, shortcuts };
  } else {
    const params = new URLSearchParams(root.location.search);
    if (params.get("view") === "trio" && params.get("replay") === "1") start(params);
  }
})(typeof window !== "undefined" ? window : globalThis);
