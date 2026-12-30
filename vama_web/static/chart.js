// Shows a planet's details under the chart when it is tapped, clicked or
// pointed at. Phones never show the small titles that a mouse brings up.
// Without this script the same facts are in the lists on the page.
(() => {
  document.querySelectorAll(".chart-frame:not(.points)").forEach((frame) => {
    const line = document.createElement("p");
    line.className = "planet-details";
    line.setAttribute("role", "status");
    line.textContent = "Tap a planet to see its details.";
    frame.after(line);

    // Takes one drawn planet, marks it and writes its details on the line.
    const show = (planet) => {
      frame.querySelectorAll(".picked").forEach((old) => old.classList.remove("picked"));
      planet.classList.add("picked");
      line.textContent = planet.querySelector("title").textContent;
    };

    frame.querySelectorAll(".graha").forEach((planet) => {
      planet.addEventListener("click", () => show(planet));
      planet.addEventListener("pointerenter", (event) => {
        if (event.pointerType === "mouse") show(planet);
      });
    });
  });
})();
