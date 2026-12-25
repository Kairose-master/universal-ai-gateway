(function (root) {
  "use strict";

  const decisions = new Map([
    ["allow", ["✓ 허용", "ok"]],
    ["pending", ["⏳ 확인 대기", "pending"]],
    ["deny", ["✕ 거부", "deny"]],
  ]);

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function author(name, id) {
    const who = element("div", "who");
    if (id) {
      const avatar = element("span", "stream-avatar", Array.from(id)[0]);
      avatar.setAttribute("aria-hidden", "true");
      who.append(avatar);
    }
    who.append(element("span", "", name));
    return who;
  }

  function body(text, fragment) {
    if (!fragment) return element("p", "stream-body", text);
    const node = element("div", "stream-body md");
    node.append(fragment);
    return node;
  }

  function disclosure(label, content, open) {
    const details = element("details", "tool-call stream-disclosure");
    details.open = open;
    const summary = element("summary", "");
    const fold = element("span", "card-fold", open ? "▾" : "▸");
    fold.setAttribute("aria-hidden", "true");
    summary.append(fold, element("span", "", label));
    details.append(summary, content);
    details.addEventListener("toggle", () => {
      fold.textContent = details.open ? "▾" : "▸";
    });
    return details;
  }

  function payBlock(name, argsText) {
    if (typeof name !== "string" || !/payment/i.test(name)) return null;
    const pack = root.GatewayReasons;
    if (!pack || typeof pack.paymentSummary !== "function") return null;
    let parsed = {};
    if (typeof argsText === "string" && argsText) {
      try {
        parsed = JSON.parse(argsText);
      } catch {
        parsed = {};
      }
    } else if (argsText && typeof argsText === "object" && !Array.isArray(argsText)) {
      parsed = argsText;
    }
    const summary = pack.paymentSummary(parsed);
    const group = element("div", "pay-summary");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", "결제 요약. 금액 " + summary.amount + ". 받는 곳 " + summary.payee + ".");
    const amount = element("p", "pay-line");
    amount.setAttribute("aria-hidden", "true");
    amount.append(element("span", "pay-label", "금액"), element("span", "pay-value", summary.amount));
    const payee = element("p", "pay-line");
    payee.setAttribute("aria-hidden", "true");
    payee.append(element("span", "pay-label", "받는 곳"), element("span", "pay-value", summary.payee));
    group.append(amount, payee);
    return group;
  }

  function toolFrame({ name, decision, risk, args, reason, summary, quote }) {
    const frame = element("section", "stream-tool");
    const title = element("header", "stream-tool-head");
    title.append(element("code", "stream-tool-name", name));
    const verdict = decisions.get(decision);
    if (verdict) {
      const badge = element("span", "stream-decision tone-" + verdict[1], verdict[0]);
      badge.dataset.decision = decision;
      title.append(badge);
    }
    if (risk) title.append(element("code", "stream-risk", risk));
    frame.append(title);
    const open = decision === "pending" || decision === "deny";
    const input = args === undefined
      ? element("p", "stream-tool-output", "기록 없음")
      : element("pre", "", args);
    frame.append(disclosure("입력", input, open));
    if (decision || reason) {
      const output = element("p", "stream-tool-output");
      if (decision) output.append(element("code", "", decision));
      if (reason) {
        output.append(element("code", "stream-reason", reason));
        const pack = root.GatewayReasons;
        const ko = pack && typeof pack.explain === "function" ? pack.explain(reason) : "";
        if (ko) output.append(element("span", "stream-reason-ko", ko));
      }
      frame.append(disclosure("출력", output, open));
    }
    const pay = payBlock(name, name === "gw.payment.quote" ? quote : args);
    if (pay) frame.append(pay);
    if (summary) frame.append(element("p", "stream-tool-summary", summary));
    frame.addEventListener("click", (event) => event.stopPropagation());
    return frame;
  }

  function copyButton(label, value) {
    const button = element("button", "stream-copy", label);
    button.type = "button";
    let timer;
    let writing = false;
    button.addEventListener("click", async (event) => {
      event.stopPropagation();
      if (writing) return;
      writing = true;
      button.setAttribute("aria-disabled", "true");
      try {
        await navigator.clipboard.writeText(value());
        button.textContent = "복사됨";
      } catch {
        button.textContent = "복사 실패";
      } finally {
        writing = false;
        button.removeAttribute("aria-disabled");
        clearTimeout(timer);
        timer = setTimeout(() => { button.textContent = label; }, 1500);
      }
    });
    return button;
  }

  function actions(bodyNode, hashes) {
    const row = element("div", "stream-actions");
    if (bodyNode.textContent) row.append(copyButton("복사", () => bodyNode.innerText ?? bodyNode.textContent));
    if (hashes.length) row.append(copyButton("해시 복사", () => hashes.join("\n")));
    return row;
  }

  function thinking(name) {
    const node = element("article", "message assistant stream-message");
    const status = element("p", "stream-thinking", "생각하는 중…");
    status.setAttribute("role", "status");
    const cursor = element("span", "stream-cursor");
    cursor.setAttribute("aria-hidden", "true");
    status.append(cursor);
    node.append(author(name, name), status);
    return node;
  }

  root.GatewayStream = { author, body, toolFrame, actions };

  // app.js와 서버가 덧붙이는 비서 선택 코드가 로드된 뒤 전송 흐름에 연결한다.
  document.addEventListener("DOMContentLoaded", () => {
    const send = sendJSON;
    sendJSON = async (url, payload) => {
      if (url !== "/api/messages") return send(url, payload);
      const pending = thinking(state.assistantId);
      withPinnedScroll(() => els.messages.append(pending));
      stickToBottom();
      try {
        const result = await send(url, payload);
        if (result?.assistant) result.assistant.assistant_id = result.assistant_id;
        return result;
      } finally {
        withPinnedScroll(() => pending.remove());
      }
    };
  });
})(window);
