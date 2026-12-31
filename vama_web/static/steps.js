// A birth form in three short steps: the date first, then the time, then the
// place and the button that sends it. On a phone the whole form is longer than
// the screen, so a visitor saw many fields and no button. What is filled in
// stays in sight and can be changed. Without this script the form is complete
// from the start.
(() => {
  const form = document.querySelector("form.stepwise");
  const parts = [...form.querySelectorAll(":scope > fieldset, :scope > .field")];
  const send = form.querySelector(":scope > button[type=submit]");
  const atTheEnd = [form.querySelector(":scope > .free-here"), send];
  // The words of the button that opens a part, and what is said if the part
  // before it is not complete.
  const words = [
    { next: "", missing: "Please fill in day, month and year." },
    { next: "Next: time of birth", missing: "Please fill in hour and minutes." },
    { next: "Next: place of birth", missing: "" },
  ];
  // A form that comes back with something in it stays complete.
  if (parts.length !== words.length || document.getElementById("place-text").value) return;

  let open = 0; // the last part that can be seen
  const next = document.createElement("button");
  next.type = "button";
  next.className = "button";
  const count = document.createElement("p");
  count.className = "hint step-count";
  send.before(next, count);

  // Shows the parts up to the open one.
  const show = () => {
    const isLast = open === parts.length - 1;
    parts.forEach((part, i) => { part.hidden = i > open; });
    atTheEnd.forEach((element) => { element.hidden = !isLast; });
    next.hidden = isLast;
    count.textContent = isLast ? "Last step" : `Step ${open + 1} of ${parts.length}`;
    if (!isLast) next.textContent = words[open + 1].next;
  };

  // Takes a part. Gives its first field that is still empty, or undefined. A
  // year needs all four digits.
  const firstEmpty = (part) => {
    const radios = [...part.querySelectorAll("input[type=radio]")];
    const field = [...part.querySelectorAll("input:not([type=radio]), select")].find((one) => (
      one.name === "year" ? !/^\d{4}$/.test(one.value.trim()) : !one.value.trim()
    ));
    return field || (radios.some((one) => one.checked) ? undefined : radios[0]);
  };

  // Marks a part like the server does. form.js takes the mark away again.
  const complain = (part, field) => {
    const message = part.querySelector(":scope > .error");
    const isHalf = field.type === "radio"; // only AM or PM is missing
    message.textContent = isHalf ? "Choose AM or PM." : words[open].missing;
    message.classList.remove("cleared");
    part.classList.add("has-error");
    part.classList.toggle("no-ampm", isHalf);
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", message.id);
    field.focus();
  };

  const goOn = () => {
    const part = parts[open];
    const field = firstEmpty(part);
    if (field) {
      complain(part, field);
      return;
    }
    open += 1;
    show();
    parts[open].querySelector("input").focus();
    parts[open].scrollIntoView({ block: "center" });
  };

  next.addEventListener("click", goOn);
  // The Enter key in a field sends the form, also while a step is open.
  form.addEventListener("submit", (event) => {
    if (open === parts.length - 1) return;
    event.preventDefault();
    goOn();
  });
  show();
})();
