/*
 * On phones the four screens scroll sideways. The dots under them show which one is in view, so the
 * row reads as four and not as one. On wider screens the row is a grid and the dots stay hidden.
 */
(() => {
  const list = document.querySelector(".screens");
  const dots = document.querySelector(".dots");
  if (!list || !dots || !("IntersectionObserver" in window)) return;

  const items = [...list.children];
  const marks = [...dots.children];
  dots.hidden = false;

  const seen = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          const i = items.indexOf(e.target);
          marks.forEach((m, j) => m.classList.toggle("on", j === i));
        }
      }
    },
    { root: list, threshold: 0.6 },
  );
  for (const item of items) seen.observe(item);
})();
