let active;
let timer;

function hide() {
  clearTimeout(timer);
  if (active) active.hidden = true;
  active = null;
}

for (const button of document.querySelectorAll("button.term")) {
  const tip = document.getElementById(button.getAttribute("aria-describedby"));
  function show() {
    hide();
    active = tip;
    tip.hidden = false;
    const rect = button.getBoundingClientRect();
    const left = rect.left + (rect.width - tip.offsetWidth) / 2;
    tip.style.left = Math.max(12, Math.min(left, document.documentElement.clientWidth - tip.offsetWidth - 12)) + "px";
    const above = rect.top - tip.offsetHeight - 6;
    tip.style.top = (above >= 8 ? above : rect.bottom + 6) + "px";
  }
  button.addEventListener("focus", show);
  button.addEventListener("click", show);
  button.addEventListener("blur", hide);
  button.addEventListener("pointerenter", event => {
    if (event.pointerType === "mouse") show();
  });
  button.addEventListener("pointerleave", event => {
    if (event.pointerType === "mouse" && !button.matches(":focus-visible")) {
      timer = setTimeout(hide, 200);
    }
  });
  tip.addEventListener("pointerenter", () => clearTimeout(timer));
  tip.addEventListener("pointerleave", hide);
}

document.addEventListener("keydown", event => {
  if (event.key === "Escape") hide();
});
document.addEventListener("pointerdown", event => {
  if (!event.target.closest(".term, [role=tooltip]")) hide();
});
window.addEventListener("scroll", hide, true);
window.addEventListener("resize", hide);
