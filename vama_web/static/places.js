// Birth place suggestions. Without this script the form still works: the
// server offers the matching places after it is sent.
(() => {
  const input = document.getElementById("place-text");
  const hidden = document.getElementById("place-id");
  const list = document.getElementById("place-list");
  const none = document.getElementById("place-none");
  let active = -1;
  let timer = 0;
  let latest = 0;

  input.setAttribute("role", "combobox");
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-controls", "place-list");

  const close = () => {
    list.hidden = true;
    active = -1;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  };
  close();

  const choose = (option) => {
    input.value = option.textContent;
    hidden.value = option.dataset.id;
    // form.js then forgets coordinates typed earlier, with their error.
    hidden.dispatchEvent(new Event("change", { bubbles: true }));
    latest += 1; // ignore answers still on their way
    none.hidden = true;
    close();
  };

  const highlight = (index) => {
    const options = [...list.children];
    active = (index + options.length) % options.length;
    options.forEach((option, i) => {
      option.setAttribute("aria-selected", String(i === active));
    });
    options[active].scrollIntoView({ block: "nearest" });
    input.setAttribute("aria-activedescendant", options[active].id);
  };

  const search = async () => {
    const text = input.value.trim();
    latest += 1;
    const mine = latest;
    if (text.length < 2) {
      close();
      none.hidden = true;
      return;
    }
    let places;
    try {
      const response = await fetch("/places", {
        method: "POST",
        body: new URLSearchParams({ q: text }),
      });
      places = response.ok ? await response.json() : [];
    } catch {
      return; // offline: the server checks the place when the form is sent
    }
    if (mine !== latest || document.activeElement !== input) return;
    if (places.length === 0) {
      // Only a message: it cannot be chosen, so it is not an option.
      close();
      none.hidden = false;
      return;
    }
    none.hidden = true;
    list.replaceChildren(...places.map((place, i) => {
      const option = document.createElement("li");
      option.id = `place-option-${i}`;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", "false");
      option.dataset.id = place.id;
      option.textContent = place.label;
      return option;
    }));
    active = -1;
    input.removeAttribute("aria-activedescendant");
    list.hidden = false;
    input.setAttribute("aria-expanded", "true");
  };

  input.addEventListener("input", () => {
    hidden.value = "";
    clearTimeout(timer);
    timer = setTimeout(search, 150);
  });

  input.addEventListener("keydown", (event) => {
    if (list.hidden) return;
    if (event.key === "ArrowDown") highlight(active + 1);
    else if (event.key === "ArrowUp") highlight(active < 0 ? -1 : active - 1);
    else if (event.key === "Enter" && active >= 0) choose(list.children[active]);
    else if (event.key === "Escape") close();
    else return;
    event.preventDefault();
  });

  // Keep the field focused while a suggestion is being tapped.
  list.addEventListener("mousedown", (event) => event.preventDefault());
  list.addEventListener("click", (event) => {
    const option = event.target.closest("li");
    if (option) choose(option);
  });
  // The message would lie over the fields below.
  input.addEventListener("blur", () => {
    close();
    none.hidden = true;
  });
})();
