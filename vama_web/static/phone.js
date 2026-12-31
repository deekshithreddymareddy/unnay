// Parts below the screen are laid out only when they come near (book.css and
// style.css), so a long page opens fast. A jump over such parts would end many
// screens away from its goal, so before a jump the whole page is laid out.
(() => {
  const jump = (hash) => {
    let goal = null;
    try {
      goal = document.getElementById(decodeURIComponent(hash.slice(1)));
    } catch { /* not a name of a part */ }
    if (goal) document.documentElement.classList.add("whole");
    return goal;
  };
  if (location.hash && jump(location.hash)) {
    // The browser jumps by itself, but only once. A reload or Back keeps the
    // place where the visitor was.
    const how = performance.getEntriesByType("navigation")[0]?.type;
    if (how === "navigate") {
      addEventListener("load", () => jump(location.hash)?.scrollIntoView());
    }
  }
  document.addEventListener("click", (event) => {
    const link = event.target.closest?.("a[href*='#']");
    if (link && link.pathname === location.pathname && link.hash) jump(link.hash);
  });
  addEventListener("hashchange", () => jump(location.hash));
})();

// Long pages are short on a phone: a part with data-fold shows only its heading
// until it is tapped. On the kundli page this is so on every screen for the
// parts in a card of lines (class "lines"), because all of them at once were
// twenty screens. Without this script and on paper every part is open, and on
// wide screens so are all others, so the page itself holds nothing back.
//
// The first child of such a part is its heading. The words in data-fold stand
// beside the heading and say what is inside, such as "3 reports from ₹299".
(() => {
  const phone = matchMedia("(max-width: 39.99rem)").matches;
  const parts = [];
  const set = (part, open) => {
    part.classList.toggle("folded", !open);
    part.querySelector(".fold-button").setAttribute("aria-expanded", String(open));
  };
  // The browser keeps with this visit which parts are open, so that Back
  // leads to the page as it was left.
  const remember = () => {
    const open = parts.flatMap((part, at) => (part.classList.contains("folded") ? [] : [at]));
    history.replaceState({ ...history.state, open }, "");
  };

  for (const part of document.querySelectorAll(phone ? "[data-fold]" : ".lines > [data-fold]")) {
    const heading = part.firstElementChild;
    if (!heading || !/^H[2-4]$/.test(heading.tagName)) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "fold-button";
    const name = document.createElement("span");
    name.append(...heading.childNodes);
    button.append(name);
    if (part.dataset.fold) {
      const note = document.createElement("small");
      note.textContent = part.dataset.fold;
      name.append(" ", note);
    }
    heading.append(button);
    button.addEventListener("click", () => {
      set(part, part.classList.contains("folded"));
      remember();
    });
    parts.push(part);
    set(part, false);
  }
  if (!parts.length) return;

  // Takes a link such as "#dasha". Opens every part around its goal, and gives
  // the goal, or null if the page has none.
  const reveal = (hash) => {
    let goal = null;
    try {
      goal = document.getElementById(decodeURIComponent(hash.slice(1)));
    } catch { /* not a name of a part */ }
    if (!goal) return null;
    let part = goal.closest("[data-fold]");
    while (part) {
      if (parts.includes(part)) set(part, true);
      part = part.parentElement.closest("[data-fold]");
    }
    return goal;
  };

  const before = history.state && history.state.open;
  if (Array.isArray(before)) {
    for (const at of before) if (parts[at]) set(parts[at], true);
  } else if (location.hash) {
    // The parts above got shorter, so the browser has to look again.
    const goal = reveal(location.hash);
    if (goal) goal.scrollIntoView();
  }
  document.addEventListener("click", (event) => {
    const link = event.target.closest && event.target.closest('a[href*="#"]');
    if (link && link.pathname === location.pathname && link.hash) {
      reveal(link.hash);
      remember();
    }
  }, true);
  addEventListener("hashchange", () => reveal(location.hash));
  addEventListener("beforeprint", () => parts.forEach((part) => set(part, true)));
})();
