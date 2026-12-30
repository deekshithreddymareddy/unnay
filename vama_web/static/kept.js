// "Keep on this device": a list of private kundli links in this browser, for
// someone who comes back or makes kundlis for the whole family.
//
// Nothing is kept unless the button is pressed, and the list is never sent to
// us. It holds only the name that was typed and the address of the kundli. The
// pages are complete without this script; the parts it needs are then hidden.
(() => {
  const KEY = "kept-kundlis";
  const MOST = 12;
  const LONGEST_NAME = 30;
  const PATH = /^\/kundli\/[\w-]+$/;

  // Gives the list. Anything that is not an entry of ours is left out.
  const read = () => {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY));
      if (!Array.isArray(saved)) return [];
      return saved.filter((item) => item && typeof item.name === "string"
        && typeof item.path === "string" && PATH.test(item.path)).slice(0, MOST);
    } catch { return []; }
  };
  // Takes the list and keeps it. Gives false if the browser refuses.
  const write = (list) => {
    try {
      if (list.length) localStorage.setItem(KEY, JSON.stringify(list));
      else localStorage.removeItem(KEY);
      return true;
    } catch { return false; }
  };
  const without = (path) => read().filter((item) => item.path !== path);

  // The kundli page: keep it under a name, or take it off the list.
  const box = document.getElementById("keep-here");
  if (box) {
    const { path, name: usualName } = box.dataset;
    const field = box.querySelector("input");
    const [keep, remove] = box.querySelectorAll("button");
    const says = box.querySelector("[role=status]");
    const show = () => {
      const kept = read().find((item) => item.path === path);
      remove.hidden = !kept;
      keep.textContent = kept ? "Change the name" : "Keep on this device";
      if (kept) field.value = kept.name;
      return kept;
    };
    const save = () => {
      const name = field.value.trim().slice(0, LONGEST_NAME) || usualName;
      const others = without(path);
      if (others.length >= MOST) {
        says.textContent = `The list is full: ${MOST} kundlis. Remove one on the first page.`;
      } else if (write([{ name, path }, ...others])) {
        show();
        says.textContent = `Kept as ${name}. You find it on the first page of this site.`;
      } else {
        says.textContent = "This browser does not keep anything. Save the link instead.";
      }
    };
    keep.addEventListener("click", save);
    field.addEventListener("keydown", (event) => {
      if (event.key === "Enter") save();
    });
    remove.addEventListener("click", () => {
      write(without(path));
      field.value = "";
      show();
      says.textContent = "Removed from this device.";
      keep.focus();
    });
    show();
    box.hidden = false;
  }

  // The first page: the list, if there is one.
  const list = document.getElementById("kept");
  if (list) {
    const rows = list.querySelector("ul");
    // Someone who came for one report is led straight to it.
    const part = list.dataset.report ? `#report-${list.dataset.report}` : "";
    const draw = () => {
      const kept = read();
      rows.replaceChildren(...kept.map((item) => {
        const row = document.createElement("li");
        const link = document.createElement("a");
        link.href = item.path + part;
        link.textContent = item.name;
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "text-button";
        remove.textContent = "Remove";
        remove.setAttribute("aria-label", `Remove ${item.name} from this device`);
        remove.addEventListener("click", () => {
          write(without(item.path));
          draw();
          (rows.querySelector("a") || document.querySelector("[name=day]")).focus();
        });
        row.append(link, remove);
        return row;
      }));
      list.hidden = !kept.length;
    };
    draw();
  }

  // The page that says "This kundli is not here".
  if (document.querySelector("[data-kundli-gone]")) write(without(location.pathname));
})();
