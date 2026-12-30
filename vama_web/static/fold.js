// Folds the tables of reasons under the free answers on a phone, where they
// fill four screens. One tap on "Why we say this" opens them. Without this
// script, on wide screens and on paper they are open.
if (matchMedia("(max-width: 39.99rem)").matches) {
  const reasons = document.querySelectorAll("details.why");
  const set = (open) => reasons.forEach((one) => { one.open = open; });
  set(false);
  addEventListener("beforeprint", () => set(true));
}
