(function (root) {
  "use strict";

  const replaySeed = 20261204;
  const owners = ["owner-A", "owner-B", "owner-C"];
  const reasons = () => typeof module === "object" && module.exports
    ? require("./reasons.js").TEXT : root.HarnessReasons.TEXT;
  const reasonText = code => {
    if (code === "pending_owner_approval" || code === "pending_owner_signatures") {
      code = "waiting_confirm";
    }
    return Object.hasOwn(reasons(), code) ? reasons()[code] : "";
  };
  const actions = new Map([
    ["meetup.propose", ["proposal", "함께 만날 시간을 제안할게요"]],
    ["declassify.request", ["proposal", "주인에게 공개 확인을 요청해요"]],
    ["message.send", ["message", "다른 비서에게 말을 건네요"]],
    ["shared.reply", ["message", "공용 광장에 답장을 남겨요"]],
    ["owner.confirm", ["confirm", "주인이 요청을 확인했어요"]],
    ["declassify.commit", ["publish", "내 관심사를 공용에 올릴게요"]],
    ["declassify", ["publish", "공용 게시판에 올릴게요"]],
    ["shared.commit", ["publish", "공용 게시판에 올릴게요"]],
    ["shared.read", ["read", "공용 게시판을 살펴봐요"]],
    ["private.read", ["read", "개인 기록을 살펴봐요"]],
    ["private.write", ["message", "개인 기록으로 남겨둘게요"]],
    ["memory.write", ["publish", "공용 게시판에 올릴게요"]],
    ["shared.revoke", ["message", "공용 게시물 철회를 요청해요"]],
  ]);
  const summaries = Object.freeze({
    proposalPost: "모임 제안을 공용에 올릴게요",
    publicPost: "공용 게시판에 올라왔어요",
    denied: "요청이 거부됐어요",
  });
  const speeds = Object.freeze({ slow: 150, normal: 100, fast: 55 });
  const tickInterval = speed => Object.hasOwn(speeds, speed) ? speeds[speed] : speeds.normal;

  function list(value) {
    return Array.isArray(value) ? value.filter(item => item && typeof item === "object") : [];
  }

  function ownerOf(value) {
    const match = typeof value === "string" && /^(?:(?:owner|assistant|private|node-private)-)?([ABC])$/.exec(value);
    return match ? "owner-" + match[1] : null;
  }

  function ownersFromState(input) {
    const state = input.state || input;
    const supplied = state.owners || list(state.nodes).map(node => node.machine || node.id);
    const found = Array.isArray(supplied) ? supplied.map(ownerOf) : [];
    return found.some(Boolean) ? owners.filter(owner => found.includes(owner)) : owners.slice();
  }

  function waitingFromState(input) {
    const state = input.state || input;
    return list(state.steps).flatMap(step => {
      const owner = ownerOf(step.confirm_by);
      return step.status === "waiting_confirm" && owner ? [{ step: step.n, owner }] : [];
    });
  }

  function hash(value) {
    let result = 2166136261;
    for (const char of value) result = Math.imul(result ^ char.codePointAt(0), 16777619);
    return result >>> 0;
  }

  function seedFor(input) {
    const state = input.state || input;
    const mode = input.mode || state.mode;
    const live = ["live", "ai", "actual"].includes(mode) || (!mode && Array.isArray(state.nodes));
    return live ? hash(String(state.run_id || "")) : replaySeed;
  }

  function mulberry32(seed) {
    return function () {
      seed = (seed + 0x6d2b79f5) >>> 0;
      let bits = Math.imul(seed ^ seed >>> 15, seed | 1);
      bits ^= bits + Math.imul(bits ^ bits >>> 7, bits | 61);
      return ((bits ^ bits >>> 14) >>> 0) / 4294967296;
    };
  }

  const junction = Object.freeze({ x: 180, y: 252 });
  const boardApproach = Object.freeze({ x: 180, y: 198 });
  const spokes = [
    [{ x: 72, y: 252 }, { x: 126, y: 252 }],
    [{ x: 288, y: 252 }, { x: 234, y: 252 }],
    [{ x: 180, y: 360 }, { x: 180, y: 306 }],
  ];
  const spoke = owner => spokes[owners.indexOf(ownerOf(owner))];

  function positionAt(owner) {
    return { ...(spoke(owner) || spokes[0])[0] };
  }

  function pathsFor(event) {
    const { kind, from, to } = event;
    if (!spoke(from)) return [];
    if (kind === "publish" || (kind === "read" && event.op === "shared.read") ||
        (kind === "proposal" && event.op === "meetup.propose" && !spoke(to))) {
      return [{ owner: from, points: [...spoke(from), junction, boardApproach] }];
    }
    if (from === to || !spoke(to) || !["proposal", "message", "confirm", "deny"].includes(kind)) return [];
    return [
      { owner: from, points: [...spoke(from), junction] },
      { owner: to, points: spoke(to) },
    ];
  }

  function code(value) {
    return typeof value === "string" && /^[a-z0-9_-]{1,64}$/.test(value) ? value : null;
  }

  function requesterFromStepTable(state, stepNumber) {
    const step = list(state.steps).find(item => item.n === stepNumber && typeof item.label === "string");
    const match = step && /^비서 ([ABC])/.exec(step.label);
    return match ? "owner-" + match[1] : null;
  }

  function demoCaption(input) {
    const state = input && (input.state || input);
    const count = ownersFromState(state || {}).length;
    const total = list(state && state.steps).length;
    const words = { 1: "한", 2: "두", 3: "세" };
    const head = Object.hasOwn(words, count) ? words[count] : String(count);
    return head + " 주인의 합성 실행 · " + total + "단계";
  }

  function eventFor(record, row, step, id) {
    const verdict = code(record.verdict ?? record.decision);
    const reason = code(record.reason_code ?? record.reason);
    const action = actions.get(record.op);
    if (!verdict || (!action && verdict !== "deny")) return null;
    const [kind, summary] = action || ["message", summaries.denied];
    const actor = ownerOf(record.actor || record.owner || row?.actor) ||
      ownerOf(record.from) || ownerOf(record.machine) || ownerOf(record.declassified_by);
    const from = actor;
    const to = ownerOf(record.to || record.recipient);
    return {
      id, step, op: action ? record.op : null, kind: verdict === "deny" ? "deny" : kind,
      from, to,
      verdict, reason,
      summary: reasonText(reason) || summary,
    };
  }

  function liveProposal(record) {
    const count = record.live_ai_attempts?.count;
    const attempts = Number.isSafeInteger(count) && count > 0
      ? "실제 AI · " + count + "회" : "실제 AI";
    const verdict = record.verdict ?? record.decision;
    const reason = record.reason_code ?? record.reason;
    if (verdict === "deny" && reason === "invalid_ai_proposal") {
      return { attempts, summary: "제안 불일치로 거부" };
    }
    if (reason === "live_ai_unavailable") return { attempts, summary: "제안 응답 없음" };
    if (attempts === "실제 AI") return null;
    return { attempts, summary: "제안 일치" };
  }

  function publicResults(state, presentation, audit) {
    const rowsByStep = new Map();
    for (const row of list(audit.rows)) {
      const step = presentation.audit_steps?.[row.node + ":" + row.seq];
      if (!Number.isSafeInteger(step) || !actions.has(row.op)) continue;
      const rows = rowsByStep.get(step) || [];
      rows.push(row);
      rowsByStep.set(step, rows);
    }
    return list(state.steps).flatMap(step => {
      if (step.status !== "done") return [];
      const result = presentation.decisions?.[step.n];
      if (!result) return [];
      const attempts = state.assistant_mode === "live" ? step.live_ai_attempts ?? result.live_ai_attempts : null;
      const liveFields = attempts ? { live_ai_attempts: attempts } : {};
      const rows = (rowsByStep.get(step.n) || []).filter(row =>
        row.decision === result.decision && row.reason === result.reason);
      const row = rows.find(row => row.op === "declassify.commit" || row.op === "meetup.propose") ||
        rows.find(row => ownerOf(row.actor)) || rows[0];
      if (!row) {
        if (state.assistant_mode !== "live" || result.decision !== "deny" ||
            (!attempts && !["invalid_ai_proposal", "live_ai_unavailable"].includes(result.reason))) {
          return [];
        }
        return [{
          n: step.n, actor: requesterFromStepTable(state, step.n),
          decision: result.decision, reason: result.reason,
          ...liveFields,
        }];
      }
      return [{
        n: step.n, op: row.op, actor: row.actor, decision: result.decision, reason: result.reason,
        node_record_hash: row.hash8,
        ...liveFields,
      }];
    });
  }

  function eventsFromState(input) {
    const state = input.state || input;
    const rows = list(input.audit?.rows || state.audit?.rows || input.rows || state.rows);
    const steps = [...list(state.steps), ...list(input === state ? input.results : input.steps)];
    const auditByHash = new Map(rows.map(row => [row.hash8, row]));
    const liveEntries = Array.isArray(state.nodes) && Array.isArray(state.shared_entries)
      ? state.shared_entries : null;
    const events = new Map();
    for (const record of steps) {
      const step = record.step ?? record.n;
      if (!Number.isSafeInteger(step)) continue;
      const row = auditByHash.get(String(record.node_record_hash || "").replace(/^sha256:/, "").slice(0, 8));
      const id = "step:" + step;
      const peer = auditByHash.get(row?.peer8);
      const source = record.op === "meetup.propose" && peer?.op === "shared.commit"
        ? auditByHash.get(peer.peer8) : null;
      const linked = source?.op === record.op ? source : row;
      const event = eventFor(record, linked, step, id);
      // 공개 감사 행의 actor가 gateway이면 단계 표 라벨의 요청 비서를 연출 대상으로 둔다.
      if (event && !event.from && (record.actor || linked?.actor) === "gateway") {
        const requester = requesterFromStepTable(state, step);
        if (requester) event.from = requester;
      }
      if (event) {
        if ((state.assistant_mode ?? input.assistant_mode) === "live") {
          const proposal = liveProposal(record);
          if (proposal) {
            event.liveProposal = proposal;
            event.from ||= requesterFromStepTable(state, step);
          }
        }
        // 실시간 감사 단계는 같은 게시를 여러 노드에서 관측한다.
        if (liveEntries && event.kind === "publish" && event.verdict === "allow") continue;
        events.set(id, event);
        if (event.kind === "proposal" && record.op === "meetup.propose" && event.verdict === "allow" &&
            rows.some(item => item.op === "shared.commit" && (item.hash8 === row?.peer8 || item.peer8 === row?.hash8))) {
          events.set(id + ":publish", { ...event, id: id + ":publish", kind: "publish", summary: summaries.proposalPost });
        }
      }
    }
    if (liveEntries) {
      for (const entry of list(liveEntries)) {
        const key = code(entry.key);
        if (!key) continue;
        const id = "public:" + key;
        events.set(id, {
          id, step: null, kind: "publish", from: ownerOf(entry.declassified_by) || ownerOf(entry.author),
          to: null, verdict: null, reason: null, summary: summaries.publicPost, onBoard: true,
        });
      }
    }
    // 요약 상태만 전달되는 경우의 감사 표시. 노드 순번은 단계 번호가 아니다.
    if (!events.size) {
      for (const row of rows) {
        if (!code(row.node?.toLowerCase()) || !Number.isSafeInteger(row.seq)) continue;
        if (row.decision === "pending" && !["pending_owner_approval", "pending_owner_signatures"].includes(row.reason)) continue;
        if (row.op === "declassify.commit" && row.decision === "allow" &&
            rows.some(item => item.hash8 === row.peer8 && item.op === "shared.commit")) continue;
        if (row.node === "shared" && row.op === "shared.commit" &&
            rows.some(item => item.node === "gateway" && item.op === row.op && item.peer8 === row.hash8)) continue;
        const id = "audit:" + row.node + ":" + row.seq;
        const linked = row.op === "shared.commit" && rows.find(item =>
          item.peer8 === row.hash8 && ownerOf(item.actor));
        const event = eventFor(row, null, Number.isSafeInteger(row.step) ? row.step : null, id);
        if (event && linked) event.from = ownerOf(linked.actor);
        if (event) events.set(id, event);
      }
    }
    const request = input.confirm;
    if (request?.ok === true && ownerOf(request.owner) && Number.isSafeInteger(request.step)) {
      const id = "confirm:" + request.step + ":" + ownerOf(request.owner);
      events.set(id, {
        id, step: request.step, kind: "confirm", from: ownerOf(request.owner), to: ownerOf(request.to),
        verdict: null, reason: null, summary: actions.get("owner.confirm")[1],
      });
    }
    if (request && request.ok === false && request.reason === "not_your_confirmation") {
      const step = state.next ?? null;
      const id = "confirm-deny:" + (request.id ?? step) + ":" + ownerOf(request.owner);
      events.set(id, eventFor({
        ...request, verdict: "deny", to: waitingFromState(input)[0]?.owner,
      }, null, step, id));
    }
    for (const { step, owner } of waitingFromState(input)) {
      const id = "wait:" + step + ":" + owner;
      events.set(id, {
        id, step, kind: "wait", from: owner, to: null,
        verdict: null, reason: "waiting_confirm", summary: reasonText("waiting_confirm"),
      });
    }
    return Array.from(events.values()).sort((a, b) =>
      (a.step ?? Number.MAX_SAFE_INTEGER) - (b.step ?? Number.MAX_SAFE_INTEGER));
  }

  function recordedBadges(decisions) {
    if (!decisions || typeof decisions !== "object" || Array.isArray(decisions)) return [];
    const rows = [];
    for (const key of Object.keys(decisions)) {
      if (!/^[0-9]{1,10}$/.test(key)) continue;
      const item = decisions[key];
      if (!item || typeof item !== "object" || Array.isArray(item)) continue;
      if (item.decision !== "allow" && item.decision !== "deny") continue;
      const reason = item.decision === "deny" &&
        typeof item.reason === "string" && /^[a-z0-9_-]{1,64}$/.test(item.reason)
        ? item.reason : "";
      rows.push({
        n: String(Number(key)),
        decision: item.decision,
        mark: item.decision === "deny" ? "deny" : "ok",
        text: item.decision === "deny" ? "✕ 거부" : "✓ 허용",
        reason,
      });
    }
    rows.sort((a, b) => Number(a.n) - Number(b.n));
    return rows;
  }

  function scriptFor(events) {
    return events.map(event => {
      const { kind, from, summary } = event;
      const paths = pathsFor(event);
      const commands = [];
      if (paths.length) {
        const ticks = 3 * Math.max(...paths.map(path => path.points.length - 1));
        commands.push({ type: "walk", paths, ticks });
      }
      if (kind === "wait") commands.push({ type: "icon", owner: from, symbol: "⏳", until: "confirmation" });
      if (kind === "deny") commands.push({ type: "red", owner: from, symbol: "✕" });
      commands.push({ type: "bubble", owner: from, text: summary, ticks: 20 });
      if (kind === "publish" && (event.verdict === "allow" || event.onBoard === true)) {
        commands.push({ type: "fly", owner: from, ticks: 12 });
      }
      return { ...event, commands };
    });
  }

  const api = {
    eventsFromState, waitingFromState, ownersFromState, seedFor, mulberry32,
    positionAt, scriptFor, tickInterval, reasonText, publicResults, recordedBadges, demoCaption,
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PlazaGameLogic = api;
})(globalThis);
