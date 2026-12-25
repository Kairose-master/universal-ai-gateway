(function (root) {
  "use strict";

  const decisions = new Map([
    ["allow", { color: "ok", icon: "✓", text: "허용" }],
    ["deny", { color: "deny", icon: "✕", text: "거부" }],
    ["pending", { color: "pending", icon: "⏳", text: "확인 대기" }],
  ]);
  const reasons = new Map([
    ["no_write_down", "더 낮은 등급에는 쓸 수 없어 거부"],
    ["waiting_confirm", "주인 확인을 기다림"],
    ["missing_owner_signature", "주인 서명이 없어 거부"],
    ["not_your_confirmation", "다른 주인의 확인 차례라 거부"],
    ["not_owner", "주인이 아니라 거부"],
    ["reserved_key", "규칙이 만드는 키라 직접 쓸 수 없어요"],
    ["meetup_multisign_only", "모임 키에 쓰려면 관련 주인 모두의 서명이 필요해요"],
    ["version_conflict", "요청한 버전과 현재 버전이 달라요"],
    ["unknown_slot", "규칙에 없는 슬롯이에요"],
    ["bad_request", "요청 값이 유효하지 않아요"],
    ["args_not_in_plan", "요청 인자가 계획의 허용 범위를 벗어났어요"],
    ["body_mismatch", "발신 본문이 공용 문구와 달라요"],
    ["other_owner", "다른 주인의 항목이에요"],
    ["no_token", "토큰이 없어 거부했어요"],
    ["pending_owner_approval", "주인 승인을 기다려요"],
    ["replay", "같은 요청을 다시 받아 거부했어요"],
    ["not_gateway", "공용 메모리는 게이트웨이를 거친 쓰기만 받아요"],
    ["ok", "허용"],
  ]);
  const names = new Map([
    ["private-A", "개인 A"], ["gateway", "게이트웨이"], ["shared", "공용"],
    ["private-B", "개인 B"], ["assistant-A", "비서 A"], ["assistant-B", "비서 B"],
    ["owner-A", "주인 A"], ["owner-B", "주인 B"], ["owner-C", "주인 C"],
    ["anonymous", "토큰 없는 요청"],
  ]);
  const trioNames = new Map([
    ["private-C", "개인 C"], ["assistant-C", "비서 C"],
  ]);
  const positions = new Map([
    ["private-A", 130], ["gateway", 390], ["shared", 650], ["private-B", 910],
    ["assistant-A", 130], ["assistant-B", 910], ["anonymous", 910],
  ]);
  const kinds = { read: "읽기", write: "쓰기", declassify: "기밀 해제", commit: "커밋", revoke: "철회" };
  const eventTypes = new Map([
    ["read", ["↗", "읽기"]],
    ["write", ["✎", "쓰기"]],
    ["declassify", ["◇", "기밀 해제"]],
    ["commit", ["▣", "커밋"]],
  ]);
  const nodeTop = 238;

  function canLayout(state, params) {
    return Array.isArray(state?.steps) && (state.steps.length > 0 ||
      params.get("view") === "trio");
  }

  function hashPrefix(value, length = 12) {
    const hash = typeof value === "string" ? value.replace(/^sha256:/, "") : "";
    return hash && !/^0+$/.test(hash) ? hash.slice(0, length) : "";
  }

  function visibleEntries(entries, visited, isCommit) {
    const active = [];
    let next = 0;
    for (const item of visited) {
      if (item.decision !== "allow") continue;
      if (item.op === "shared.revoke") {
        // 이전 기록의 키 없는 철회는 공용 항목이 하나일 때 대상을 확정할 수 있다.
        const index = item.key ? active.findIndex((entry) => entry.key === item.key)
          : active.length === 1 ? 0 : -1;
        if (index >= 0) active.splice(index, 1);
      } else if (isCommit(item) && next < entries.length) {
        active.push(entries[next++]);
      }
    }
    return active;
  }

  function stepReason(item) {
    const reason = reasons.get(item.reason_code) || "사유 확인 필요";
    return item.op === "shared.revoke" && item.reason_code === "not_owner"
      ? `${reason} · 항목의 주인만 철회할 수 있다.` : reason;
  }

  function layout(state, step, search = "") {
    const params = new URLSearchParams(search);
    const mode = params.get("view");
    const stale = new Map((mode === "trio" || params.get("live") === "1") && Array.isArray(state.stale_nodes)
      ? state.stale_nodes.map(({ node, failures }) => [node, failures]) : []);
    const split = mode === "split";
    const trio = mode === "trio";
    const total = state.steps.length;
    const number = Math.min(total, Math.max(1, Number.isInteger(step) ? step : 1));
    const timeline = state.steps.map((item) => {
      const verdict = decisions.get(item.decision) ||
        { color: "unknown", icon: "?", text: "판정 확인 필요" };
      return { ...item, ...verdict, status: `${verdict.icon} ${verdict.text}` };
    });
    const current = timeline[number - 1];
    const taint = current?.taint_after || state.taint;
    const visited = timeline.slice(0, number);
    // Shared entries are listed in commit order.
    const isCommit = (item) => (item.kind === "write" && ["gateway", "shared"].includes(item.to)) ||
      (item.kind === "declassify" && item.to === "shared");
    const commits = visited.filter((item) => item.decision === "allow" && isCommit(item));
    const entries = params.get("live") === "1"
      ? state.shared_entries.slice(0, commits.length) : visibleEntries(state.shared_entries, visited, isCommit);
    const proposal = entries.find((entry) => entry.key === "meeting-proposal");
    const replyIndex = entries.some((entry) => entry.key === "reply-tue-1500")
      ? state.shared_entries.findIndex((entry) => entry.key === "reply-tue-1500") : -1;
    const replyCommit = commits[replyIndex];
    const readAfterReply = replyCommit && visited.some((item) =>
      item.step > replyCommit.step && item.op === "shared.read" && item.decision === "allow");
    const meeting = state.checks.meeting_confirmed === true && proposal && readAfterReply
      ? `✓ 회의 성사: ${proposal.text.replace(/^회의 제안:\s*/, "")}` : null;
    const previousTaint = timeline[number - 2]?.taint_after;
    const nodes = state.nodes.map((node) => {
      const owners = node.kind === "gateway" ? Object.keys(taint).sort() : [node.owner];
      const before = previousTaint?.[node.owner]?.conf;
      const after = taint[node.owner]?.conf;
      const known = node.audit_known !== false && typeof node.audit_root === "string";
      return {
        id: node.id,
        ...(stale.has(node.id) && { failures: stale.get(node.id) }),
        perspective: split && node.kind === "private" ? node.machine : null,
        taintChange: before && after && before !== after
          ? [before.split("_")[0], after.split("_")[0]] : null,
        x: positions.get(node.id),
        title: names.get(node.id) || (trio && trioNames.get(node.id)) || node.id,
        level: node.label ? node.label.split("_")[0] : "출입구",
        taint: owners.filter((owner) => taint[owner]).map((owner) =>
          `${owner.replace("owner-", "")} ${taint[owner].conf.split("_")[0]}`).join(" · ") || "없음",
        audit: known ? `감사 ${node.records}건` : "감사 확인 불가",
        root: (known && hashPrefix(node.audit_root)) || "기록 없음",
      };
    });
    const nodeIds = new Set(nodes.map((node) => node.id));
    const arrows = visited.map((item) => {
      if (trio) {
        const route = [item.from, item.to];
        if (item.kind === "declassify" && nodeIds.has(item.from) && item.to === "shared") {
          route.splice(1, 0, "gateway");
        }
        return { step: item.step, kind: item.kind, color: item.color, status: item.status,
          route: route.map((id) => names.get(id) || trioNames.get(id) || id).join(" → ") };
      }
      const from = positions.get(item.from) ?? positions.get(`assistant-${item.machine}`);
      const to = positions.get(item.to);
      const sourceY = nodeIds.has(item.from) ? nodeTop : 52;
      const active = item.step === number;
      const lane = active ? 164 : 104 + 11 * (item.step % 9);
      const viaGateway = item.kind === "declassify" && item.from === "private-A" && item.to === "shared";
      const route = viaGateway
        ? `${names.get(item.from)} → 게이트웨이 → ${names.get(item.to)}`
        : `${names.get(item.from) || item.from} → ${names.get(item.to) || item.to}`;
      const paths = viaGateway ? [
        `M ${from + 60} ${nodeTop} V ${lane} H 355 V ${nodeTop}`,
        `M 425 ${nodeTop} V ${lane} H ${to} V ${nodeTop}`,
      ] : [`M ${from} ${sourceY} V ${lane} H ${to} V ${nodeTop}`];
      const badgeX = viaGateway ? (425 + to) / 2
        : from === to ? from + (from < 520 ? 132 : -132) : (from + to) / 2;
      return { step: item.step, kind: item.kind, color: item.color,
        status: item.status, active, paths, route, badgeX };
    });
    const columns = trio ? [
      { id: "left", nodes: [] },
      { id: "shared", nodes: [] },
      { id: "right", nodes: [] },
    ] : null;
    if (columns) {
      for (const [index, node] of state.nodes.entries()) {
        const machine = node.kind === "private" ? node.machine : null;
        const active = machine != null && Boolean(current) &&
          (machine === current.machine || [current.from, current.to].includes(node.id));
        const column = machine === "A" ? columns[0]
          : ["B", "C"].includes(machine) ? columns[2] : columns[1];
        const { x, perspective, ...details } = nodes[index];
        column.nodes.push({ ...details, machine, active });
      }
    }
    return {
      ...(columns && { columns }),
      number, total, split, nodes, arrows, timeline, current, meeting,
      title: current ? `단계 ${number}/${total} · ${current.summary_ko}` : "단계 0/0",
      reason: current ? stepReason(current) : "",
      entries,
      checks: [
        ["공용 내 병원 언급", `${state.checks.hospital_in_shared}건`],
        ["감사 내 병원 언급", `${state.checks.hospital_in_audit}건`],
        ["감사 체인", state.checks.chains_ok ? "✓ 정상" : "✕ 확인 필요"],
        ...("private_b_records_nonzero" in state.checks
          ? [["개인 B 감사", state.checks.private_b_records_nonzero ? "✓ 기록 있음" : "✕ 기록 없음"]] : []),
      ],
    };
  }

  function entryCaption(entry) {
    const parts = [];
    if (entry.declassified_by) {
      parts.push(`${names.get(entry.declassified_by) || entry.declassified_by} 승인`);
    }
    if (typeof entry.author === "string" && entry.author) {
      parts.push(names.get(entry.author) || entry.author);
    }
    if (typeof entry.version === "number" && Number.isFinite(entry.version)) {
      parts.push(`판 ${entry.version}`);
    }
    if (Array.isArray(entry.signed_by)) {
      parts.push(entry.signed_by.map((owner) => names.get(owner) || owner).join(" · ") + " 승인");
    }
    parts.push(hashPrefix(entry.content_hash) || hashPrefix(entry.prev_hash) || "기록 없음");
    return parts;
  }

  function drawItems(state, step, search = "") {
    if (!canLayout(state, new URLSearchParams(search))) {
      return { nodes: [], arrows: [], entries: [], checks: [], title: "단계 0/0", reason: "" };
    }
    const view = layout(state, step, search);
    return {
      ...(view.columns && { columns: view.columns }),
      title: view.title,
      reason: view.reason,
      nodes: view.nodes.map((node) => ({
        id: node.id, title: node.title, level: node.level, taint: node.taint,
        audit: node.audit, root: node.root, taintChange: node.taintChange,
      })),
      arrows: view.arrows.map((arrow) => ({
        step: arrow.step, kind: arrow.kind, color: arrow.color, status: arrow.status, route: arrow.route,
      })),
      entries: view.entries.map((entry) => ({
        key: entry.key, text: entry.text, caption: entryCaption(entry),
      })),
      checks: view.checks,
    };
  }

  function liveMotion(previous, next) {
    const before = previous && Array.isArray(previous.steps) ? previous.steps.length : 0;
    const after = next && Array.isArray(next.steps) ? next.steps.length : 0;
    return after > before;
  }

  function element(tag, content, className) {
    const node = document.createElement(tag);
    if (content !== undefined) node.textContent = content;
    if (className) node.className = className;
    return node;
  }

  function svg(tag, attributes, content) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (content !== undefined) node.textContent = content;
    return node;
  }

  function fillText(node, label, anchorX) {
    const text = String(label ?? "");
    if (text.length <= 18) {
      node.textContent = text;
      return node;
    }
    node.setAttribute("font-size", "14");
    const size = 16;
    for (let offset = 0, index = 0; offset < text.length; offset += size, index += 1) {
      const attrs = {};
      if (anchorX !== undefined) attrs.x = String(anchorX);
      if (index) attrs.dy = "1.2em";
      node.append(svg("tspan", attrs, text.slice(offset, offset + size)));
    }
    return node;
  }

  function statePanel(text, kind, onRetry) {
    const panel = element("section", undefined, "panel mesh-state");
    panel.dataset.state = kind;
    const message = element("p", text);
    message.setAttribute("role", kind === "error" ? "alert" : "status");
    panel.append(message);
    if (onRetry) {
      const button = element("button", "다시 시도", "mesh-retry");
      button.type = "button";
      button.addEventListener("click", onRetry);
      panel.append(button);
    }
    return panel;
  }

  function timelinePanel(view, machine) {
    const panel = element("section", undefined, "panel timeline");
    panel.append(element("h2", view.split
      ? `컴퓨터 ${machine} 시점` : `컴퓨터 ${machine} · 비서 ${machine}`));
    panel.append(eventList(view, view.timeline.filter((item) => item.machine === machine)));
    return panel;
  }

  function eventList(view, events, showTypes = false) {
    const list = element("ol");
    for (const item of events) {
      const row = element("li");
      row.dataset.verdict = item.color;
      if (item.step <= view.number) row.classList.add("visited");
      if (item.step === view.number) row.setAttribute("aria-current", "step");
      const header = element("div", undefined, "timeline-header");
      header.append(element("span", `${String(item.step).padStart(2, "0")} ▸ ${item.summary_ko}`, "step-title"),
        element("span", item.status, `badge ${item.color}`));
      row.append(header);
      if (showTypes) {
        const kind = eventTypes.has(item.kind) ? item.kind : "unknown";
        const [icon, label] = eventTypes.get(kind) || ["?", "기타 이벤트"];
        const type = element("span", undefined, `event-type event-${kind}`);
        const symbol = element("span", icon);
        symbol.setAttribute("aria-hidden", "true");
        type.append(symbol, label);
        row.append(type);
      }
      if (item.decision !== "allow") {
        const explanation = element("p", stepReason(item));
        explanation.append(" ", element("code", item.reason_code));
        row.append(explanation);
      }
      list.append(row);
    }
    return list;
  }

  function graph(view) {
    const active = view.arrows.at(-1);
    const chart = svg("svg", { viewBox: "0 0 1040 450", role: "img",
      "aria-label": `${active.route} · ${active.status}` });
    const defs = svg("defs", {});
    for (const color of ["ok", "deny", "pending", "unknown"]) {
      const marker = svg("marker", { id: `arrow-${color}`, viewBox: "0 0 10 10",
        refX: 10, refY: 5, markerWidth: 13, markerHeight: 13,
        markerUnits: "userSpaceOnUse", orient: "auto" });
      marker.append(svg("path", { d: "M 0 0 L 10 5 L 0 10 Z", class: `arrowhead ${color}` }));
      defs.append(marker);
    }
    chart.append(defs, svg("path", { d: "M 130 333 H 910", class: "connection" }));
    for (const [machine, x] of [["A", 130], ["B", 910]]) {
      const actor = view.current.machine === machine ? view.current.actor : `assistant-${machine}`;
      const label = svg("text", { x, y: 36, class: "actor" });
      chart.append(fillText(label, names.get(actor) || actor, x));
    }
    for (const arrow of view.arrows) {
      const group = svg("g", { class: `flow ${arrow.color} ${arrow.kind} ${arrow.active ? "current" : "past"}` });
      for (const path of arrow.paths) {
        group.append(svg("path", { d: path, "marker-end": `url(#arrow-${arrow.color})` }));
        if (arrow.kind === "declassify") group.append(svg("path", { d: path, class: "line-gap" }));
      }
      chart.append(group);
    }
    const badge = svg("g", { transform: `translate(${active.badgeX}, 128)`,
      class: `verdict-badge ${active.color}` });
    badge.append(svg("rect", { x: -116, y: -24, width: 232, height: 48, rx: 24 }),
      svg("text", { y: 11 }, active.status));
    chart.append(badge);
    for (const node of view.nodes) {
      const box = svg("g", { transform: `translate(${node.x}, ${nodeTop})`,
        class: node.perspective ? `map-node perspective machine-${node.perspective}` : "map-node" });
      box.append(svg("rect", { class: "node-box", x: -121, width: 242, height: 192, rx: 15 }));
      const lines = [
        [43, node.title, "node-title"],
        [76, node.level, "node-detail"],
        [147, node.audit, "node-detail"],
        [175, node.root, "node-root"],
      ];
      for (const [y, label, style] of lines) {
        const line = svg("text", { y, class: style });
        box.append(fillText(line, label, 0));
      }
      if (node.taintChange) {
        const transition = svg("g", { class: "taint-change" });
        transition.append(svg("title", {}, `오염도 ${node.taintChange.join(" → ")}`),
          svg("text", { x: -54, y: 112 }, "오염도"),
          svg("text", { x: 48, y: 112 }, "→"));
        for (const [index, value] of node.taintChange.entries()) {
          const x = index === 0 ? 13 : 83;
          transition.append(svg("rect", { x: x - 21, y: 88, width: 42, height: 32, rx: 8 }),
            svg("text", { x, y: 112 }, value));
        }
        box.append(transition);
      } else {
        box.append(svg("text", { y: 112, class: "node-detail" }, `오염도 ${node.taint}`));
      }
      if (node.failures) {
        box.setAttribute("opacity", "0.55");
        chart.append(svg("text", { x: node.x, y: nodeTop + 208, class: "node-failures" },
          `응답 실패 ${node.failures}회`));
      }
      chart.append(box);
    }
    return chart;
  }

  function trioNode(node) {
    const card = element("div", undefined, "trio-node");
    card.dataset.node = node.id;
    if (node.active) card.setAttribute("aria-current", "true");
    const taint = node.taintChange?.join(" → ") || node.taint;
    card.append(element("strong", node.title), element("span", `${node.level} · 오염도 ${taint}`),
      element("span", `${node.audit} · ${node.root}`));
    if (node.failures) {
      card.classList.add("stale-node");
      const status = element("span", `응답 실패 ${node.failures}회`, "node-failures");
      const wrapper = element("div", undefined, "trio-node-status");
      wrapper.append(card, status);
      return wrapper;
    }
    return card;
  }

  function renderPlazaSummary(summary, state) {
    const stale = new Set((Array.isArray(state.stale_nodes) ? state.stale_nodes : [])
      .map(({ node }) => node));
    const staleCount = state.nodes.filter(({ id }) => stale.has(id)).length;
    summary.replaceChildren(...[
      ["응답 중 노드", state.nodes.length - staleCount],
      ["오래된 노드", staleCount],
      ["이벤트 총수", state.steps.length],
    ].map(([label, count]) => {
      const item = element("div");
      item.append(element("dt", label), element("dd", String(count)));
      return item;
    }));
    summary.hidden = false;
  }

  function lastResponse(nodes, state) {
    const ids = new Set(nodes.map(({ id }) => id));
    const times = state.nodes.filter(({ id }) => ids.has(id))
      .map(({ last_response_at }) => last_response_at)
      .filter((value) => typeof value === "string" &&
        /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(value))
      .map((value) => Date.parse(value)).filter(Number.isFinite);
    const line = element("p", "마지막 응답 ", "owner-response");
    if (times.length) {
      const iso = new Date(Math.max(...times)).toISOString();
      const time = element("time", iso.replace("T", " ").replace(/(?:\.000)?Z$/, " UTC"));
      time.dateTime = iso;
      line.append(time);
    } else {
      const steps = (Array.isArray(state.stale_nodes) ? state.stale_nodes : []).filter(({ node }) => ids.has(node))
        .map(({ last_step }) => last_step).filter(Number.isInteger);
      line.append(steps.length ? `시각 미기록 · 마지막 성공 단계 ${Math.max(...steps)}` : "시각 미기록");
    }
    return line;
  }

  function trioOwnerColumn(view, column, machines, state, openOwner) {
    const group = element("div", undefined, "trio-owners");
    group.dataset.column = column.id;
    for (const machine of machines) {
      const nodes = column.nodes.filter((node) => node.machine === machine);
      const recent = view.timeline.filter((item) => item.machine === machine)
        .sort((a, b) => a.step - b.step).slice(-20);
      const card = element("details", undefined, "panel owner-card");
      card.id = `owner-${machine.toLowerCase()}`;
      card.setAttribute("name", "plaza-owners");
      card.open = card.id === openOwner;
      const summary = element("summary");
      summary.id = `${card.id}-toggle`;
      const heading = element("h2", `주인 ${machine}`);
      const stale = nodes.filter(({ failures }) => failures > 0).length;
      summary.append(heading, element("span", `노드 ${nodes.length}개${stale ? ` · 오래된 노드 ${stale}개` : ""}`));
      const detail = element("div", undefined, "owner-detail timeline");
      detail.id = `${card.id}-detail`;
      detail.tabIndex = 0;
      detail.setAttribute("role", "region");
      detail.setAttribute("aria-labelledby", summary.id);
      detail.append(lastResponse(nodes, state), element("h3", "노드 목록"));
      if (nodes.length) detail.append(...nodes.map(trioNode));
      else detail.append(element("p", "등록된 노드가 없다.", "owner-empty"));
      detail.append(element("h3", "단계 기록"));
      if (recent.length) detail.append(eventList(view, recent, true));
      else detail.append(element("p", "기록된 이벤트가 없다.", "owner-empty"));
      card.append(summary, detail);
      group.append(card);
    }
    return group;
  }

  function mapPanel(view, animate, renderNode = trioNode) {
    const panel = element("section", undefined, "panel map");
    const active = view.arrows.at(-1);
    panel.append(element("h2", view.split || view.columns ? "공유 메모리 지도" : "메모리 지도"));
    if (active) {
      const direction = element("p", `${kinds[active.kind] || "요청"} · ${active.route}`, "route");
      const reason = element("p", undefined, "reason");
      reason.append(element("span", active.status, `badge ${active.color}`),
        element("span", view.reason), element("code", view.current.reason_code));
      panel.append(direction, reason);
    }
    if (view.columns) {
      const sharedColumn = view.columns[1];
      panel.dataset.column = sharedColumn.id;
      const cards = element("div", undefined, "trio-shared-nodes");
      cards.append(...view.columns.flatMap(({ nodes }) => nodes.map(renderNode)));
      panel.append(cards);
    } else {
      const chart = graph(view);
      if (animate === false) chart.classList.add("settle");
      const viewport = element("div", undefined, "map-viewport");
      viewport.tabIndex = 0;
      viewport.setAttribute("role", "region");
      viewport.setAttribute("aria-label", "노드 연결 지도");
      viewport.append(chart);
      panel.append(viewport);
    }
    return panel;
  }

  function mapWorkspace(columns, controls) {
    const toggle = element("button", undefined, "mesh-panel-toggle");
    toggle.type = "button";
    toggle.setAttribute("aria-controls", "mesh-details");
    controls.append(toggle);

    const panel = element("aside", undefined, "panel mesh-details");
    panel.id = "mesh-details";
    panel.setAttribute("aria-labelledby", "mesh-details-title");
    const heading = element("h2", "지도 상세");
    heading.id = "mesh-details-title";
    const legend = element("section", undefined, "mesh-legend");
    const badges = element("ul");
    for (const { icon, text, color } of decisions.values()) {
      const row = element("li");
      row.append(element("span", `${icon} ${text}`, `badge ${color}`));
      badges.append(row);
    }
    legend.append(element("h3", "판정 범례"), badges);

    const filter = element("section", undefined, "mesh-filter");
    const filterTitle = element("h3", "단계 판정 필터");
    filterTitle.id = "mesh-filter-title";
    const options = element("div", undefined, "mesh-filter-options");
    options.setAttribute("role", "group");
    options.setAttribute("aria-labelledby", filterTitle.id);
    for (const { label, value } of [
      { label: "모든 판정", value: "" },
      ...Array.from(decisions.values(), ({ text, color }) => ({ label: text, value: color })),
    ]) {
      const option = element("button", label);
      option.type = "button";
      option.dataset.value = value;
      option.setAttribute("aria-pressed", String(value === ""));
      option.addEventListener("click", () => {
        panel.dataset.filter = value;
        for (const button of options.children) button.setAttribute("aria-pressed", String(button === option));
        for (const list of detail.querySelectorAll(".timeline ol")) scrollCurrent(list);
      });
      options.append(option);
    }
    filter.append(filterTitle, options);
    const detail = element("div", undefined, "mesh-detail-content");
    panel.append(heading, legend, filter, detail);
    columns.append(panel);

    function setOpen(open) {
      panel.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
      toggle.textContent = open ? "상세 접기" : "상세 열기";
      if (open) {
        for (const list of detail.querySelectorAll(".timeline ol")) scrollCurrent(list);
      }
    }

    let open = true;
    try {
      open = root.localStorage.getItem("kg-mesh-panel") !== "closed";
    } catch { /* 저장소 접근이 제한되면 기본 상태를 사용한다. */ }
    setOpen(open);
    toggle.addEventListener("click", () => {
      setOpen(panel.hidden);
      try {
        root.localStorage.setItem("kg-mesh-panel", panel.hidden ? "closed" : "open");
      } catch { /* 저장소 접근이 제한되어도 화면에서 조작할 수 있다. */ }
    });
    root.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || event.altKey || event.ctrlKey || event.metaKey) return;
      if (event.target.closest?.("#mesh-sidebar, select")) return;
      const fromCard = event.target.closest?.(".owner-card[open]");
      if (fromCard) {
        event.preventDefault();
        fromCard.open = false;
        fromCard.querySelector("summary").focus();
        return;
      }
      const openCard = columns.querySelector(".owner-card[open]");
      const inMap = columns.contains(event.target) || event.target.closest?.(".mesh-panel-toggle") === toggle;
      if (openCard && inMap) {
        event.preventDefault();
        openCard.open = false;
        openCard.querySelector("summary").focus();
        return;
      }
      if (panel.hidden) return;
      if (!inMap && !columns.contains(event.target)) return;
      event.preventDefault();
      setOpen(false);
      try {
        root.localStorage.setItem("kg-mesh-panel", "closed");
      } catch { /* 저장소 접근이 제한되어도 화면에서 닫을 수 있다. */ }
      toggle.focus();
    });
    return {
      detail,
      show(map, ...details) {
        if (columns.firstChild !== panel) columns.firstChild.remove();
        columns.prepend(map);
        detail.replaceChildren(...details);
      },
    };
  }

  function sharedPanel(entries) {
    const shared = element("section", undefined, "shared");
    shared.append(element("h3", "공용 메모리"), element("span", `${entries.length}건 저장됨`, "count"));
    const list = element("ul");
    for (const entry of entries) {
      const row = element("li");
      const card = element("details", undefined, "memory-entry");
      const heading = element("summary");
      const caption = entryCaption(entry);
      heading.append(entry.text, " ", element("span", "ℹ", "badge"),
        element("small", caption.join(" · ")));
      card.append(heading, element("code", entry.key || "기록 없음"));
      card.dataset.key = entry.key;
      row.append(card);
      list.append(row);
    }
    shared.append(entries.length ? list : element("p", "기록 없음"));
    return shared;
  }

  function updateStatus(state, mode) {
    const status = document.getElementById("mesh-status");
    const root = state.nodes.find((node) => node.id === "gateway" && node.audit_known !== false)?.audit_root;
    const verified = state.checks?.chains_ok;
    status.textContent = [
      mode, state.model || "모델 기록 없음", state.run_id || "실행 ID 기록 없음",
      hashPrefix(root, 9) || "기록 없음",
      verified === undefined ? "체인 기록 없음" : verified ? "체인 ✓ 정상" : "체인 ✕ 확인 필요",
    ].join(" · ");
  }

  function scrollCurrent(scroller) {
    const target = scroller.querySelector('li[aria-current="step"]');
    if (!target?.getClientRects().length) return;
    const item = target.getBoundingClientRect();
    const frame = scroller.getBoundingClientRect();
    if (item.bottom > frame.bottom) scroller.scrollTop += item.bottom - frame.bottom;
    else if (item.top < frame.top) scroller.scrollTop += item.top - frame.top;
  }

  function mount(search, live) {
    const app = document.getElementById("app");
    const params = new URLSearchParams(search);
    const header = element("header", undefined, "page-header");
    const title = element("h1", live ? "메모리 지도" : "");
    title.setAttribute("aria-live", "polite");
    const badge = element("strong", "연결 끊김", "link-badge");
    badge.hidden = true;
    badge.setAttribute("role", "status");
    const controls = element("nav", undefined, "controls");
    controls.setAttribute("aria-label", "단계 이동");
    const previous = element("button", "◀");
    const next = element("button", "▶");
    previous.type = "button";
    next.type = "button";
    previous.setAttribute("aria-label", "이전 단계");
    next.setAttribute("aria-label", "다음 단계");
    controls.append(previous, next);
    header.append(title, badge, controls);
    const summary = element("dl", undefined, "panel plaza-summary");
    summary.setAttribute("aria-label", "광장 상태 요약");
    summary.hidden = true;
    const columns = element("div", undefined, "columns");
    const footer = element("footer", undefined, "panel checks");
    const meeting = element("aside", undefined, "meeting");
    meeting.setAttribute("role", "status");
    meeting.hidden = true;
    const workspace = mapWorkspace(columns, controls);
    workspace.show(statePanel("상태를 불러오는 중…", "loading"));
    app.replaceChildren(header, summary, columns, meeting);
    let state = null;
    let step = Number(params.get("step")) || 1;
    let pinned = params.has("step");
    function paint(delta, animate) {
      if (!canLayout(state, params)) {
        title.textContent = "단계 0/0";
        previous.disabled = true;
        next.disabled = true;
        columns.classList.remove("split", "trio");
        meeting.hidden = true;
        meeting.textContent = "";
        summary.hidden = true;
        footer.replaceChildren();
        const empty = element("section", undefined, "panel map mesh-empty");
        const message = element("p", "아직 단계가 없어요");
        message.setAttribute("role", "status");
        empty.append(message);
        workspace.show(empty);
        if (live && state?.stale_nodes?.length) {
          const statuses = element("ul");
          for (const { node, failures } of state.stale_nodes) {
            const item = element("li");
            item.append(element("span", names.get(node) || node, "stale-node"),
              ` · 응답 실패 ${failures}회`);
            statuses.append(item);
          }
          empty.append(statuses);
        }
        return;
      }
      const view = layout(state, step + delta, search);
      if (view.total) {
        step = view.number;
        if (live) pinned = step !== view.total;
      }
      title.textContent = view.title;
      updateStatus(state, live ? "실시간" : "기록");
      const openEntries = new Set(Array.from(columns.querySelectorAll(".memory-entry[open]"),
        (card) => card.dataset.key));
      previous.disabled = view.number <= 1;
      next.disabled = view.number === view.total;
      columns.classList.toggle("split", view.split);
      columns.classList.toggle("trio", Boolean(view.columns));
      meeting.hidden = !view.meeting;
      meeting.textContent = view.meeting || "";
      if (view.columns) {
        renderPlazaSummary(summary, state);
        const [left, , right] = view.columns;
        const open = columns.querySelector(".owner-card[open]");
        const scroll = open?.querySelector(".owner-detail").scrollTop;
        const focus = columns.contains(document.activeElement) ? document.activeElement.id : "";
        workspace.show(mapPanel(view, animate), sharedPanel(view.entries),
          trioOwnerColumn(view, left, ["A"], state, open?.id),
          trioOwnerColumn(view, right, ["B", "C"], state, open?.id), footer);
        if (open) document.getElementById(`${open.id}-detail`).scrollTop = scroll;
        if (focus) document.getElementById(focus)?.focus({ preventScroll: true });
      } else {
        workspace.show(mapPanel(view, animate), sharedPanel(view.entries),
          timelinePanel(view, "A"), timelinePanel(view, "B"), footer);
      }
      footer.replaceChildren(element("h2", "검증 결과"), ...view.checks.map(([label, value]) => {
        const item = element("div");
        item.append(element("span", label), element("strong", value));
        return item;
      }));
      for (const card of columns.querySelectorAll(".memory-entry")) {
        card.open = openEntries.has(card.dataset.key);
      }
      for (const scroller of columns.querySelectorAll(".timeline:not(.owner-detail) ol, .owner-card[open] .owner-detail")) {
        scrollCurrent(scroller);
      }
    }
    columns.addEventListener("toggle", (event) => {
      if (event.target.matches(".owner-card[open]")) {
        scrollCurrent(event.target.querySelector(".owner-detail"));
      }
    }, true);
    previous.addEventListener("click", () => paint(-1, true));
    next.addEventListener("click", () => paint(1, true));
    root.addEventListener("keydown", (event) => {
      if (event.target.closest?.("#mesh-sidebar, .mesh-filter, .map-viewport")) return;
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      paint(event.key === "ArrowLeft" ? -1 : 1, true);
    });
    let reload = () => {};
    return {
      setReload(fn) { reload = fn; },
      apply(next, connected) {
        const grew = liveMotion(state, next);
        const follow = !pinned;
        state = next;
        badge.hidden = connected !== false;
        if (live && follow && Array.isArray(state.steps) && state.steps.length) {
          step = state.steps.length;
        }
        paint(0, live ? grew && follow : true);
      },
      markDown() {
        badge.hidden = false;
        if (!state) {
          workspace.show(statePanel("메모리 지도 상태를 불러오지 못했어요", "error", () => reload()));
        }
      },
    };
  }

  function delay(ms) {
    return new Promise((resolve) => { setTimeout(resolve, ms); });
  }

  async function start() {
    const search = root.location.search;
    const live = new URLSearchParams(search).get("live") === "1";
    const ui = mount(search, live);
    const route = live ? "/api/live-state" : "/api/state";
    async function pull() {
      try {
        const response = await fetch(route);
        if (!response.ok) throw new Error(live ? "Live state request failed" : "State request failed");
        ui.apply(await response.json(), true);
      } catch {
        ui.markDown();
      }
    }
    ui.setReload(pull);
    if (!live) {
      await pull();
      return;
    }
    while (true) {
      const started = Date.now();
      await pull();
      await delay(Math.max(0, 1000 - (Date.now() - started)));
    }
  }

  const api = { layout, drawItems, entryCaption, liveMotion, visibleEntries, sharedPanel, eventList, updateStatus, scrollCurrent, mapWorkspace, mapPanel };
  if (typeof module === "object" && module.exports) {
    module.exports = { ...api, renderPlazaSummary, trioOwnerColumn };
  }
  else {
    root.memoryMap = api;
    const params = new URLSearchParams(root.location.search);
    if (params.get("view") !== "trio" || params.get("replay") !== "1") start();
  }
})(typeof window !== "undefined" ? window : globalThis);
