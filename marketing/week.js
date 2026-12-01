/*
 * The site's one authored moment: a training week plays once and settles in balance, then the
 * visitor can drag through it. The rule is the app's own (recoveryStatus in src/lib/exercises.ts):
 * trained today = rest, one day ago = recovering, two or more = ready.
 * The page is complete without this script: it shows Sunday, with everything ready.
 */
(() => {
  const root = document.querySelector(".week");
  if (!root) return;

  const DAYS = ["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"];
  const PLAN = [["ben"], [], ["bröst", "axlar"], ["armar", "bål"], ["ben"], [], []];
  const NAMES = { axlar: "Axlar", bröst: "Bröst", armar: "Armar", bål: "Bål", ben: "Ben" };
  const LABELS = { vila: "Vila", snart: "Återhämtar", redo: "Redo" };
  const STEP_MS = 520;

  const range = root.querySelector("input");
  const dayEl = root.querySelector(".day");
  const whatEl = root.querySelector("[data-what]");
  const ticks = [...root.querySelectorAll(".ticks span")];

  const tone = (muscle, day) => {
    for (let ago = 0; ago < 2; ago++) {
      if (day - ago >= 0 && PLAN[day - ago].includes(muscle)) return ago === 0 ? "vila" : "snart";
    }
    return "redo";
  };

  const show = (day) => {
    const trained = PLAN[day].map((m) => NAMES[m]);
    const what = trained.length ? trained.join(" och ").toLowerCase() : "";
    range.value = String(day);
    range.style.setProperty("--p", String(day / 6));
    dayEl.textContent = DAYS[day];
    whatEl.textContent = what ? `Pass: ${what}` : "Vila";
    ticks.forEach((t, i) => t.classList.toggle("on", i === day));
    for (const m of Object.keys(NAMES)) {
      const t = tone(m, day);
      root.querySelector(`.m[data-m="${m}"]`).dataset.tone = t;
      const li = root.querySelector(`li[data-s="${m}"]`);
      li.dataset.tone = t;
      li.querySelector("span").textContent = LABELS[t];
    }
    const states = Object.keys(NAMES).map(
      (m) => `${NAMES[m]} ${LABELS[tone(m, day)].toLowerCase()}`,
    );
    range.setAttribute("aria-valuetext", `${DAYS[day]}: ${states.join(", ")}`);
  };

  let timer = 0;
  const stop = () => {
    clearTimeout(timer);
    timer = 0;
  };
  const play = (day) => {
    show(day);
    timer = day < 6 ? setTimeout(play, STEP_MS, day + 1) : 0;
  };

  range.addEventListener("input", () => {
    stop();
    show(Number(range.value));
  });
  for (const type of ["pointerdown", "keydown", "focus"]) range.addEventListener(type, stop);
  // A hidden tab must not play the moment unseen: finish it in its resting state.
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && timer) {
      stop();
      show(6);
    }
  });

  root.querySelector(".scrub").hidden = false;
  show(6);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  // Play once, the first time the figure is actually in view.
  const seen = new IntersectionObserver(
    (entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      seen.disconnect();
      timer = setTimeout(play, 500, 0);
    },
    { threshold: 0.4 },
  );
  seen.observe(root.querySelector(".stage"));
})();
