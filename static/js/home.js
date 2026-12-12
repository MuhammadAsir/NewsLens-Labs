// Home (DESIGN.md step 10): approximate word count (the server decides) and Enter to submit. A word has at least one
// Bengali letter, so "১২৩ ৪৫৬" is 0, as on the server (only ঽ U+09BD and U+0980 differ from predictor/validators.py).
(function () {
  const form = document.querySelector("[data-article-form]");
  if (!form) return;
  const box = form.querySelector("textarea"), out = form.querySelector("[data-word-count]"), button = form.querySelector("[data-submit]");
  const touch = matchMedia("(pointer: coarse)"), piece = /[ঀ-৿‌‍]+/g, letter = /(?=\p{Script=Bengali})\p{L}/u;
  let sending = false;
  const busy = (on) => { sending = on; button.disabled = on; button.setAttribute("aria-label", on ? "Classifying…" : "Classify"); };
  const count = () => { const n = (box.value.normalize("NFC").match(piece) || []).filter((w) => letter.test(w)).length; out.textContent = n + (n === 1 ? " Bangla word" : " Bangla words"); };
  box.addEventListener("input", count);
  box.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || e.shiftKey || e.isComposing || e.keyCode === 229) return;  // 229: an IME is still composing
    if (touch.matches && !(e.ctrlKey || e.metaKey)) return;  // phone keyboard: Enter is a new line
    e.preventDefault(); form.requestSubmit();
  });
  form.addEventListener("submit", (e) => { if (sending) return e.preventDefault(); busy(true); out.textContent = "Classifying…"; });  // no second prediction
  addEventListener("pageshow", () => { busy(false); count(); });  // back from bfcache: the button works again
  count();
})();
