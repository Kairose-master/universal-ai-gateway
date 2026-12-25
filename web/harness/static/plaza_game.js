(function () {
  "use strict";

  const patternId = "plaza-game-grid";
  const board = { x: 180, y: 102 };
  const freezeText = new URLSearchParams(location.search).get("freeze");
  const freeze = /^\d{1,6}$/.test(freezeText || "") ? Number(freezeText) : null;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const view = `
    <section class="pg-card" aria-label="광장 게임">
      <header class="pg-heading">
        <div><h2>광장</h2><span class="pg-progress"></span></div>
        <label class="pg-speed">연출 속도 <select>
          <option value="slow">느림</option>
          <option value="normal" selected>보통</option>
          <option value="fast">빠름</option>
        </select></label>
      </header>
      <svg class="pg-map" viewBox="0 0 360 405" aria-hidden="true">
        <defs><pattern id="${patternId}" width="18" height="18" patternUnits="userSpaceOnUse">
          <path class="pg-grid" d="M18 0H0V18" fill="none"/>
        </pattern></defs>
        <rect class="pg-ground" width="360" height="405"/>
        <rect width="360" height="405" fill="url(#${patternId})"/>
        <path class="pg-path" d="M180 0V405M0 252H360"/>
        <path class="pg-path-edge" d="M150 0V223H0M210 0V223H360M150 405V281H0M210 405V281H360"/>
        <rect class="pg-square" x="104" y="55" width="152" height="113" rx="14"/>
        <g class="pg-tree" transform="translate(51 89)"><path d="M-22 14V-7h8v-11h10v-9h12v9h10v11h8v21z"/><path class="pg-trunk" d="M0 14v13m-8 0H8"/></g>
        <g class="pg-tree" transform="translate(307 89)"><path d="M-22 14V-7h8v-11h10v-9h12v9h10v11h8v21z"/><path class="pg-trunk" d="M0 14v13m-8 0H8"/></g>
        <g class="pg-tree" transform="translate(49 347)"><path d="M-18 10V-7h7v-10h9v-8h10v8h9v10h5v17z"/><path class="pg-trunk" d="M0 10v12m-7 0H7"/></g>
        <g class="pg-tree" transform="translate(306 347)"><path d="M-18 10V-7h7v-10h9v-8h10v8h9v10h5v17z"/><path class="pg-trunk" d="M0 10v12m-7 0H7"/></g>
        <path class="pg-bench" d="M31 155h43v16H31zm6 16v8m31-8v8m218-24h43v16h-43zm6 16v8m31-8v8"/>
        <g transform="translate(180 111)">
          <path class="pg-board-legs" d="M-45 19v21M45 19v21"/>
          <rect class="pg-board" x="-60" y="-27" width="120" height="54" rx="8"/>
          <text class="pg-board-label" y="-4">공용 게시판</text>
          <text class="pg-count" y="16">0건</text>
        </g>
        <g class="pg-avatars"></g>
        <g class="pg-document" visibility="hidden"><path d="M-7-10H4l5 5v15H-7z"/><path d="M-3 1H5M-3 5H5"/></g>
      </svg>
      <div class="pg-detail" role="status">
        <div class="pg-status"><span class="pg-badge">ℹ</span><span class="pg-event">기록 없음</span></div>
        <div class="pg-live-proposal" hidden></div>
        <div class="pg-reason" hidden><span></span> <code></code></div>
        <div class="pg-waiting" hidden>⏳ 확인 대기 <span></span></div>
      </div>
    </section>`;
  const symbols = ["■", "▲", "◆"];
  const ears = ["M-16-35h8v8h-8zm24 0h8v8H8z", "M-17-28l9-13 6 13zm20 0 7-13 7 13z", "M-17-28v-8h34v8z"];

  let element;
  let timer;
  let lastInput;
  let publicRequest;
  let savedDecisions;
  let ui;
  let runId;
  let tick = 0;
  let count = 0;
  let last;
  let active;
  let seen = new Set();
  let queue = [];
  let waiting = [];
  let avatarOwners = "";
  let avatars = new Map();

  function avatar(index) {
    const node = document.createElementNS(ui.map.namespaceURI, "g");
    node.setAttribute("class", "pg-avatar pg-avatar-" + index);
    node.innerHTML = `
      <ellipse class="pg-shadow" cy="5" rx="18" ry="5"/>
      <path class="pg-pet" d="${ears[index]} M-19-26h4v-4h30v4h4v20h-4v4h-30v-4h-4z"/>
      <path class="pg-feet" d="M-14-5h8v9h-8zm20 0h8v9H6z"/>
      <path class="pg-eyes" d="M-10-23h4v6h-4zm16 0h4v6h-4z"/>
      <text class="pg-mark" y="-7">${symbols[index]}</text>
      <rect class="pg-nameplate" x="-36" y="12" width="72" height="25" rx="9"/>
      <text class="pg-name" y="30">주인 ${"ABC"[index]}</text>
      <text class="pg-icon" y="-48"></text>`;
    ui.actors.append(node);
    return node;
  }

  function readSpeed() {
    try {
      return localStorage.getItem("kg-game-speed");
    } catch {
      return null;
    }
  }

  function startTimer(speed) {
    clearInterval(timer);
    if (freeze !== null) return;
    timer = setInterval(() => {
      if (element.isConnected && ui.bubble) frame(tick++);
    }, window.PlazaGameLogic.tickInterval(speed));
  }

  function mount(target) {
    if (!target || target === element) return;
    clearInterval(timer);
    element = target;
    element.innerHTML = view;
    const get = selector => element.querySelector(selector);
    ui = {
      map: get(".pg-map"), actors: get(".pg-avatars"), document: get(".pg-document"),
      count: get(".pg-count"), badge: get(".pg-badge"), event: get(".pg-event"),
      liveProposal: get(".pg-live-proposal"), progress: get(".pg-progress"), speed: get(".pg-speed select"), reason: get(".pg-reason"), waiting: get(".pg-waiting"),
    };
    const speed = get(".pg-speed select");
    speed.value = readSpeed() || "normal";
    if (!speed.value) speed.value = "normal";
    speed.addEventListener("change", () => {
      try {
        localStorage.setItem("kg-game-speed", speed.value);
      } catch {
        // 저장소가 차단된 환경에서도 현재 재생 속도를 바꾼다.
      }
      if (window.PlazaGameLogic && window.HarnessReasons) startTimer(speed.value);
    });
    avatarOwners = "";
    if (window.PlazaGameLogic && window.HarnessReasons) {
      const previousEvent = last;
      update(lastInput || {});
      if (freeze === null && tick > 1) {
        last = undefined;
        status(previousEvent, previousEvent?.commands?.find(item => item.type === "bubble"));
        frame(tick - 1, false);
      }
      startTimer(speed.value);
    }
  }

  function reset() {
    tick = count = 0;
    last = active = null;
    seen = new Set();
    queue = [];
    waiting = [];
    runId = null;
    publicRequest = null;
    savedDecisions = null;
  }

  function syncReason(item, row) {
    let line = item.querySelector(".reason-line");
    if (row.decision !== "deny" || !row.reason) {
      if (line) line.remove();
      return;
    }
    if (!line) {
      line = document.createElement("span");
      line.className = "reason-line";
      const code = document.createElement("span");
      code.className = "reason-code";
      line.append(code);
      item.append(document.createTextNode(" "), line);
    }
    setText(line.querySelector(".reason-code"), row.reason);
    const koText = window.HarnessReasons && typeof window.HarnessReasons.text === "function"
      ? window.HarnessReasons.text(row.reason) : "";
    let ko = line.querySelector(".reason-ko");
    if (!koText) {
      if (ko) ko.remove();
      return;
    }
    if (!ko) {
      ko = document.createElement("span");
      ko.className = "reason-ko";
      line.append(document.createTextNode(" "), ko);
    }
    setText(ko, koText);
  }

  function applyRecordedBadges(decisions) {
    const logic = window.PlazaGameLogic;
    const root = document.getElementById("steps");
    if (!logic || !root || typeof logic.recordedBadges !== "function") return;
    for (const row of logic.recordedBadges(decisions)) {
      const item = root.querySelector('li[data-n="' + row.n + '"]');
      if (!item) continue;
      const badge = item.querySelector(".badge");
      if (!badge || badge.getAttribute("data-status") !== "done") continue;
      badge.setAttribute("data-mark", row.mark);
      setText(badge, row.text);
      syncReason(item, row);
    }
  }

  function setText(node, value) {
    if (node.textContent !== value) node.textContent = value;
  }

  function status(event, bubble) {
    if (event === last) return;
    last = event;
    const badge = event?.kind === "wait" ? ["wait", "⏳ 확인 대기"] :
      event?.verdict === "deny" ? ["deny", "✕ 거부"] :
      event?.verdict === "allow" ? ["ok", "✓ 허용"] : ["info", "ℹ"];
    ui.badge.dataset.status = badge[0];
    setText(ui.badge, badge[1]);
    setText(ui.event, bubble?.text || event?.summary || "기록 없음");
    ui.liveProposal.hidden = !event?.liveProposal;
    setText(ui.liveProposal, event?.liveProposal
      ? event.liveProposal.attempts + " · " + event.liveProposal.summary : "");
    ui.reason.hidden = !event?.reason || event.reason === "ok";
    const explanation = window.PlazaGameLogic.reasonText(event?.reason);
    setText(ui.reason.firstElementChild, explanation === event?.summary ? "" : explanation);
    setText(ui.reason.lastElementChild, ui.reason.hidden ? "" : event.reason);
    setText(ui.progress, event?.step == null ? "" : event.step + "단계");
  }

  function transform(node, x, y) {
    node.setAttribute("transform", "translate(" + x.toFixed(2) + " " + y.toFixed(2) + ")");
  }

  function mapBounds(node) {
    const svg = ui.map;
    if (!node || typeof svg.getScreenCTM !== "function") return null;
    const screen = svg.getScreenCTM();
    const local = node.getScreenCTM();
    if (!screen || !local) return null;
    const box = node.getBBox();
    const matrix = screen.inverse().multiply(local);
    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    for (const [px, py] of [
      [box.x, box.y], [box.x + box.width, box.y],
      [box.x, box.y + box.height], [box.x + box.width, box.y + box.height],
    ]) {
      const point = svg.createSVGPoint();
      point.x = px;
      point.y = py;
      const mapped = point.matrixTransform(matrix);
      minX = Math.min(minX, mapped.x);
      minY = Math.min(minY, mapped.y);
      maxX = Math.max(maxX, mapped.x);
      maxY = Math.max(maxY, mapped.y);
    }
    return { minX, minY, maxX, maxY };
  }

  function bubbleBlocked(x, y, obstacles) {
    const top = y - 23;
    const bottom = y + 30;
    const left = x - 118;
    const right = x + 118;
    if (top < 0 || bottom > 405 || left < 0 || right > 360) return true;
    return obstacles.some(item =>
      right > item.minX && left < item.maxX && bottom > item.minY && top < item.maxY);
  }

  function bubbleY(x, pos) {
    const obstacles = [];
    for (const node of avatars.values()) {
      const whole = mapBounds(node);
      const plate = mapBounds(node.querySelector(".pg-nameplate"));
      if (whole) obstacles.push(whole);
      if (plate) obstacles.push(plate);
    }
    const preferred = pos.y < 218 ? 44 : pos.y - 76;
    if (!obstacles.length || !bubbleBlocked(x, preferred, obstacles)) return preferred;
    if (!bubbleBlocked(x, 44, obstacles)) return 44;
    for (let y = 23; y <= 375; y += 1) {
      if (!bubbleBlocked(x, y, obstacles)) return y;
    }
    return preferred;
  }

  function showBubble(node, pos, text, proposal) {
    const first = node.querySelector("tspan");
    const second = first.nextElementSibling;
    const words = text.split(" ");
    const lines = [words.shift(), ""];
    for (const word of words) {
      if (lines[1] || (lines[0] + " " + word).length > 13) {
        lines[1] = [lines[1], word].filter(Boolean).join(" ");
      } else lines[0] += " " + word;
    }
    if (proposal) {
      lines[0] = proposal.attempts;
      lines[1] = proposal.summary;
    }
    const x = Math.max(122, Math.min(238, pos.x));
    // 기준점 바로 위가 이름표나 아바타와 겹치면 지도 위쪽 빈 칸에 둔다.
    transform(node, x, bubbleY(x, pos));
    node.querySelector("path").setAttribute("d", `M${pos.x - x - 7} 22h14l-7 8z`);
    first.setAttribute("y", lines[1] ? "-4" : "6");
    setText(first, lines[0]);
    setText(second, lines[1]);
    node.setAttribute("visibility", "visible");
  }

  function frame(now, advance = true) {
    const { positionAt } = window.PlazaGameLogic;
    const still = reducedMotion.matches;
    if (advance && !active && queue.length) active = { event: queue.shift(), start: now };
    const event = active?.event;
    const elapsed = active ? now - active.start : 0;
    const command = type => event?.commands.find(item => item.type === type);
    const walk = command("walk");
    const bubble = command("bubble");
    const fly = command("fly");
    const red = command("red");
    const approach = walk?.ticks || 0;
    const duration = approach + (bubble?.ticks || 0);
    const positions = new Map(Array.from(avatars.keys(), owner => [owner, positionAt(owner)]));
    if (walk && !still) {
      const leg = Math.max(0, Math.min(approach, elapsed, duration + approach - elapsed)) / 3;
      for (const { owner, points } of walk.paths) {
        if (!positions.has(owner)) continue;
        const index = Math.min(Math.floor(leg), points.length - 1);
        const first = points[index];
        const next = points[index + 1] || first;
        const fraction = leg % 1;
        positions.set(owner, {
          x: first.x + (next.x - first.x) * fraction,
          y: first.y + (next.y - first.y) * fraction,
        });
      }
    }
    const anchor = positions.get(event?.from) || positions.get(event?.to) || board;
    const currentWait = event?.kind !== "wait" || element.hasAttribute("data-plaza-demo") ||
      waiting.some(item => item.step === event.step && item.owner === event.from);
    const showing = event && currentWait && elapsed >= approach && elapsed < duration;
    const historicalWait = showing && event.kind === "wait" && element.hasAttribute("data-plaza-demo") ? event.from : null;
    for (const [owner, node] of avatars) {
      const pos = positions.get(owner);
      const denied = showing && red?.owner === owner;
      const shake = denied && !still && elapsed - approach < 6 ? (elapsed % 2 ? 3 : -3) : 0;
      transform(node, pos.x + shake, pos.y);
      const walking = walk?.paths.some(path => path.owner === owner) &&
        (elapsed < approach || elapsed >= duration);
      node.classList.toggle("pg-step", !still && walking && elapsed % 3 === 1);
      node.classList.toggle("pg-blink", !still && (now + owner.charCodeAt(6)) % 37 === 0);
      const pending = owner === historicalWait || waiting.some(item => item.owner === owner);
      const icon = node.querySelector(".pg-icon");
      icon.classList.toggle("pg-denied", Boolean(denied));
      setText(icon, [denied ? "✕" : "", pending ? "⏳" : ""].filter(Boolean).join(" "));
    }
    ui.bubble.setAttribute("visibility", "hidden");
    ui.document.setAttribute("visibility", "hidden");
    if (showing && bubble) showBubble(ui.bubble, anchor, bubble.text, event.liveProposal);
    if (showing && fly && !still && elapsed >= duration - fly.ticks) {
      const t = (elapsed - duration + fly.ticks) / fly.ticks;
      transform(ui.document, anchor.x * (1 - t) + board.x * t,
        anchor.y * (1 - t) + board.y * t - 56 * 4 * t * (1 - t));
      ui.document.setAttribute("visibility", "visible");
    }
    if (advance && event && elapsed === duration && fly) count++;
    setText(ui.count, count + "건");
    if (event && currentWait) status(event, bubble);
    if (advance && event && elapsed + 1 >= duration + Math.max(1, approach)) active = null;
    const waitingOwners = historicalWait ? [historicalWait] : waiting.map(item => item.owner);
    ui.waiting.hidden = !waitingOwners.length;
    setText(ui.waiting.lastElementChild, waitingOwners
      .map(owner => "주인 " + owner.slice(-1)).join(" · "));
  }

  async function loadPublicResults(state) {
    const key = JSON.stringify([state.run_id, state.next, state.done, waiting]);
    if (publicRequest?.key === key) return;
    const request = { key };
    publicRequest = request;
    try {
      const presentation = await fetch("/plaza/api/presentation");
      if (!presentation.ok) throw new Error();
      const projection = await presentation.json();
      const audit = await fetch("/plaza/api/audit");
      if (!audit.ok) throw new Error();
      const records = await audit.json();
      if (publicRequest !== request) return;
      savedDecisions = projection.decisions;
      applyRecordedBadges(savedDecisions);
      const current = lastInput;
      const steps = window.PlazaGameLogic.publicResults(current, projection, records);
      present({ state: current, steps, audit: { rows: steps.length ? records.rows : [] } });
    } catch {
      if (publicRequest === request) {
        publicRequest = null;
        present(lastInput);
      }
    }
  }

  function enqueue(input) {
    const logic = window.PlazaGameLogic;
    const events = logic.eventsFromState(input);
    for (const event of logic.scriptFor(events)) {
      if (seen.has(event.id)) continue;
      seen.add(event.id);
      queue.push(event);
    }
    return events;
  }

  function present(input) {
    const state = input.state || input;
    const finished = state.done === true && !active && seen.size === 0 && freeze === null &&
      element && !element.hasAttribute("data-plaza-demo");
    const events = enqueue(input);
    if (!active && !queue.length && !last) {
      last = undefined;
      status(events.find(event => event.kind === "wait") || null);
    }
    if (freeze !== null) {
      for (let i = 0; i < freeze && (queue.length || active); i++) frame(i);
      frame(freeze);
    } else if (finished) {
      // 끝난 실행의 첫 그리기는 마지막 프레임을 바로 둔다.
      let guard = 0;
      while ((queue.length || active) && guard < 100000) {
        frame(tick++);
        guard++;
      }
    } else if (tick === 0) frame(tick++);
  }

  function update(input) {
    if (!input || typeof input !== "object") return;
    const previous = lastInput?.state || lastInput;
    lastInput = input;
    const logic = window.PlazaGameLogic;
    if (!ui || !logic || !window.HarnessReasons) return;
    const state = input.state || input;
    const caption = document.getElementById("plaza-demo-caption");
    if (caption) setText(caption, logic.demoCaption(state));
    const key = state.run_id ?? "";
    const initial = state.steps?.length && state.next === state.steps[0].n &&
      !state.steps.some(step => step.status === "done" || step.status === "waiting_confirm");
    const rewind = initial && previous?.steps?.some(step => step.status === "done" || step.status === "waiting_confirm");
    const localProjection = location.pathname === "/plaza/" && input === state &&
      state.steps?.some(step => step.status === "done");
    if (runId !== key || rewind || (freeze !== null && !localProjection)) reset();
    runId = key;
    const owners = logic.ownersFromState(input);
    if (owners.join() !== avatarOwners) {
      avatarOwners = owners.join();
      ui.actors.replaceChildren();
      avatars = new Map(owners.map(owner => [owner, avatar("ABC".indexOf(owner.slice(-1)))]));
      ui.bubble = document.createElementNS(ui.map.namespaceURI, "g");
      ui.bubble.setAttribute("class", "pg-bubble");
      ui.bubble.innerHTML = '<path/><rect x="-118" y="-23" width="236" height="46" rx="12"/><text><tspan x="0"/><tspan x="0" y="16"/></text>';
      ui.actors.append(ui.bubble);
    }
    waiting = element.hasAttribute("data-plaza-demo") ? [] : logic.waitingFromState(input);
    if (!element.hasAttribute("data-plaza-demo")) {
      const stillWaiting = event => event.kind !== "wait" ||
        waiting.some(item => item.step === event.step && item.owner === event.from);
      queue = queue.filter(stillWaiting);
      if (active && !stillWaiting(active.event)) active = null;
      if (last && !stillWaiting(last)) status(null);
    }
    if (input !== state) publicRequest = null;
    applyRecordedBadges(savedDecisions);
    if (localProjection) {
      loadPublicResults(state);
    } else present(input);
  }

  function bootDemo() {
    const demo = document.querySelector("[data-plaza-demo]");
    if (!demo) return;
    mount(demo);
    update(JSON.parse(document.getElementById("plaza-demo-state").textContent));
  }

  window.PlazaGame = { mount, update };
  const scriptBase = document.currentScript.src;
  function loadLocal(name, ready) {
    const script = document.createElement("script");
    script.src = new URL(name, scriptBase).href;
    script.addEventListener("load", ready, { once: true });
    document.head.append(script);
  }

  function ready() {
    if (!window.HarnessReasons || !window.PlazaGameLogic) return;
    if (element) {
      update(lastInput || {});
      startTimer(ui.speed.value);
    }
    bootDemo();
  }

  if (!window.HarnessReasons) loadLocal("reasons.js", ready);
  if (!window.PlazaGameLogic) loadLocal("plaza_game_logic.js", ready);
  ready();
})();
