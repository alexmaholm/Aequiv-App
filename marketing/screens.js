/*
 * On phones the four screens scroll sideways. The dots under them show which one is in view and
 * jump to a screen when pressed. On wider screens the row is a grid and the dots stay hidden.
 */
(() => {
  const list = document.querySelector(".screens");
  const dots = document.querySelector(".dots");
  if (!list || !dots || !("IntersectionObserver" in window)) return;

  const items = [...list.children];
  const buttons = [...dots.querySelectorAll("button")];
  dots.hidden = false;

  const mark = (i) =>
    buttons.forEach((b, j) => b.setAttribute("aria-current", j === i ? "true" : "false"));
  mark(0);

  buttons.forEach((b, i) =>
    b.addEventListener("click", () => {
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      list.scrollTo({
        left: items[i].offsetLeft - list.offsetLeft - 24,
        behavior: reduce ? "auto" : "smooth",
      });
    }),
  );

  const seen = new IntersectionObserver(
    (entries) => {
      for (const e of entries) if (e.isIntersecting) mark(items.indexOf(e.target));
    },
    { root: list, threshold: 0.6 },
  );
  for (const item of items) seen.observe(item);
})();
