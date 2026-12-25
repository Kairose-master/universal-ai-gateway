"use strict";

const gatewayTheme = (() => {
  const key = "kg-theme";
  const root = document.documentElement;
  const preference = matchMedia("(prefers-color-scheme: dark)");

  function savedTheme() {
    try {
      const theme = localStorage.getItem(key);
      return theme === "light" || theme === "dark" ? theme : null;
    } catch {
      return null;
    }
  }

  let selected = savedTheme();
  function apply() {
    root.dataset.theme = selected ?? (preference.matches ? "dark" : "light");
  }

  apply();
  // 기존 초기화가 읽는 테마 값은 이 페이지의 첫 렌더링 전에 공통 키 값으로 맞춘다.
  const startup = new MutationObserver(() => {
    const theme = selected ?? (preference.matches ? "dark" : "light");
    if (root.dataset.theme !== theme) apply();
  });
  startup.observe(root, { attributes: true, attributeFilter: ["data-theme"] });

  function bind(button) {
    startup.disconnect();
    const label = document.createElement("span");
    label.className = "rail-label";
    const icon = document.createElement("span");
    icon.className = "shell-icon icon-theme";
    icon.setAttribute("aria-hidden", "true");
    button.replaceChildren(icon, label);

    function sync() {
      apply();
      const dark = root.dataset.theme === "dark";
      label.textContent = dark ? "라이트 테마" : "다크 테마";
      button.setAttribute("aria-label", label.textContent + "로 전환");
    }

    button.addEventListener("click", () => {
      selected = root.dataset.theme === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(key, selected);
      } catch {
        // 저장소 접근이 제한된 동안 현재 페이지에서 선택을 유지한다.
      }
      sync();
    });
    preference.addEventListener("change", sync);
    window.addEventListener("storage", (event) => {
      if (event.key !== key && event.key !== null) return;
      selected = savedTheme();
      sync();
    });
    sync();
  }

  return { bind };
})();
