// Explained words in a report. Without this script a tap or the Enter key opens
// the note at the bottom of the screen. This script adds two things for a mouse:
// the note opens when the word is pointed at, and it lies next to the word.
(() => {
  if (!HTMLElement.prototype.showPopover) return;
  const wide = matchMedia("(min-width: 40rem)");
  const gap = 8;
  let closing = 0;
  let opener = null;  // the word whose note was opened last
  let seen = false;  // whether that word has been on the screen since

  // Takes a word and its note. Puts the note under the word, or above it.
  const place = (word, note) => {
    if (!wide.matches) {
      note.removeAttribute("style");
      return;
    }
    const at = word.getBoundingClientRect();
    const left = Math.min(at.left, innerWidth - note.offsetWidth - gap);
    let top = at.bottom + gap;
    if (top + note.offsetHeight > innerHeight) {
      top = at.top - note.offsetHeight - gap;
    }
    note.style.inset = "auto";
    note.style.margin = "0";
    note.style.left = `${Math.max(left, gap)}px`;
    note.style.top = `${Math.max(top, gap)}px`;
  };

  // Closes a note a moment later, so that the mouse can move onto it.
  const closeSoon = (note) => {
    closing = setTimeout(() => {
      if (note.matches(":popover-open")) note.hidePopover();
    }, 250);
  };

  document.querySelectorAll(".term").forEach((word) => {
    const note = document.getElementById(word.getAttribute("popovertarget"));
    // A click is handled by the browser, after which the note gets its place.
    word.addEventListener("click", () => {
      opener = word;
      seen = false;
      requestAnimationFrame(() => place(word, note));
    });
    word.addEventListener("pointerenter", (event) => {
      if (event.pointerType !== "mouse") return;
      clearTimeout(closing);
      if (note.matches(":popover-open")) return;
      opener = word;
      seen = true;
      note.showPopover();
      place(word, note);
    });
    word.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "mouse") closeSoon(note);
    });
  });
  document.querySelectorAll(".word-note").forEach((note) => {
    note.addEventListener("pointerenter", () => clearTimeout(closing));
    note.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "mouse") closeSoon(note);
    });
  });
  // While the page moves, the note stays next to its word. It closes when the word
  // has left the screen. The Tab key also moves the page, so it must not close then:
  // with a quick Enter the note is open before its word has come onto the screen.
  addEventListener("scroll", () => {
    const note = document.querySelector(".word-note:popover-open");
    if (!note || !wide.matches || !opener) return;
    const at = opener.getBoundingClientRect();
    if (at.bottom < 0 || at.top > innerHeight) {
      if (seen) note.hidePopover();
      return;
    }
    seen = true;
    place(opener, note);
  }, { passive: true });
})();
