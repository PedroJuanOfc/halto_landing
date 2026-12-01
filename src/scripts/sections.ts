// Scroll motion for the sections under the hero. Every section is complete without this
// file; with reduced motion nothing here runs.
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Typing vs talking: the typing side counts up tap by tap, step by step. */
export function startTaps(): void {
  const root = document.querySelector<HTMLElement>("[data-taps]");
  if (!root || reduced()) return;
  const counter = root.querySelector<HTMLElement>("[data-count]");
  const steps = Array.from(root.querySelectorAll<HTMLElement>("[data-step]"));
  const typingDots = steps.flatMap((s) => Array.from(s.querySelectorAll<HTMLElement>(".dots i")));
  const talking = root.querySelector<HTMLElement>(".talking")!;
  const talkingCount = talking.querySelector<HTMLElement>(".count span");
  const keys = new Map(
    Array.from(root.querySelectorAll<HTMLElement>("[data-key]")).map((k) => [k.dataset.key ?? "", k]),
  );
  const waveBars = root.querySelectorAll<HTMLElement>("[data-voice-wave] i");
  // Which key each tap presses: typing "6 0" and "1 0"; the other taps hit the screen.
  const keyFor: Record<number, string[]> = { 3: ["6", "0"], 5: ["1", "0"] };

  gsap.set(steps, { opacity: 0.35 });
  gsap.set(typingDots, { scale: 0.4, opacity: 0.3 });
  if (talkingCount) gsap.set(talkingCount, { opacity: 0, scale: 0.6 });
  if (counter) counter.textContent = "0";

  const tl = gsap.timeline({
    paused: true,
    defaults: { ease: "power2.out" },
  });
  let n = 0;
  gsap.set(waveBars, { scaleY: 0.08 });
  steps.forEach((step, si) => {
    const dots = step.querySelectorAll<HTMLElement>(".dots i");
    tl.to(step, { opacity: 1, duration: 0.2 });
    dots.forEach((dot, di) => {
      const key = keys.get(keyFor[si]?.[di] ?? "");
      tl.to(dot, { scale: 1, opacity: 1, duration: 0.14, ease: "back.out(3)" }).call(() => {
        n += 1;
        if (counter) counter.textContent = String(n);
        if (key) {
          key.classList.add("hit");
          gsap.delayedCall(0.18, () => key.classList.remove("hit"));
        }
      });
      tl.to({}, { duration: 0.08 });
    });
  });
  if (talkingCount) tl.to(talkingCount, { opacity: 1, scale: 1, duration: 0.45, ease: "back.out(2.2)" }, 0.3);
  tl.to(
    waveBars,
    { scaleY: (i, el) => Number(getComputedStyle(el).getPropertyValue("--h")) || 0.5, duration: 0.5, ease: "expo.out", stagger: 0.035 },
    0.4,
  );

  ScrollTrigger.create({
    trigger: root,
    start: "top 60%",
    once: true,
    onEnter: () => tl.play(),
  });
}

/**
 * The drawings. On wide screens the section pins and the drawings take turns as you scroll:
 * plates slide onto the bar and the number climbs, then dumbbells, the machine stack and the
 * pull-up bar. On narrow screens each drawing animates once when it comes in.
 */
export function startEquipment(): void {
  const root = document.querySelector<HTMLElement>("[data-equipment]");
  if (!root || reduced()) return;
  const stages = Array.from(root.querySelectorAll<HTMLElement>("[data-stage]"));

  const mm = gsap.matchMedia();

  mm.add("(min-width: 960px)", () => {
    root.dataset.pinned = "";
    ScrollTrigger.refresh();
    gsap.set(stages.slice(1), { autoAlpha: 0 });

    const tl = gsap.timeline({
      defaults: { ease: "none" },
      scrollTrigger: {
        trigger: root,
        start: "top top",
        end: () => `+=${window.innerHeight * 3.2}`,
        pin: true,
        scrub: 0.6,
        invalidateOnRefresh: true,
      },
    });

    stages.forEach((stage, i) => {
      if (i > 0) {
        tl.to(stages[i - 1], { autoAlpha: 0, y: -24, duration: 0.3 });
        tl.fromTo(stage, { autoAlpha: 0, y: 24 }, { autoAlpha: 1, y: 0, duration: 0.3 }, "<0.1");
      }
      tl.add(stageMotion(stage, true), i === 0 ? 0 : ">-0.05");
      tl.to({}, { duration: 0.35 });
    });

    return () => {
      delete root.dataset.pinned;
      gsap.set(stages, { clearProps: "all" });
    };
  });

  mm.add("(max-width: 959px)", () => {
    stages.forEach((stage) => {
      const motion = stageMotion(stage, false).pause();
      ScrollTrigger.create({ trigger: stage, start: "top 75%", once: true, onEnter: () => motion.play() });
    });
  });
}

function stageMotion(stage: HTMLElement, scrubbed: boolean): gsap.core.Timeline {
  const kind = stage.dataset.kind;
  const value = stage.querySelector<HTMLElement>(".value")!;
  const tl = gsap.timeline({ defaults: { ease: scrubbed ? "power1.out" : "back.out(1.6)" } });
  const end = Number((value.textContent ?? "0").replace(/\./g, "").replace(",", "."));

  if (kind === "barbell") {
    const plates = Array.from(stage.querySelectorAll<SVGGElement>(".d-plate"));
    const orders = [...new Set(plates.map((p) => Number(p.dataset.order)))].sort();
    const counter = { kg: 20 };
    const locale = document.documentElement.lang || "pt-BR";
    const show = () => (value.textContent = Math.round(counter.kg).toLocaleString(locale));
    show();
    tl.call(show, [], 0);
    let running = counter.kg;
    orders.forEach((order, i) => {
      const pair = plates.filter((p) => Number(p.dataset.order) === order);
      const kg = Number(pair[0].querySelector("text")?.textContent?.replace(",", ".") ?? 0) || plateKg(pair[0]);
      pair.forEach((p) => {
        tl.from(p, { x: p.dataset.side === "left" ? -60 : 60, opacity: 0, duration: 0.45 }, i * 0.5);
      });
      running += kg * 2;
      tl.to(counter, { kg: running, duration: 0.45, onUpdate: show, ease: "power1.out" }, i * 0.5);
    });
    tl.call(() => (value.textContent = end.toLocaleString(locale)));
  } else if (kind === "dumbbells") {
    const bells = stage.querySelectorAll<SVGGElement>(".d-dumbbell");
    tl.from(bells, { y: 40, opacity: 0, duration: 0.5, stagger: 0.15 });
  } else if (kind === "machine") {
    const lifted = Array.from(stage.querySelectorAll<SVGRectElement>(".d-stack")).filter(
      (r) => Number(r.dataset.index) <= end,
    );
    tl.from(lifted.reverse(), { fillOpacity: 0.35, fill: "#9AA89C", duration: 0.25, stagger: 0.08 });
    tl.from(stage.querySelector(".d-pin-label"), { opacity: 0, x: -10, duration: 0.3 });
  } else {
    const hang = stage.querySelector(".d-hanging");
    if (hang) tl.from(hang, { y: -40, opacity: 0, duration: 0.6, ease: scrubbed ? "power1.out" : "bounce.out" });
  }
  tl.from(stage.querySelector(".caption"), { opacity: 0, duration: 0.3 }, "<");
  return tl;
}

function plateKg(g: SVGGElement): number {
  const h = Number(g.querySelector("rect")?.getAttribute("height") ?? 0);
  return h >= 80 ? 25 : h >= 76 ? 20 : h >= 64 ? 15 : h >= 54 ? 10 : h >= 42 ? 5 : h >= 32 ? 2.5 : 1.25;
}
