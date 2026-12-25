"use strict";

const chatA11y = (() => {
  const narrow = matchMedia("(width < 800px)");
  const thread = document.querySelector(".thread");
  const statusbar = document.querySelector("#statusbar");
  const draft = document.querySelector("#draft");
  const drawers = ["sidebar", "panel"].map((name) => ({
    panel: document.getElementById(name),
    trigger: document.getElementById("open-" + name),
    close: document.getElementById("close-" + name),
  }));
  let activeDrawer;

  function syncDrawers() {
    const next = narrow.matches
      ? drawers.find(({ panel }) => panel.classList.contains("open"))
      : undefined;
    for (const drawer of drawers) {
      // 좁은 화면에서 닫힌 서랍은 화면 밖에 있을 뿐 DOM에 남는다. 보조기술·자동화가
      // 숨은 사본('새 대화' 버튼·행)을 잡지 않도록 inert와 aria-hidden을 함께 건다.
      const closed = narrow.matches && drawer !== next;
      drawer.panel.inert = closed;
      if (closed) {
        drawer.panel.setAttribute("aria-hidden", "true");
      } else {
        drawer.panel.removeAttribute("aria-hidden");
      }
      if (narrow.matches) drawer.trigger.setAttribute("aria-expanded", String(drawer === next));
      if (drawer === next) {
        drawer.panel.setAttribute("role", "dialog");
        drawer.panel.setAttribute("aria-modal", "true");
      } else {
        drawer.panel.removeAttribute("role");
        drawer.panel.removeAttribute("aria-modal");
      }
    }
    thread.inert = Boolean(next);
    statusbar.inert = Boolean(next);
    if (next !== activeDrawer) {
      if (next) {
        next.close.focus();
      } else if (narrow.matches) {
        activeDrawer.trigger.focus();
      } else {
        draft.focus();
      }
      activeDrawer = next;
    }
  }

  narrow.addEventListener("change", () => {
    if (narrow.matches) syncDrawers();
    else closeDrawers();
  });
  document.addEventListener("keydown", (event) => {
    // 서랍 위에 단축키 도움말이 열려 포커스가 이동하는 것을 막는다.
    if (activeDrawer && event.key === "?") event.stopPropagation();
  }, true);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && activeDrawer && !event.isComposing) {
      event.preventDefault();
      closeDrawers();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Tab" || !activeDrawer || event.defaultPrevented) return;
    const controls = Array.from(activeDrawer.panel.querySelectorAll(
      'a[href], button, input, textarea, select, summary, [tabindex]',
    )).filter((node) => node.tabIndex >= 0 && !node.disabled && node.getClientRects().length);
    const first = controls[0];
    const last = controls.at(-1);
    const focused = document.activeElement;
    if (event.shiftKey ? focused === first : focused === last) {
      event.preventDefault();
      (event.shiftKey ? last : first)?.focus();
    }
  });
  // 기본 페이지에서는 하네스 셸이 전송 키를 연결한다.
  if (typeof harnessViewDetail === "undefined") {
    draft.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        if (!event.repeat) document.getElementById("send-draft").click();
      }
    });
  }
  syncDrawers();

  function makeMessageSelectable(node, position, select) {
    const author = node.querySelector(".who");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "message-session";
    button.textContent = "세션 보기";
    button.setAttribute("aria-label", `${position}번째 메시지, ${author.textContent} 세션 보기`);
    author.append(button);
    node.addEventListener("click", select);
  }

  function preserveListFocus(list) {
    const focused = document.activeElement;
    const id = list.contains(focused) && focused.dataset.id;
    return () => {
      if (id && !focused.isConnected) {
        Array.from(list.querySelectorAll("button[data-id]"))
          .find((button) => button.dataset.id === id)?.focus();
      }
    };
  }

  return { syncDrawers, makeMessageSelectable, preserveListFocus };
})();
