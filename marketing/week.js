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
  const PLAY_MS = 4600;

  const range = root.querySelector("input");
  const dayEl = root.querySelector(".day");
  const whatEl = root.querySelector("[data-what]");
  const ticks = [...root.querySelectorAll(".ticks span")];
  const replay = root.querySelector(".replay");
  const hint = root.querySelector("[data-hint]");
  const live = root.querySelector("[data-live]");
  // Screen readers hear the day once it settles, not every step of the playback.
  const announce = (day) => {
    live.textContent = range.getAttribute("aria-valuetext") ?? DAYS[day];
  };

  // The button says what the week is doing: playing, or ready to play again.
  // While the week plays the button stops it on the day shown; otherwise it plays it again.
  let isPlaying = false;
  const playing = (on) => {
    isPlaying = on;
    replay.textContent = on ? "Stoppa" : "Spela upp veckan";
  };

  // The example week repeats, so Monday looks back on last weekend like any other day.
  const tone = (muscle, day) => {
    for (let ago = 0; ago < 2; ago++) {
      if (PLAN[(day - ago + 7) % 7].includes(muscle)) return ago === 0 ? "vila" : "snart";
    }
    return "redo";
  };

  const thumb = (x) => {
    range.value = String(x);
    range.style.setProperty("--p", String(x / 6));
  };

  const paint = (day) => {
    const trained = PLAN[day].map((m) => NAMES[m]);
    const what = trained.length ? trained.join(" och ").toLowerCase() : "";
    dayEl.textContent = DAYS[day];
    whatEl.textContent = what ? `Dagens pass: ${what}` : "Inget pass";
    ticks.forEach((t, i) => {
      t.classList.toggle("on", i === day);
      if (i === day) t.setAttribute("aria-current", "date");
      else t.removeAttribute("aria-current");
    });
    for (const m of Object.keys(NAMES)) {
      const t = tone(m, day);
      for (const el of root.querySelectorAll(`.m[data-m="${m}"]`)) el.dataset.tone = t;
      const li = root.querySelector(`li[data-s="${m}"]`);
      li.dataset.tone = t;
      li.querySelector("span").textContent = LABELS[t];
    }
    const states = Object.keys(NAMES).map(
      (m) => `${NAMES[m]} ${LABELS[tone(m, day)].toLowerCase()}`,
    );
    range.setAttribute("aria-valuetext", `${DAYS[day]}: ${states.join(", ")}`);
  };

  const show = (day) => {
    thumb(day);
    paint(day);
  };

  let timer = 0;
  let frame = 0;
  let seen;

  // Any input from the visitor ends the playback for good, also before it has started.
  const stop = () => {
    seen?.disconnect();
    clearTimeout(timer);
    cancelAnimationFrame(frame);
    if (frame) {
      range.step = "1";
      show(Math.round(Number(range.value)));
    }
    timer = 0;
    frame = 0;
    playing(false);
  };

  // One continuous sweep through the week: slow out of Monday, slow into Sunday.
  const play = () => {
    timer = 0;
    playing(true);
    range.step = "any";
    let start;
    let shown = 0;
    const step = (now) => {
      start ??= now;
      const t = Math.min(1, (now - start) / PLAY_MS);
      const x = 6 * ((1 - Math.cos(Math.PI * t)) / 2);
      thumb(x);
      if (Math.round(x) !== shown) {
        shown = Math.round(x);
        paint(shown);
      }
      frame = t < 1 ? requestAnimationFrame(step) : 0;
      if (!frame) {
        range.step = "1";
        show(6);
        playing(false);
        announce(6);
      }
    };
    frame = requestAnimationFrame(step);
  };

  range.addEventListener("input", () => {
    stop();
    show(Number(range.value));
    announce(Number(range.value));
    hint.hidden = true;
  });
  for (const type of ["pointerdown", "keydown", "focus"]) range.addEventListener(type, stop);
  // A hidden tab must not play the moment unseen: finish it in its resting state.
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && (timer || frame)) {
      stop();
      show(6);
    }
  });

  // Once per visit: coming back from another page shows the resting state.
  let played = false;
  try {
    played = sessionStorage.getItem("week-played") === "1";
  } catch {
    // Storage can be blocked. Then it plays again, which is harmless.
  }

  root.querySelector(".scrub").hidden = false;
  hint.hidden = false;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  // With reduced motion the week never plays; the slider is the way through it.
  replay.hidden = still;
  replay.addEventListener("click", () => {
    const wasPlaying = isPlaying;
    stop();
    if (wasPlaying) return;
    show(0);
    play();
  });
  if (played || still) {
    show(6);
    return;
  }

  // The week starts on Monday and plays the first time the figure is actually in view.
  show(0);
  seen = new IntersectionObserver(
    (entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      seen.disconnect();
      try {
        sessionStorage.setItem("week-played", "1");
      } catch {
        // See above.
      }
      timer = setTimeout(play, 600);
    },
    { threshold: 0.75 },
  );
  seen.observe(root.querySelector(".stage"));
})();
