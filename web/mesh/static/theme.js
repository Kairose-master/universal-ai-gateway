(() => {
  "use strict";

  const key = "kg-theme";
  const preference = matchMedia("(prefers-color-scheme: dark)");
  let selected;
  try {
    const stored = localStorage.getItem(key);
    if (stored === "light" || stored === "dark") selected = stored;
  } catch {
    // 저장소를 사용할 수 없는 환경에서도 현재 페이지의 테마를 전환한다.
  }

  const apply = () => {
    const theme = selected ?? (preference.matches ? "dark" : "light");
    document.documentElement.dataset.theme = theme;
    document.getElementById("mesh-theme")?.setAttribute("aria-pressed", String(theme === "light"));
  };
  apply();
  preference.addEventListener("change", apply);

  document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("mesh-sidebar");
    const menu = document.getElementById("mesh-menu");
    const toggle = document.getElementById("mesh-sidebar-toggle");
    const narrow = matchMedia("(width < 800px)");

    function syncSidebar() {
      sidebar.close();
      if (!narrow.matches) sidebar.show();
      menu.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-expanded", String(!sidebar.classList.contains("compact")));
      toggle.setAttribute("aria-label", narrow.matches ? "메뉴 닫기"
        : sidebar.classList.contains("compact") ? "사이드바 펼치기" : "사이드바 접기");
    }

    syncSidebar();
    narrow.addEventListener("change", syncSidebar);
    sidebar.addEventListener("close", () => menu.setAttribute("aria-expanded", "false"));
    menu.addEventListener("click", () => {
      sidebar.showModal();
      menu.setAttribute("aria-expanded", "true");
    });
    sidebar.addEventListener("keydown", (event) => {
      if (!sidebar.matches(":modal") || event.key !== "Tab") return;
      const stops = sidebar.querySelectorAll("a[href], button:not(:disabled)");
      const first = stops[0];
      const last = stops[stops.length - 1];
      if (document.activeElement !== (event.shiftKey ? first : last)) return;
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
    });
    toggle.addEventListener("click", () => {
      if (narrow.matches) {
        sidebar.close();
        return;
      }
      const compact = sidebar.classList.toggle("compact");
      toggle.setAttribute("aria-expanded", String(!compact));
      toggle.setAttribute("aria-label", compact ? "사이드바 펼치기" : "사이드바 접기");
    });

    document.getElementById("mesh-theme").addEventListener("click", () => {
      selected = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(key, selected);
      } catch {
        // 선택은 현재 페이지에 적용한다.
      }
      apply();
    });
    apply();
  });
})();
