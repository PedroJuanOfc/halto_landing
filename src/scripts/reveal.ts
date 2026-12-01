// One motion system for every page, driven by data attributes:
//   data-reveal[="fade"|"scale"]  rises (or fades, or settles) in once, batched with siblings
//   data-split                    heading lines rise out of a mask, once
//   data-countup="24"             a number counts up from zero when it comes in, once
//   data-parallax="40"            drifts by that many px across the viewport (wide screens)
// Nothing runs with reduced motion, and the CSS only hides things when this script will run.
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

gsap.registerPlugin(ScrollTrigger, SplitText);

const mm = gsap.matchMedia();

mm.add("(prefers-reduced-motion: no-preference)", () => {
  ScrollTrigger.batch("[data-reveal]", {
    start: "top 88%",
    once: true,
    onEnter: (batch) =>
      gsap.to(batch, {
        opacity: 1,
        y: 0,
        scale: 1,
        duration: 1,
        ease: "expo.out",
        stagger: 0.08,
        overwrite: true,
      }),
  });

  document.querySelectorAll<HTMLElement>("[data-split]").forEach((el) => {
    SplitText.create(el, {
      type: "lines",
      mask: "lines",
      linesClass: "split-line",
      autoSplit: true,
      onSplit(self) {
        gsap.set(el, { visibility: "visible" });
        return gsap.from(self.lines, {
          yPercent: 110,
          duration: 1.1,
          ease: "expo.out",
          stagger: 0.09,
          delay: Number(el.dataset.splitDelay ?? 0),
          scrollTrigger: el.hasAttribute("data-split-now") ? undefined : { trigger: el, start: "top 88%", once: true },
        });
      },
    });
  });

  document.querySelectorAll<HTMLElement>("[data-countup]").forEach((el) => {
    const end = Number(el.dataset.countup);
    const final = el.textContent ?? "";
    const locale = document.documentElement.lang || "pt-BR";
    const counter = { n: 0 };
    el.textContent = final.replace(/[\d.,]+/, "0");
    ScrollTrigger.create({
      trigger: el,
      start: "top 90%",
      once: true,
      onEnter: () =>
        gsap.to(counter, {
          n: end,
          duration: 1.6,
          ease: "power3.out",
          onUpdate: () => {
            el.textContent = final.replace(/[\d.,]+/, Math.round(counter.n).toLocaleString(locale));
          },
          onComplete: () => {
            el.textContent = final;
          },
        }),
    });
  });
});

mm.add("(prefers-reduced-motion: no-preference) and (min-width: 900px)", () => {
  document.querySelectorAll<HTMLElement>("[data-parallax]").forEach((el) => {
    const amount = Number(el.dataset.parallax ?? 40);
    gsap.fromTo(
      el,
      { y: amount },
      { y: -amount, ease: "none", scrollTrigger: { trigger: el, start: "top bottom", end: "bottom top", scrub: true } },
    );
  });
});
