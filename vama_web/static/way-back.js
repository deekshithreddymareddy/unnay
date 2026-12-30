// Someone reads a sample before paying. This leads them back to their own order,
// or to the card of this report on their own kundli, where they can buy it,
// instead of to an empty birth form.
//
// The address is private, so it is never part of a link to the sample. The
// browser keeps it for this tab only and forgets it when the tab is closed.

const NAMES = { order: "Back to my order", kundli: "Back to my kundli" };

const kind = location.pathname.split("/")[1];
try {
  if (kind in NAMES) {
    // A kundli of somebody under 18 has no cards of reports.
    const cards = document.querySelector(".card.paid[id]") !== null;
    const here = { kind, path: location.pathname, cards };
    sessionStorage.setItem("way-back", JSON.stringify(here));
  } else {
    const from = JSON.parse(sessionStorage.getItem("way-back"));
    if (from && from.kind in NAMES) {
      for (const button of document.querySelectorAll("[data-way-back]")) {
        const report = button.dataset.wayBack;
        if (from.cards && report) {
          button.href = `${from.path}#report-${report}`;
        } else {
          button.href = from.path;
          button.textContent = NAMES[from.kind];
        }
      }
      for (const text of document.querySelectorAll("[data-first-time]")) {
        text.hidden = true;
      }
    }
  }
} catch {
  // The browser keeps nothing. The button leads to the birth form.
}
