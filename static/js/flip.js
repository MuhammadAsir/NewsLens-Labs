// Flip the result page (DESIGN.md step 10). CSS turns the page when .is-flipped is set; this file keeps the state,
// sets aria-pressed, makes the hidden side inert + aria-hidden, and moves focus to the heading of the side now shown.
(function () {
  const flip = document.querySelector("[data-flip]");
  if (!flip) return;
  const front = flip.querySelector('[data-side="front"]'), back = flip.querySelector('[data-side="back"]');
  const toggle = document.querySelector("[data-flip-toggle]"), backButton = flip.querySelector("[data-flip-back]");
  const show = (flipped, moveFocus) => {
    flip.classList.toggle("is-flipped", flipped);
    toggle.setAttribute("aria-pressed", String(flipped));
    for (const [side, hidden] of [[front, flipped], [back, !flipped]]) {
      side.inert = hidden;
      side.setAttribute("aria-hidden", String(hidden));
    }
    if (moveFocus) (flipped ? back : front).querySelector('[tabindex="-1"]').focus();
  };
  flip.classList.add("flip-ready");  // without JS this class is missing: both sides stay one under the other
  toggle.hidden = backButton.hidden = false;
  toggle.addEventListener("click", () => show(!flip.classList.contains("is-flipped"), true));
  backButton.addEventListener("click", () => show(false, true));
  show(false, false);
})();
