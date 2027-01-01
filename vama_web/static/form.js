// Hides an error message once that part of the form is filled in again, and
// keeps the two ways to give a place apart. The server checks everything again
// when the form is sent.
(() => {
  const form = document.querySelector("form.birth");
  const town = document.getElementById("place-text");
  const townId = document.getElementById("place-id");
  const latitude = document.getElementById("latitude");
  const longitude = document.getElementById("longitude");

  // Takes a marked part of the form, such as the date, and unmarks it.
  const clearError = (part) => {
    if (!part.classList.contains("has-error")) return;
    part.classList.remove("has-error", "no-ampm");
    const message = part.querySelector(":scope > .error");
    part.querySelectorAll("[aria-invalid]").forEach((element) => {
      element.removeAttribute("aria-invalid");
    });
    // Screen readers should read the hint again, or nothing if there is none.
    const hint = part.querySelector(":scope > .hint");
    const described = form.querySelectorAll(`[aria-describedby="${message.id}"]`);
    described.forEach((element) => {
      if (hint) element.setAttribute("aria-describedby", hint.id);
      else element.removeAttribute("aria-describedby");
    });
    if (part.getAttribute("aria-describedby") === message.id) {
      part.removeAttribute("aria-describedby");
    }
    // Hidden, not removed, so that the fields below do not jump up.
    message.classList.add("cleared");
  };

  // Takes a part of the form. Gives true if nothing in its row is missing, so
  // a date needs its day, month and year. A year needs all four digits. A time
  // needs AM or PM.
  const isFilled = (part) => {
    const radios = [...part.querySelectorAll(":scope > .row input[type=radio]")];
    if (radios.length && !radios.some((radio) => radio.checked)) return false;
    const fields = part.querySelectorAll(":scope > .row input:not([type=radio]), :scope > .row select");
    return [...fields].every((field) => {
      if (field.name === "year") return field.value.trim().length === 4;
      if (field.type === "checkbox") return field.checked;
      return field.value.trim() !== "";
    });
  };

  // Takes a selector and removes the choices that no longer fit.
  const removeChoices = (selector) => {
    form.querySelectorAll(selector).forEach((choice) => choice.remove());
  };

  const forgetCoordinates = () => {
    if (!latitude) return; // a form that only asks for a town
    latitude.value = "";
    longitude.value = "";
    removeChoices(".clock-choice");
    clearError(form.querySelector(".coordinates"));
  };

  const forgetTown = () => {
    town.value = "";
    townId.value = "";
    removeChoices(".place-choice");
  };

  const onEdit = (event) => {
    const edited = event.target;

    // Only one way to give the place counts, and the latest one wins.
    if (edited === town) {
      removeChoices(".place-choice");
      if (town.value.trim()) forgetCoordinates();
    }
    if (edited === townId || edited.name === "place_choice") forgetCoordinates();
    if (edited === latitude || edited === longitude) {
      removeChoices(".clock-choice");
      if (edited.value.trim()) forgetTown();
    }

    // Coordinates sit inside the place part, so editing them can clear both.
    let part = edited.closest(".has-error");
    while (part) {
      if (isFilled(part)) clearError(part);
      part = part.parentElement.closest(".has-error");
    }
    if (!form.querySelector(".has-error")) {
      document.getElementById("form-error")?.classList.add("cleared");
    }
  };

  // Once, when somebody begins to type: the daily totals count how many begin
  // a birth form (counts.py). What is typed is not sent.
  const tellBegin = () => {
    const body = new URLSearchParams({ path: location.pathname });
    ["csrf_token", "ref"].forEach((name) => {
      const field = form.elements[name];
      if (field) body.set(name, field.value);
    });
    fetch("/form-begun", { method: "POST", body, keepalive: true }).catch(() => {});
  };

  form.addEventListener("input", tellBegin, { once: true });
  form.addEventListener("input", onEdit);
  form.addEventListener("change", onEdit);
})();

// The sky on the first page starts to move once the page is drawn and the
// browser has nothing else to do. Safari has no requestIdleCallback.
const hero = document.querySelector(".hero");
function startSky() {
  hero.classList.add("moving");
}
if (hero) {
  window.addEventListener("load", () => {
    if (window.requestIdleCallback) {
      requestIdleCallback(startSky);
    } else {
      setTimeout(startSky, 300);
    }
  });
}
