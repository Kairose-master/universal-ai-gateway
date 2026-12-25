(() => {
  const links = [...document.querySelectorAll(".m1-steps a")];

  function showCurrentStep() {
    const current = links.find((link) => link.hash === location.hash) ?? links[0];
    for (const link of links) {
      if (link === current) {
        link.setAttribute("aria-current", "step");
      } else {
        link.removeAttribute("aria-current");
      }
    }
  }

  window.addEventListener("hashchange", showCurrentStep);
  showCurrentStep();
})();
