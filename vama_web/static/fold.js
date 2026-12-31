// Folds the tables of reasons under the checks of the kundli page: the answer
// comes first, and one tap on "Why we say this" opens the table. Without this
// script and on paper they are open.
{
  const reasons = document.querySelectorAll("details.why");
  const set = (open) => reasons.forEach((one) => { one.open = open; });
  set(false);
  addEventListener("beforeprint", () => set(true));
}
