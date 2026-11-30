// The hero demo: a sentence is said out loud, turns into numbers, and the numbers land in
// the phone as a logged set while the plates slide onto the bar.
//
// The page already renders the end state, so without JavaScript or with reduced motion the
// visitor sees the finished set. Here we reset to the start and loop through the sentences
// while the hero is on screen.
import { gsap } from "gsap";
import { barbell, perSide, kgLabel } from "../lib/drawings";
import type { Utterance } from "../lib/content";

type Config = { utterances: Utterance[]; locale: string; perSide: string; bar: string };

export function startHero(): void {
  const stage = document.querySelector<HTMLElement>("[data-hero-stage]");
  if (!stage) return;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  if (reduce.matches) {
    stage.dataset.ready = "true";
    return;
  }

  const cfg = JSON.parse(stage.dataset.config ?? "{}") as Config;
  const q = <T extends Element>(sel: string) => stage.querySelector<T>(sel)!;
  const spoken = q<HTMLElement>("[data-spoken]");
  const exerciseEl = q<HTMLElement>("[data-exercise]");
  const barEl = q<HTMLElement>("[data-bar]");
  const captionEl = q<HTMLElement>("[data-caption]");
  const setsEl = q<HTMLOListElement>("[data-sets]");
  const mic = q<HTMLElement>("[data-mic]");
  const ring = q<HTMLElement>(".ring");
  const micLabel = q<HTMLElement>("[data-mic-label]");
  const waves = stage.querySelectorAll<SVGRectElement>(".mw");

  const fmt = (kg: number) => kgLabel(kg, cfg.locale);
  const caption = (kg: number) => {
    const plates = perSide(kg);
    if (plates.length === 0) return cfg.bar;
    return `${plates.map(fmt).join(" + ")} ${cfg.perSide} · ${cfg.bar}`;
  };
  const numberText = (u: Utterance, kind: "load" | "reps") =>
    kind === "load" ? `${fmt(u.load)} kg` : `× ${u.reps}`;

  let exercise = "";
  let barLoad = 20;
  let visible = true;
  let resume: (() => void) | null = null;

  const wait = (s: number) => new Promise<void>((r) => gsap.delayedCall(s, r));
  const whenVisible = () =>
    visible && !document.hidden ? Promise.resolve() : new Promise<void>((r) => (resume = r));

  function showExercise(name: string) {
    exercise = name;
    exerciseEl.textContent = name;
    barLoad = 20;
    barEl.innerHTML = barbell([], { locale: cfg.locale });
    captionEl.textContent = caption(20);
    setsEl.replaceChildren();
  }

  function renderWords(u: Utterance): HTMLElement[] {
    spoken.replaceChildren();
    return u.words.map((word) => {
      const span = document.createElement("span");
      span.className = "w";
      span.textContent = word.text;
      if (word.num) span.dataset.num = word.num;
      spoken.append(span, " ");
      return span;
    });
  }

  function addRow(u: Utterance): HTMLLIElement {
    const li = document.createElement("li");
    li.className = "set";
    const n = setsEl.children.length + 1;
    li.innerHTML = `<span class="set-n">${n}</span><span class="set-v">${fmt(u.load)} kg × ${u.reps}</span><span class="set-ok">✓</span>`;
    setsEl.append(li);
    return li;
  }

  function loadBar(kg: number): gsap.core.Timeline {
    const tl = gsap.timeline();
    if (kg === barLoad) {
      tl.fromTo(barEl, { scale: 1 }, { scale: 1.04, duration: 0.14, yoyo: true, repeat: 1, ease: "power2.out" });
      return tl;
    }
    barLoad = kg;
    barEl.innerHTML = barbell(perSide(kg), { locale: cfg.locale });
    captionEl.textContent = caption(kg);
    const plates = barEl.querySelectorAll<SVGGElement>(".d-plate");
    plates.forEach((p) => {
      const order = Number(p.dataset.order);
      const from = p.dataset.side === "left" ? -36 : 36;
      tl.from(p, { x: from, opacity: 0, duration: 0.42, ease: "back.out(1.6)" }, order * 0.12);
    });
    tl.from(captionEl, { opacity: 0, duration: 0.3 }, 0.1);
    return tl;
  }

  async function say(u: Utterance) {
    if (u.exercise !== exercise) {
      await gsap.to([exerciseEl, barEl, captionEl, setsEl], { opacity: 0, duration: 0.2 });
      showExercise(u.exercise);
      await gsap.to([exerciseEl, barEl, captionEl, setsEl], { opacity: 1, duration: 0.25 });
    }

    const words = renderWords(u);
    gsap.set(words, { opacity: 0, y: 18, "--w": 62 });

    // Hold the button.
    micLabel.textContent = micLabel.dataset.listening ?? "";
    gsap.to(mic, { scale: 0.92, duration: 0.15, ease: "power2.out" });
    const ringTween = gsap.fromTo(
      ring,
      { opacity: 0.9, scale: 0.85 },
      { opacity: 0.35, scale: 1.18, duration: 0.5, repeat: -1, yoyo: true, ease: "sine.inOut" },
    );
    const waveTweens = Array.from(waves).map((w, i) =>
      gsap.to(w, {
        scaleY: () => 0.5 + Math.random() * 1.1,
        duration: 0.12 + i * 0.03,
        repeat: -1,
        repeatRefresh: true,
        yoyo: true,
        ease: "sine.inOut",
      }),
    );

    // Each word arrives at the width of the volume it was said at.
    const talk = gsap.timeline();
    words.forEach((w, i) => {
      const peak = 80 + Math.random() * 45;
      talk.to(w, { opacity: 1, y: 0, duration: 0.3, ease: "power3.out" }, i * 0.3);
      talk.to(w, { "--w": peak, duration: 0.18, ease: "power2.out" }, i * 0.3);
      talk.to(w, { "--w": 62, duration: 0.42, ease: "power2.inOut" }, i * 0.3 + 0.18);
    });
    await talk;
    await wait(0.15);

    // Let go.
    ringTween.kill();
    waveTweens.forEach((t) => t.kill());
    gsap.to(ring, { opacity: 0, duration: 0.2 });
    gsap.to(waves, { scaleY: 1, duration: 0.2 });
    gsap.to(mic, { scale: 1, duration: 0.3, ease: "back.out(2)" });
    micLabel.textContent = micLabel.dataset.hold ?? "";
    await wait(0.25);

    // The words that carry numbers turn into numbers; the rest fades back.
    const nums = words.filter((w) => w.dataset.num);
    const rest = words.filter((w) => !w.dataset.num);
    gsap.to(rest, { opacity: 0.3, duration: 0.3 });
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
    fly.to(rest, { opacity: 0, duration: 0.3 }, 0);
    fly.fromTo(
      row,
      { opacity: 0, y: 10, backgroundColor: "rgba(204,252,79,0.35)" },
      { opacity: 1, y: 0, backgroundColor: "#0A4227", duration: 0.6, ease: "power2.out" },
      0.42,
    );
    fly.add(loadBar(u.load), 0.5);
    await fly;
    await wait(1.5);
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
  showExercise(cfg.utterances[0].exercise);
  spoken.replaceChildren();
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

  gsap.delayedCall(0.8, () => void loop());
}
