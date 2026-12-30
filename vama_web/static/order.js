// Order page extras. Everything needed to get the report works without this.

const CHECK_EVERY = 5000; // milliseconds
// A report is often written in a second. The planets get a moment to line up.
const SHORTEST_SKY = 1800;

// Parts that are only useful with JavaScript.
for (const part of document.querySelectorAll("[data-show]")) {
  part.hidden = false;
}

// --- While a report is written ---------------------------------------------

const paid = document.querySelector("[data-order]");
const start = document.querySelector("form[data-auto]");
const email = document.getElementById("email");

// Opens the order page again, unless an email address is being typed. Then the
// next check tries again.
function openOrder() {
  const typing = email && email === document.activeElement && email.value;
  if (!typing) location.replace(paid.dataset.order);
}

// Looks at the order page in the background. Shows which reports of a bundle
// are ready, and opens the page once nothing is being written any more.
async function checkProgress() {
  let text;
  try {
    const answer = await fetch(paid.dataset.order, { cache: "no-store" });
    if (!answer.ok) return;
    text = await answer.text();
  } catch {
    return; // no connection for a moment
  }
  const page = new DOMParser().parseFromString(text, "text/html");
  if (!page.querySelector("[data-writing]")) {
    openOrder();
    return;
  }
  const shown = paid.querySelector("[data-progress]");
  const fresh = page.querySelector("[data-progress]");
  if (shown && fresh && shown.innerHTML !== fresh.innerHTML) {
    shown.replaceWith(fresh);
  }
}

// Shows the moving sky, or with false the text and the button again.
function showWaiting(waits) {
  start.hidden = waits;
  for (const part of paid.querySelectorAll("[data-next]")) part.hidden = waits;
  paid.querySelector("[data-waiting]").hidden = !waits;
}

// Asks the server to write the report. The answer comes when it is finished.
// The page stays open meanwhile, so a slow report never ends in an error page.
async function startWriting() {
  showWaiting(true);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sky = new Promise((done) => {
    setTimeout(done, calm ? 0 : SHORTEST_SKY);
  });
  try {
    const answer = await fetch(start.action, {
      method: "POST",
      body: new URLSearchParams(new FormData(start)),
      redirect: "manual",
    });
    await sky;
    if (answer.type === "opaqueredirect") {
      openOrder(); // the server leads back to the order page: all is well
    } else if (answer.status < 500) {
      // It was refused. The button does the same and shows the reason.
      clearInterval(timer);
      showWaiting(false);
    }
  } catch {
    // No connection. The next check finds out how far the report is.
  }
}

let timer;
if (start || document.querySelector("[data-writing]")) {
  timer = setInterval(checkProgress, CHECK_EVERY);
}
if (start) startWriting();

// --- While a payment is not finished ----------------------------------------

// The seconds between two looks. A UPI payment is often confirmed within a
// minute. After about half an hour the page stops; a reload looks again.
const PAYMENT_LOOKS = [4, 4, 6, 10, 15, 20, 30, 30].concat(Array(30).fill(60));
const unpaid = document.querySelector("[data-payment]");
let looks = 0;
let looking = false;

// Looks at this page in the background. Opens it again once the payment is
// in another state, but not while a name is being typed.
async function lookForPayment() {
  if (looking || document.hidden) return;
  looking = true;
  try {
    const answer = await fetch(location.pathname, { cache: "no-store" });
    const page = new DOMParser().parseFromString(
      await answer.text(), "text/html",
    );
    const fresh = page.querySelector("[data-payment]");
    const state = fresh ? fresh.dataset.payment : "finished";
    const known = answer.ok && state !== unpaid.dataset.payment;
    const typing = document.activeElement?.matches("input, select, textarea");
    if (known && !typing) location.replace(location.pathname);
  } catch {
    // No connection for a moment. The next look finds out.
  } finally {
    looking = false;
  }
}

// Plans the next look, and the one after it.
function planLook() {
  if (looks >= PAYMENT_LOOKS.length) return;
  setTimeout(async () => {
    await lookForPayment();
    planLook();
  }, PAYMENT_LOOKS[looks] * 1000);
  looks += 1;
}

if (unpaid) {
  planLook();
  // Back from the UPI app or another tab: look at once.
  document.addEventListener("visibilitychange", lookForPayment);
}
// The browser's Back button can show this page as it was before the payment.
addEventListener("pageshow", (event) => {
  if (event.persisted && document.getElementById("pay")) location.reload();
});

// --- Keep your report ------------------------------------------------------

const link = document.getElementById("order-link");
const copy = document.querySelector("[data-copy]");
if (copy && navigator.clipboard) {
  copy.hidden = false;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(link.value);
      copy.textContent = "Link copied";
    } catch {
      link.select();
      copy.textContent = "Copy the marked link";
    }
  });
}

// Puts the typed address into the link that opens the email app.
const emailApp = document.querySelector("[data-email-app]");
if (emailApp) {
  const withoutAddress = emailApp.getAttribute("href").replace("mailto:", "");
  email.addEventListener("input", () => {
    const address = encodeURIComponent(email.value.trim()).replace("%40", "@");
    emailApp.href = `mailto:${address}${withoutAddress}`;
  });
}
