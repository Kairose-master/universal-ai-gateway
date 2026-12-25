/* 심사위원 안내 모드. 상태 JSON에서 다음에 누를 버튼 하나를 고르고 안내 띠와 강조만 그린다.
   안내는 버튼을 대신 누르지 않고 판정이나 서명을 만들지 않는다. 읽는 경로는 GET /plaza/api/state 하나다.
   끈 상태는 이 스크립트의 메모리 변수에만 둔다. */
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
  /* 설계 메모 H-5, H-6의 거부 단계 번호다(mesh/scenarios/m9_plaza.py STEPS에서 기대 판정이 deny인 단계).
     안내는 이 번호로 문구만 고르고, 판정 값은 화면의 감사 표에서 서버 응답을 읽게 한다. */
  const REJECT_STEPS = [15, 17, 18];
  const STATE_PATH = "/plaza/api/state";
  const SITUATIONS = ["attach-none", "attach-partial", "advance", "confirm", "reject", "done"];

  function letter(owner) {
    return owner.slice(6);
  }

  function attachTarget(owner) {
    return `button[data-action="attach"][data-owner="${owner}"]`;
  }

  function confirmTarget(owner) {
    return `button[data-action="confirm"][data-owner="${owner}"]`;
  }

  function attachedHash(record) {
    if (!record || typeof record !== "object") return false;
    return typeof record.attach_hash === "string" && /^[0-9a-f]{8}/.test(record.attach_hash);
  }

  function stepNumber(step) {
    return step && Number.isInteger(step.n) && step.n >= 0 && step.n <= 1000000000 ? step.n : null;
  }

  function action(step, target, message) {
    return { step: step, target: target, message: message };
  }

  function nextAction(state) {
    if (!state || typeof state !== "object" || !Array.isArray(state.steps) || !state.steps.length) {
      return action("loading", null, "상태를 불러오는 중이다.");
    }
    if (state.done === true) {
      return action("done", "#audit-title", "모든 단계가 끝났으므로 감사 영역에서 체인 검증과 decision·reason 칸을 확인한다.");
    }
    const attached = state.attached && typeof state.attached === "object" ? state.attached : {};
    const missing = OWNERS.filter((owner) => !attachedHash(attached[owner]));
    if (missing.length === OWNERS.length) {
      return action("attach-none", attachTarget(OWNERS[0]), "주인 A 열에서 어댑터를 고르고 꽂기를 누른다.");
    }
    if (missing.length) {
      const owner = missing[0];
      const count = OWNERS.length - missing.length;
      return action(
        "attach-partial",
        attachTarget(owner),
        `주인 ${letter(owner)} 열에서 어댑터를 고르고 꽂기를 누른다(꽂힘 ${count}/3).`,
      );
    }
    const steps = state.steps.filter((step) => step && typeof step === "object");
    const waiting = steps.find((step) => step.status === "waiting_confirm");
    if (waiting) {
      const n = stepNumber(waiting);
      const owner = OWNERS.includes(waiting.confirm_by) ? waiting.confirm_by : "";
      if (n === null || !owner) {
        return action("stuck", "#reset", "확인할 주인을 알 수 없으므로 처음부터를 눌러 다시 시작한다.");
      }
      if (REJECT_STEPS.includes(n)) {
        return action(
          "reject",
          confirmTarget(owner),
          `${n}번 단계는 거부를 보이는 단계이므로 주인 ${letter(owner)} 확인을 누르고 감사 표의 decision·reason 칸에서 서버 판정을 본다.`,
        );
      }
      return action("confirm", confirmTarget(owner), `${n}번 단계가 주인 ${letter(owner)}의 확인을 기다리므로 주인 ${letter(owner)} 확인을 누른다.`);
    }
    const ready = steps.find((step) => step.status === "ready");
    if (ready && stepNumber(ready) !== null) {
      const done = steps.filter((step) => step.status === "done").map(stepNumber).filter((n) => n !== null);
      const last = done.length ? Math.max.apply(null, done) : null;
      if (last !== null && REJECT_STEPS.includes(last)) {
        return action("reject", "#advance", `${last}번 단계의 서버 판정을 감사 표의 decision·reason 칸에서 본 뒤 실행을 누른다.`);
      }
      if (last === null) {
        return action("advance", "#advance", "세 주인이 모두 꽂혔으므로 실행을 누른다.");
      }
      return action("advance", "#advance", `${stepNumber(ready)}번 단계부터 이어 가도록 실행을 누른다.`);
    }
    return action("stuck", "#reset", "진행할 단계가 없으므로 처음부터를 눌러 다시 시작한다.");
  }

  function intersects(a, b) {
    if (!a || !b) return false;
    return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  }

  function inside(next, bounds) {
    if (!bounds || typeof bounds.w !== "number") return true;
    return next.x >= bounds.x && next.y >= bounds.y && next.x + next.w <= bounds.x + bounds.w && next.y + next.h <= bounds.y + bounds.h;
  }

  /* 칩을 기준 상자 밖에 둔다. 순서는 왼쪽, 위, 아래, 오른쪽, 보이는 영역의 오른쪽 끝이다. */
  function placeChip(anchor, chip, obstacles, bounds) {
    const width = chip && typeof chip.w === "number" && chip.w > 0 ? chip.w : 48;
    const height = chip && typeof chip.h === "number" && chip.h > 0 ? chip.h : 24;
    const gap = 8;
    const candidates = [
      { dx: -(width + gap), dy: 0 },
      { dx: 0, dy: -(height + gap) },
      { dx: 0, dy: anchor.h + gap },
      { dx: anchor.w + gap, dy: 0 },
    ];
    if (bounds && typeof bounds.w === "number" && typeof bounds.x === "number") {
      candidates.push({ dx: bounds.x + bounds.w - width - gap - anchor.x, dy: 0 });
    }
    const blocks = Array.isArray(obstacles) ? obstacles.filter((item) => item && typeof item.x === "number") : [];
    function fits(place) {
      const next = { x: anchor.x + place.dx, y: anchor.y + place.dy, w: width, h: height };
      return inside(next, bounds) && blocks.every((item) => !intersects(next, item));
    }
    for (let index = 0; index < candidates.length; index += 1) {
      if (fits(candidates[index])) return { dx: candidates[index].dx, dy: candidates[index].dy };
    }
    if (bounds && typeof bounds.w === "number") {
      for (let step = 1; step <= 16; step += 1) {
        const hop = step * (width + gap);
        const drop = step * (height + gap);
        const extra = [
          { dx: anchor.w + gap + hop, dy: 0 },
          { dx: -(width + gap + hop), dy: 0 },
          { dx: 0, dy: -(height + gap + drop) },
          { dx: 0, dy: anchor.h + gap + drop },
        ];
        for (let index = 0; index < extra.length; index += 1) {
          if (fits(extra[index])) return { dx: extra[index].dx, dy: extra[index].dy };
        }
      }
    }
    return { dx: candidates[0].dx, dy: candidates[0].dy };
  }

  function boxOf(node) {
    const rect = node.getBoundingClientRect();
    return { x: rect.x, y: rect.y, w: rect.width, h: rect.height };
  }

  function esc(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderBand(next, enabled) {
    const on = enabled !== false;
    const message = next && typeof next.message === "string" ? next.message : "";
    const step = next && typeof next.step === "string" ? next.step : "loading";
    const text = on ? message : "안내가 꺼져 있다.";
    return [
      `<aside id="guide" class="guide" data-guide-enabled="${on ? "true" : "false"}" data-guide-step="${esc(step)}" aria-label="심사 안내">`,
      `<p id="guide-message" class="guide-message" role="status"><span class="guide-badge">안내</span> <span class="guide-text">${esc(text)}</span></p>`,
      `<button type="button" id="guide-toggle" class="guide-toggle" aria-controls="guide-message">${on ? "안내 끄기" : "안내 켜기"}</button>`,
      `</aside>`,
    ].join("\n") + "\n";
  }

  function start() {
    const main = document.getElementById("harness");
    if (!main || !main.parentNode) return;
    const root = document.createElement("div");
    root.id = "guide-root";
    main.parentNode.insertBefore(root, main);
    let enabled = true;
    let current = nextAction(null);
    let ticket = 0;
    let painted = "";

    const CHIP = { w: 48, h: 24 };
    const CHIP_BLOCKS = [
      'button[data-action="confirm"][data-owner="owner-A"]',
      'button[data-action="confirm"][data-owner="owner-B"]',
      'button[data-action="confirm"][data-owner="owner-C"]',
      "#audit-title",
      ".confirm-summary",
      "#confirm-card-title",
      ".confirm-card .reason-ko",
      ".confirm-card .reason-code",
      "#confirm-other",
    ];

    function clearChip(node) {
      if (!node.style || !node.style.removeProperty) return;
      node.style.removeProperty("--guide-chip-x");
      node.style.removeProperty("--guide-chip-y");
    }

    function blocksFor(node) {
      const blocks = [boxOf(node)];
      if (typeof document === "undefined" || !document.querySelectorAll) return blocks;
      for (let index = 0; index < CHIP_BLOCKS.length; index += 1) {
        const found = document.querySelectorAll(CHIP_BLOCKS[index]);
        for (let item = 0; item < found.length; item += 1) {
          const other = found[item];
          if (!other || other === node || !other.getBoundingClientRect) continue;
          const box = boxOf(other);
          if (box.w > 0 && box.h > 0) blocks.push(box);
        }
      }
      return blocks;
    }

    function placeOn(node) {
      if (!node.getBoundingClientRect || !node.style || !node.style.setProperty) return;
      const anchor = boxOf(node);
      const place = placeChip(anchor, CHIP, blocksFor(node), {
        x: 0,
        y: anchor.y - 400,
        w: window.innerWidth,
        h: 800,
      });
      node.style.setProperty("--guide-chip-x", place.dx + "px");
      node.style.setProperty("--guide-chip-y", place.dy + "px");
    }

    /* 창 너비가 바뀌면 칩을 다시 놓아 보이는 영역 안에 둔다. */
    function followViewport() {
      const node = main.querySelector('[data-guide-next="true"]');
      if (node) placeOn(node);
    }

    function clearMarks() {
      for (const node of main.querySelectorAll("[data-guide-next]")) {
        node.removeAttribute("data-guide-next");
        if (node.getAttribute("aria-describedby") === "guide-message") node.removeAttribute("aria-describedby");
        clearChip(node);
      }
    }

    function mark() {
      clearMarks();
      if (!enabled || !current.target) return;
      const collapsed = current.step.startsWith("attach-")
        ? main.querySelector('#setup-toggle[aria-expanded="false"]')
        : null;
      const node = collapsed || main.querySelector(current.target);
      if (!node) return;
      node.setAttribute("data-guide-next", "true");
      if (!node.hasAttribute("aria-describedby")) node.setAttribute("aria-describedby", "guide-message");
      placeOn(node);
    }

    function paintBand(focusToggle) {
      const html = renderBand(current, enabled);
      /* 같은 안내를 다시 넣지 않아 화면 읽기 프로그램이 같은 문장을 되풀이하지 않게 한다. */
      if (html === painted && !focusToggle) return;
      painted = html;
      root.innerHTML = html;
      if (focusToggle) {
        const toggle = root.querySelector("#guide-toggle");
        if (toggle) toggle.focus();
      }
    }

    function refresh() {
      if (!enabled) return;
      ticket += 1;
      const mine = ticket;
      fetch(STATE_PATH, { method: "GET", headers: { Accept: "application/json" } })
        .then((response) => (response.ok ? response.json() : null))
        .then((state) => {
          if (mine !== ticket || !enabled || state === null) return;
          current = nextAction(state);
          paintBand(false);
          mark();
        })
        .catch(() => {});
    }

    root.addEventListener("click", (event) => {
      const button = event.target && event.target.closest ? event.target.closest("#guide-toggle") : null;
      if (!button) return;
      enabled = !enabled;
      paintBand(true);
      mark();
      if (enabled) refresh();
    });

    new MutationObserver((records) => {
      const repainted = records.some((record) => record.type === "childList" && record.target === main);
      const toggled = records.some((record) => record.type === "attributes" && record.target.id === "setup-toggle");
      if (repainted || toggled) mark();
      if (repainted) refresh();
    }).observe(main, { childList: true, subtree: true, attributeFilter: ["aria-expanded"] });

    if (typeof window !== "undefined" && window.addEventListener) {
      window.addEventListener("resize", followViewport);
    }

    paintBand(false);
    refresh();
  }

  return {
    OWNERS,
    REJECT_STEPS,
    SITUATIONS,
    STATE_PATH,
    nextAction,
    renderBand,
    placeChip,
    start,
  };
});
