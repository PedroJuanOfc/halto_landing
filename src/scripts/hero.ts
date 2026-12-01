// The hero demo: a sentence is said out loud, turns into numbers, and the numbers land in
// the phone as a logged set, the way the app does it: the set gets its check, the bar shows
// what was lifted, "Undo" appears with what was heard, a record toast if it's a record, and
// the rest timer starts.
//
// The page already renders the end state, so without JavaScript or with reduced motion the
// visitor sees the finished sets. Here we reset to the start and loop while it's on screen.
import { gsap } from "gsap";
import { barbell, perSide, kgLabel } from "../lib/drawings";
import type { Utterance } from "../lib/content";

type Config = { utterances: Utterance[]; locale: string; perSide: string; bar: string; hold: string };

export function startHero(): void {
  const found = document.querySelector<HTMLElement>("[data-hero-stage]");
  if (!found) return;
  const stage: HTMLElement = found;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    stage.dataset.ready = "true";
    return;
  }

  const cfg = JSON.parse(stage.dataset.config ?? "{}") as Config;
  const q = <T extends Element>(sel: string) => stage.querySelector<T>(sel)!;
  const spoken = q<HTMLElement>("[data-spoken]");
  const exerciseEl = q<HTMLElement>("[data-exercise]");
  const countEl = q<HTMLElement>("[data-count]");
  const targetEl = q<HTMLElement>("[data-target]");
  const lastEl = q<HTMLElement>("[data-last]");
  const barEl = q<HTMLElement>("[data-bar]");
  const captionEl = q<HTMLElement>("[data-caption]");
  const setsEl = q<HTMLOListElement>("[data-sets]");
  const toast = q<HTMLElement>("[data-toast]");
  const confirm = q<HTMLElement>("[data-confirm]");
  const confirmText = q<HTMLElement>("[data-confirm-text]");
  const hint = q<HTMLElement>("[data-hint]");
  const mic = q<HTMLElement>("[data-mic]");
  const ring = q<HTMLElement>(".ring");
  const rest = q<HTMLElement>("[data-rest]");
  const restTime = q<HTMLElement>("[data-rest-time]");
  const restArc = q<SVGCircleElement>("[data-rest-arc]");
  const phone = q<HTMLElement>("[data-phone]");
  const waveBars = Array.from(stage.querySelectorAll<HTMLElement>("[data-wave] i"));
  const tryBtn = q<HTMLButtonElement>("[data-try]");
  const hero = stage.closest("section") ?? stage;

  const fmt = (kg: number) => kgLabel(kg, cfg.locale);
  const caption = (kg: number) => {
    const plates = perSide(kg);
    return plates.length ? `${plates.map(fmt).join(" + ")} ${cfg.perSide} · ${cfg.bar}` : cfg.bar;
  };
  const numberText = (u: Utterance, kind: "load" | "reps") =>
    kind === "load" ? `${fmt(u.load)} kg` : `× ${u.reps}`;

  let exercise = "";
  let barLoad = 0;
  let visible = true;
  let resume: (() => void) | null = null;
  let restClock: gsap.core.Tween | null = null;

  const wait = (s: number) => new Promise<void>((r) => gsap.delayedCall(s, r));

  // The visitor can ask for the next set: it cuts the pause between sets short, or queues
  // up if a set is being said right now.
  let skip: (() => void) | null = null;
  let queued = false;
  const pause = (s: number) =>
    queued
      ? ((queued = false), Promise.resolve())
      : new Promise<void>((r) => {
          const call = gsap.delayedCall(s, done);
          function done() {
            call.kill();
            skip = null;
            r();
          }
          skip = done;
        });
  const next = () => {
    if (skip) skip();
    else queued = true;
  };
  tryBtn.addEventListener("click", next);
  mic.addEventListener("pointerdown", next);
  const whenVisible = () =>
    visible && !document.hidden ? Promise.resolve() : new Promise<void>((r) => (resume = r));

  function drawBar(kg: number) {
    barLoad = kg;
    barEl.innerHTML = barbell(perSide(kg), { locale: cfg.locale });
    captionEl.textContent = caption(kg);
  }

  function showExercise(u: Utterance) {
    exercise = u.exercise;
    exerciseEl.textContent = u.exercise;
    countEl.textContent = "0/4";
    targetEl.textContent = `${fmt(u.target.load)} kg × ${u.target.reps}`;
    lastEl.textContent = u.lastTime;
    hint.textContent = `${cfg.hold} ${u.exercise}`;
    drawBar(u.target.load);
    setsEl.replaceChildren();
  }

  /** All words go in at once, invisible, so the line breaks are fixed before any shows. */
  function renderWords(u: Utterance): { words: HTMLElement[]; quotes: HTMLElement[] } {
    const quote = (text: string) => {
      const q = document.createElement("span");
      q.className = "q";
      q.textContent = text;
      return q;
    };
    const open = quote("“");
    const close = quote("”");
    spoken.replaceChildren(open);
    const words = u.words.map((word, i) => {
      const span = document.createElement("span");
      span.className = "w";
      span.textContent = word.text;
      if (word.num) span.dataset.num = word.num;
      spoken.append(span);
      if (i < u.words.length - 1) spoken.append(" ");
      return span;
    });
    spoken.append(close);
    return { words, quotes: [open, close] };
  }

  function addRow(u: Utterance): HTMLLIElement {
    const li = document.createElement("li");
    li.className = "set";
    const n = setsEl.children.length + 1;
    li.innerHTML = `<span class="set-n">${n}</span><span class="set-v">${fmt(u.load)} kg × ${u.reps}</span><span class="set-ok">✓</span>`;
    setsEl.append(li);
    return li;
  }

  /** Slides the plates of a new load onto the bar, inner plate first. */
  function loadBar(kg: number): gsap.core.Timeline {
    const tl = gsap.timeline();
    if (kg === barLoad) {
      tl.fromTo(barEl, { scale: 1 }, { scale: 1.04, duration: 0.14, yoyo: true, repeat: 1, ease: "power2.out" });
      return tl;
    }
    drawBar(kg);
    barEl.querySelectorAll<SVGGElement>(".d-plate").forEach((p) => {
      const from = p.dataset.side === "left" ? -36 : 36;
      tl.from(p, { x: from, opacity: 0, duration: 0.42, ease: "back.out(1.6)" }, Number(p.dataset.order) * 0.12);
    });
    tl.from(captionEl, { opacity: 0, duration: 0.3 }, 0.1);
    return tl;
  }

  function startRest() {
    restClock?.kill();
    const clock = { s: 90 };
    gsap.set(rest, { opacity: 1 });
    gsap.set(restArc, { strokeDashoffset: 0, opacity: 1 });
    restTime.textContent = "1:30";
    restClock = gsap.to(clock, {
      s: 84,
      duration: 6,
      ease: "none",
      onUpdate: () => {
        const s = Math.ceil(clock.s);
        restTime.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
        restArc.style.strokeDashoffset = String(((90 - clock.s) / 90) * 100);
      },
    });
  }

  function stopRest() {
    restClock?.kill();
    gsap.to([rest, restArc], { opacity: 0, duration: 0.2 });
  }

  async function say(u: Utterance) {
    if (u.exercise !== exercise) {
      const card = [exerciseEl, countEl, targetEl, lastEl, barEl, captionEl, setsEl, hint];
      await gsap.to(card, { opacity: 0, duration: 0.2 });
      showExercise(u);
      await gsap.to(card, { opacity: 1, duration: 0.25 });
    }

    const { words, quotes } = renderWords(u);
    gsap.set([...quotes, ...words], { opacity: 0, y: 10 });

    // Hold the button: the rest timer gives way to the microphone.
    stopRest();
    gsap.to(confirm, { opacity: 0, y: 6, duration: 0.2 });
    gsap.to(mic, { scale: 0.92, duration: 0.15, ease: "power2.out" });
    stage.dataset.listening = "";
    const waveTween = gsap.to(waveBars, {
      scaleY: () => 0.25 + Math.random() * 0.75,
      duration: 0.11,
      ease: "sine.inOut",
      repeat: -1,
      yoyo: true,
      repeatRefresh: true,
      stagger: { each: 0.02, from: "center" },
    });
    const ringTween = gsap.fromTo(
      ring,
      { opacity: 0.9, scale: 0.9 },
      { opacity: 0.3, scale: 1.2, duration: 0.5, repeat: -1, yoyo: true, ease: "sine.inOut" },
    );

    // Live captions: each word shows up in its final place as it's said.
    const talk = gsap.timeline();
    talk.to(quotes[0], { opacity: 1, y: 0, duration: 0.25, ease: "power3.out" }, 0);
    words.forEach((w, i) => {
      talk.to(w, { opacity: 1, y: 0, duration: 0.3, ease: "power3.out" }, 0.1 + i * 0.32);
    });
    talk.to(quotes[1], { opacity: 1, y: 0, duration: 0.25, ease: "power3.out" }, ">-0.15");
    await talk;
    await wait(0.15);

    // Let go.
    ringTween.kill();
    waveTween.kill();
    delete stage.dataset.listening;
    gsap.to(ring, { opacity: 0, duration: 0.2 });
    gsap.to(mic, { scale: 1, duration: 0.3, ease: "back.out(2)" });
    await wait(0.25);

    // Time to read the whole sentence before anything changes.
    await wait(0.9);

    // The words that carry numbers turn into numbers, each inside the box it already had,
    // so nothing on the line moves; the rest fades back.
    const nums = words.filter((w) => w.dataset.num);
    const others = [...words.filter((w) => !w.dataset.num), ...quotes];
    nums.forEach((w) => {
      w.style.width = `${w.getBoundingClientRect().width}px`;
      w.classList.add("locked");
    });
    gsap.to(others, { opacity: 0.3, duration: 0.3 });
    await gsap.to(nums, { opacity: 0, y: -8, duration: 0.14, ease: "power2.in" });
    nums.forEach((w) => {
      w.textContent = numberText(u, w.dataset.num as "load" | "reps");
      w.classList.add("num");
    });
    await gsap.fromTo(nums, { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.26, ease: "power3.out", stagger: 0.06 });
    await wait(0.45);

    // The numbers fly into the phone and become the set.
    const row = addRow(u);
    gsap.set(row, { opacity: 0 });
    const target = row.querySelector(".set-v")!.getBoundingClientRect();
    const fly = gsap.timeline();
    nums.forEach((w, i) => {
      const r = w.getBoundingClientRect();
      fly.to(
        w,
        {
          x: `+=${target.left + target.width / 2 - (r.left + r.width / 2)}`,
          y: `+=${target.top + target.height / 2 - (r.top + r.height / 2)}`,
          scale: 0.25,
          opacity: 0,
          duration: 0.55,
          ease: "power3.in",
        },
        i * 0.05,
      );
    });
    fly.to(others, { opacity: 0, duration: 0.3 }, 0);
    fly.fromTo(
      row,
      { opacity: 0, y: 10, backgroundColor: "rgba(204,252,79,0.35)" },
      { opacity: 1, y: 0, backgroundColor: "rgba(204,252,79,0)", duration: 0.7, ease: "power2.out" },
      0.42,
    );
    fly.call(() => (countEl.textContent = `${setsEl.children.length}/4`), [], 0.5);
    fly.add(loadBar(u.load), 0.5);
    fly.call(
      () => {
        confirmText.textContent = `“${u.words.map((w) => w.text).join(" ")}”`;
        startRest();
      },
      [],
      0.6,
    );
    fly.fromTo(confirm, { opacity: 0, y: 6 }, { opacity: 1, y: 0, duration: 0.3 }, 0.6);
    if (u.record) {
      fly.call(() => {
        toast.textContent = u.record ?? "";
        toast.hidden = false;
      }, [], 0.7);
      fly.fromTo(toast, { y: -30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.4, ease: "back.out(1.8)" }, 0.7);
      fly.to(toast, { y: -30, opacity: 0, duration: 0.3, ease: "power2.in" }, 2.6);
    }
    await fly;
    await pause(u.record ? 0.6 : 1.5);
  }

  async function loop() {
    let i = 0;
    for (;;) {
      await whenVisible();
      await say(cfg.utterances[i % cfg.utterances.length]);
      i += 1;
    }
  }

  // Reset to the start and go.
  showExercise(cfg.utterances[0]);
  spoken.replaceChildren();
  gsap.set(confirm, { opacity: 0 });
  gsap.set([rest, restArc], { opacity: 0 });
  stage.dataset.ready = "true";

  new IntersectionObserver(
    ([entry]) => {
      visible = entry.isIntersecting;
      if (visible && resume) {
        resume();
        resume = null;
      }
    },
    { threshold: 0.2 },
  ).observe(stage);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && visible && resume) {
      resume();
      resume = null;
    }
  });

  intro().then(() => void loop());
  float();
  tilt();

  /** Title lines rise, the copy follows, the phone settles in from below with its light. */
  function intro(): Promise<void> {
    const tl = gsap.timeline({ defaults: { ease: "expo.out" } });
    tl.to(hero.querySelectorAll("[data-intro-line]"), { y: 0, duration: 1.2, stagger: 0.1 }, 0.1);
    tl.to(hero.querySelectorAll("[data-intro]"), { opacity: 1, duration: 1, stagger: 0.08 }, 0.45);
    tl.fromTo(hero.querySelectorAll("[data-intro]"), { y: 16 }, { y: 0, duration: 1, stagger: 0.08 }, 0.45);
    tl.fromTo(
      phone,
      { opacity: 0, y: 90, rotateX: 18, rotateZ: -2 },
      { opacity: 1, y: 0, rotateX: 0, rotateZ: 0, duration: 1.6 },
      0.3,
    );
    tl.to(stage.querySelectorAll(".glow"), { opacity: 1, duration: 2, ease: "power2.out" }, 0.6);
    tl.fromTo(
      stage.querySelectorAll(".chips > *"),
      { opacity: 0, scale: 0.8 },
      { opacity: 1, scale: 1, duration: 0.9, stagger: 0.12, ease: "back.out(1.7)" },
      1.1,
    );
    return new Promise((r) => tl.call(r, [], 1.2));
  }

  /** The chips drift slowly, each at its own pace. */
  function float() {
    stage.querySelectorAll<HTMLElement>("[data-float]").forEach((el, i) => {
      gsap.to(el, {
        y: i % 2 ? 10 : -10,
        duration: 2.6 + i * 0.5,
        ease: "sine.inOut",
        repeat: -1,
        yoyo: true,
        delay: i * 0.3,
      });
    });
  }

  /** With a mouse, the phone and the chips lean toward the pointer, at different depths. */
  function tilt() {
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    const rx = gsap.quickTo(phone, "rotateX", { duration: 0.8, ease: "power3.out" });
    const ry = gsap.quickTo(phone, "rotateY", { duration: 0.8, ease: "power3.out" });
    const layers = Array.from(stage.querySelectorAll<HTMLElement>("[data-float]")).map((el) => ({
      depth: Number(el.dataset.float),
      x: gsap.quickTo(el, "x", { duration: 1, ease: "power3.out" }),
    }));
    hero.addEventListener("pointermove", (e) => {
      const r = hero.getBoundingClientRect();
      const nx = (e.clientX - r.left) / r.width - 0.5;
      const ny = (e.clientY - r.top) / r.height - 0.5;
      ry(nx * 10);
      rx(-ny * 8);
      layers.forEach((l) => l.x(nx * 24 * l.depth));
    });
    hero.addEventListener("pointerleave", () => {
      rx(0);
      ry(0);
      layers.forEach((l) => l.x(0));
    });
  }
}
