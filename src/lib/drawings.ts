// SVG versions of the app's equipment drawings (formwise ios/Formwise/Views/EquipmentFigure.swift).
// Same sizes and colors as the app, so the site and the app draw the same plates.
// Every function returns an SVG string; the page renders them on the server and the
// animation code builds new ones in the browser with the same functions.

export const colors = {
  ground: "#03301A",
  bar: "#9AA89C",
  lime: "#CCFC4F",
  cream: "#FBF5E9",
  plateLight: "#85B000",
  plateSmall: "#33A6A0",
};

export type Plate = { kg: number; width: number; height: number; color: string };

export function plate(kg: number): Plate {
  const [width, height] =
    kg >= 25 ? [20, 80]
    : kg >= 20 ? [19, 76]
    : kg >= 15 ? [16, 64]
    : kg >= 10 ? [14, 54]
    : kg >= 5 ? [11, 42]
    : kg >= 2.5 ? [8, 32]
    : [6, 26];
  const color =
    kg >= 20 ? colors.lime : kg >= 10 ? colors.cream : kg >= 5 ? colors.plateLight : colors.plateSmall;
  return { kg, width, height, color };
}

/** Plates per side for a barbell load, heaviest first (the app's greedy split). */
export function perSide(totalKg: number, barKg = 20): number[] {
  const available = [25, 20, 15, 10, 5, 2.5, 1.25];
  let rest = (totalKg - barKg) / 2;
  const plates: number[] = [];
  for (const kg of available) {
    while (rest >= kg - 1e-9) {
      plates.push(kg);
      rest -= kg;
    }
  }
  return plates;
}

export function kgLabel(kg: number, locale = "pt-BR"): string {
  return kg.toLocaleString(locale, { maximumFractionDigits: 2 });
}

const H = 84; // drawing height, as in the app
const CY = H / 2;

function rect(x: number, y: number, w: number, h: number, r: number, fill: string, extra = ""): string {
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"${extra}/>`;
}

function plateLabel(p: Plate, cx: number, locale: string): string {
  if (p.width < 14) return "";
  return `<text x="${cx}" y="${CY}" text-anchor="middle" dominant-baseline="central" class="d-plate-label" fill="${colors.ground}">${kgLabel(p.kg, locale)}</text>`;
}

/**
 * A barbell seen from the front. Each plate is a `<g class="d-plate" data-side data-order>`
 * so the animation can slide them on from the sleeve's end, inner plate first.
 */
export function barbell(plates: number[], opts: { width?: number; locale?: string } = {}): string {
  const W = opts.width ?? 300;
  const locale = opts.locale ?? "pt-BR";
  const parts: string[] = [];
  parts.push(rect(0, CY - 3, W, 6, 3, colors.bar));
  parts.push(rect(0, CY - 5, 10, 10, 0, colors.bar));
  parts.push(rect(W - 10, CY - 5, 10, 10, 0, colors.bar));
  const items = plates.map(plate);
  const groupWidth = items.reduce((s, p) => s + p.width, 0) + Math.max(items.length - 1, 0) * 2;

  // Left side: outer plate first from the sleeve end, so draw reversed.
  let x = 10;
  const left: string[] = [];
  [...items].reverse().forEach((p, i) => {
    const order = items.length - 1 - i;
    left.push(
      `<g class="d-plate" data-side="left" data-order="${order}">${rect(x, CY - p.height / 2, p.width, p.height, 3, p.color)}${plateLabel(p, x + p.width / 2, locale)}</g>`,
    );
    x += p.width + 2;
  });
  const leftCollar = 10 + groupWidth;
  parts.push(rect(leftCollar, CY - 12, 7, 24, 2, colors.bar));

  // Right side: inner plate first from the collar.
  const rightCollar = W - 10 - groupWidth - 7;
  parts.push(rect(rightCollar, CY - 12, 7, 24, 2, colors.bar));
  x = rightCollar + 7;
  const right: string[] = [];
  items.forEach((p, i) => {
    right.push(
      `<g class="d-plate" data-side="right" data-order="${i}">${rect(x, CY - p.height / 2, p.width, p.height, 3, p.color)}${plateLabel(p, x + p.width / 2, locale)}</g>`,
    );
    x += p.width + 2;
  });
  return svg(W, parts.join("") + left.join("") + right.join(""));
}

export function dumbbells(kgEach: number): string {
  const head = Math.min(30 + kgEach * 1.2, 58);
  const one = (x: number) =>
    rect(x, CY - head / 2, 13, head, 4, colors.lime) +
    rect(x + 13, CY - 4, 26, 8, 4, colors.bar) +
    rect(x + 39, CY - head / 2, 13, head, 4, colors.lime);
  const W = 52 * 2 + 22;
  return svg(W, `<g class="d-dumbbell">${one(0)}</g><g class="d-dumbbell">${one(74)}</g>`);
}

/** A weight stack with the pin. Plates above the pin are lifted, the pinned one is lime. */
export function machine(pinned: number): string {
  const count = Math.max(pinned + 3, 11);
  const h = Math.max(H / count - 2, 3);
  const parts: string[] = [];
  for (let i = 1; i <= count; i++) {
    const fill = i === pinned ? colors.lime : i < pinned ? colors.cream : colors.bar;
    const opacity = i === pinned ? 1 : i < pinned ? 0.85 : 0.35;
    parts.push(
      `<rect class="d-stack" data-index="${i}" x="0" y="${(i - 1) * (h + 2)}" width="58" height="${h}" rx="1.5" fill="${fill}" fill-opacity="${opacity}"/>`,
    );
  }
  parts.push(
    `<text class="d-pin-label" x="66" y="${(pinned - 1) * (h + 2) + h / 2}" dominant-baseline="central" fill="${colors.lime}">${pinned}</text>`,
  );
  return svg(92, parts.join(""));
}

export function kettlebell(kg: number, locale = "pt-BR"): string {
  return svg(
    64,
    `<path d="M15 32 A17 17 0 0 1 49 32" fill="none" stroke="${colors.bar}" stroke-width="7" stroke-linecap="round"/>` +
      `<circle cx="32" cy="55" r="29" fill="${colors.lime}"/>` +
      `<text x="32" y="57" text-anchor="middle" dominant-baseline="central" class="d-kb-label" fill="${colors.ground}">${kgLabel(kg, locale)}</text>`,
    90,
  );
}

/** A pull-up bar with a plate hanging from a belt chain (extra load). */
export function pullUp(extraKg: number, locale = "pt-BR"): string {
  const parts = [
    rect(0, 4, 150, 7, 3.5, colors.bar),
    rect(5, 11, 6, 73, 0, colors.bar, ' fill-opacity="0.6"'),
    rect(139, 11, 6, 73, 0, colors.bar, ' fill-opacity="0.6"'),
  ];
  if (extraKg > 0) {
    parts.push(
      `<g class="d-hanging">${rect(74, 19, 2, 10, 0, colors.bar)}<circle cx="75" cy="49" r="20" fill="${colors.lime}"/><circle cx="75" cy="49" r="3.6" fill="${colors.ground}"/><text x="75" y="59" text-anchor="middle" dominant-baseline="central" class="d-hang-label" fill="${colors.ground}">${kgLabel(extraKg, locale)}</text></g>`,
    );
  }
  return svg(150, parts.join(""));
}

function svg(width: number, body: string, height = H): string {
  return `<svg class="drawing" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" aria-hidden="true" focusable="false">${body}</svg>`;
}
