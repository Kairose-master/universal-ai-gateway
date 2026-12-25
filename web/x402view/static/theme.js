/* 세 화면이 같은 localStorage 키 kg-theme 를 쓴다. 첫 방문은 prefers-color-scheme 을 따른다. */
(function () {
  "use strict";

  var key = "kg-theme";
  var stored = null;
  try {
    stored = window.localStorage.getItem(key);
  } catch (error) {
    stored = null;
  }
  var prefersLight = false;
  if (typeof window.matchMedia === "function") {
    prefersLight = window.matchMedia("(prefers-color-scheme: light)").matches;
  }
  var theme = stored === "light" || stored === "dark" ? stored : (prefersLight ? "light" : "dark");
  document.documentElement.setAttribute("data-theme", theme);

  function current() {
    return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
  }

  function setTheme(next) {
    var value = next === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", value);
    try {
      window.localStorage.setItem(key, value);
    } catch (error) {
      /* 저장소가 막혀도 이번 문서의 data-theme 는 유지한다. */
    }
  }

  window.kgTheme = {
    key: key,
    current: current,
    set: setTheme,
    toggle: function () {
      setTheme(current() === "light" ? "dark" : "light");
    },
  };

  function syncToggle(button) {
    var dark = current() === "dark";
    button.textContent = dark ? "라이트 테마" : "다크 테마";
    button.setAttribute("aria-pressed", dark ? "true" : "false");
    button.setAttribute("aria-label", button.textContent + "로 전환");
  }

  function bindToggle() {
    var button = document.getElementById("theme-toggle");
    if (!button) {
      return;
    }
    syncToggle(button);
    button.addEventListener("click", function () {
      window.kgTheme.toggle();
      syncToggle(button);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindToggle);
  } else {
    bindToggle();
  }
})();
