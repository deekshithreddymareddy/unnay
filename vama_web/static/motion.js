// Starts the drawings and counts up the numbers when they come into view. Every
// page is complete without this script. Nothing moves if the device asks for
// less motion or if "Pause animation" was chosen.
(() => {
  const root = document.documentElement;
  const wish = matchMedia("(prefers-reduced-motion: reduce)");
  const KEY = "still";

  // The choice is kept on this device only. Private windows may refuse that.
  const read = () => {
    try { return localStorage.getItem(KEY) === "yes"; } catch { return false; }
  };
  const keep = (still) => {
    try {
      if (still) localStorage.setItem(KEY, "yes");
      else localStorage.removeItem(KEY);
    } catch { /* the choice then only counts for this page */ }
  };

  for (const part of document.querySelectorAll("[data-motion]")) {
    part.hidden = wish.matches;
  }
  const box = document.getElementById("still");
  const setStill = (still) => {
    root.classList.toggle("still-page", still);
    if (still) root.classList.remove("moves");
  };
  if (box) {
    box.checked = box.checked || read();
    box.addEventListener("change", () => {
      keep(box.checked);
      setStill(box.checked);
    });
  }
  const still = box ? box.checked : read();
  setStill(still);
  if (still || wish.matches || !("IntersectionObserver" in window)) return;

  // Takes an element with a number such as "28" or "7.5". Counts up to it.
  const count = (element) => {
    const text = element.textContent;
    const goal = Number(text);
    if (!Number.isFinite(goal)) return;
    const digits = (text.split(".")[1] || "").length;
    const start = performance.now();
    const step = (now) => {
      const share = Math.min((now - start) / 1100, 1);
      const eased = 1 - (1 - share) ** 3;
      element.textContent = share < 1 ? (goal * eased).toFixed(digits) : text;
      if (share < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };

  const parts = document.querySelectorAll(".scene, .chart-frame, [data-count], .appears");
  const watcher = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      watcher.unobserve(entry.target);
      entry.target.classList.add("seen");
      if (entry.target.hasAttribute("data-count") && root.classList.contains("moves")) {
        count(entry.target);
      }
    }
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });
  root.classList.add("moves");
  for (const part of parts) watcher.observe(part);
  // On paper everything has to be there.
  addEventListener("beforeprint", () => root.classList.remove("moves"));
})();
