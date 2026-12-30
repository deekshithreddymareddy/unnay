// "Share my chart": opens the phone's own share menu with the picture. Where a
// browser has no such menu, the link downloads the picture, as without this
// script.
(() => {
  document.querySelectorAll("a[data-share]").forEach((link) => {
    let busy = false;
    link.addEventListener("click", async (event) => {
      if (!navigator.canShare) return;
      event.preventDefault();
      if (busy) return;
      busy = true;
      try {
        const answer = await fetch(link.href);
        if (!answer.ok) throw new Error("no picture");
        const picture = new File([await answer.blob()], "my-chart.png", { type: "image/png" });
        if (!navigator.canShare({ files: [picture] })) throw new Error("no files");
        await navigator.share({ files: [picture] });
      } catch (error) {
        // "AbortError": the person closed the menu. That is not a fault.
        if (error.name !== "AbortError") location.href = link.href;
      }
      busy = false;
    });
  });
})();
