// The first minute after paying: makes the PDF ready before it is asked for, and
// hands the file itself to WhatsApp or any other app of the phone. Every button
// is a plain link, so all of it works without this script too.
(() => {
  const seen = (link) => link.offsetParent !== null;
  const wanted = () => [...document.querySelectorAll(".main-action [data-pdf]")].find(seen);

  // The first download of a file is drawn on the server, which takes a second
  // or two. Asking for its head draws it now and loads nothing.
  const getReady = () => {
    const link = wanted();
    if (link) fetch(link.href, { method: "HEAD" }).catch(() => {});
  };
  addEventListener("load", () => setTimeout(getReady, 600));

  // Apps such as Instagram show pages in a window of their own that often
  // cannot open a PDF.
  if (/Instagram|FBAN|FBAV|FB_IAB|Snapchat|; wv\)/.test(navigator.userAgent)) {
    document.querySelectorAll("[data-in-app]").forEach((note) => { note.hidden = false; });
  }

  const send = document.querySelector("[data-send-file]");
  if (!send || !navigator.canShare) return;
  const probe = new File(["%PDF"], "report.pdf", { type: "application/pdf" });
  if (!navigator.canShare({ files: [probe] })) return;
  const words = "Send the PDF";
  let ready = null; // { from, file } once the file is loaded
  let busy = false;
  let failed = false; // then the next tap sends the link of the page

  // While many files are being drawn the server answers 503 and says when to
  // ask again.
  const load = async (address) => {
    for (let round = 0; round < 6; round += 1) {
      const answer = await fetch(address);
      if (answer.ok) return answer.blob();
      if (answer.status !== 503) break;
      const seconds = Number(answer.headers.get("Retry-After")) || 5;
      await new Promise((done) => { setTimeout(done, seconds * 1000); });
    }
    throw new Error("no file");
  };

  send.textContent = words;
  send.addEventListener("click", async (event) => {
    const link = wanted();
    if (!link || failed) { // the link of the page goes to WhatsApp instead
      failed = false;
      send.textContent = words;
      return;
    }
    event.preventDefault();
    if (busy) return;
    busy = true;
    try {
      if (!ready || ready.from !== link.href) {
        send.textContent = "Getting the PDF";
        const data = await load(link.href);
        const name = document.querySelector(".book-cover h1").textContent.trim();
        const file = new File([data], `${name}.pdf`, { type: "application/pdf" });
        ready = { from: link.href, file };
      }
      send.textContent = words;
      await navigator.share({ files: [ready.file] });
    } catch (error) {
      if (error.name === "NotAllowedError" && ready) {
        // Loading took so long that the phone wants another tap.
        send.textContent = "Ready. Tap to send";
      } else {
        // "AbortError": the person closed the menu. That is not a fault.
        // After any other error the page cannot open WhatsApp by itself, as
        // phones allow that only right after a tap. So the next tap does it.
        failed = error.name !== "AbortError";
        send.textContent = failed ? "Send the link instead" : words;
      }
    }
    busy = false;
  });
})();
