// Drawings. Each one says its size: without it, Safari stretches them.

const SVG = "http://www.w3.org/2000/svg";

function drawing(width, height, viewBox, ...shapes) {
  const svg = document.createElementNS(SVG, "svg");
  for (const [name, value] of Object.entries({ width, height, viewBox, "aria-hidden": true })) {
    svg.setAttribute(name, value);
  }
  svg.append(...shapes.map(([d, style = {}]) => {
    const path = document.createElementNS(SVG, "path");
    path.setAttribute("d", d);
    Object.assign(path.style, style);
    return path;
  }));
  return svg;
}

const ICONS = {
  calendar: "M4 6h16v14H4zM4 10.5h16M8 3.5V8m8-4.5V8",
  cup: "M7 4h10v5a5 5 0 0 1-10 0zM7 6H3.5q0 5 4 5M17 6h3.5q0 5-4 5M12 14v6m-4 0h8",
  place: "M12 21q-7-7.2-7-11.5a7 7 0 0 1 14 0Q19 13.8 12 21zM9.6 9.6a2.4 2.4 0 1 0 4.8 0a2.4 2.4 0 1 0-4.8 0",
  whistle: "M20.5 5.5V9l-7.2 1.5A5.3 5.3 0 1 1 8.7 7H18zM8.5 10.8a1.7 1.7 0 1 0 0 3.4 1.7 1.7 0 0 0 0-3.4",
  ranking: "M4 20v-6h5v6M9.5 20V7h5v13M15 20v-9h5v9M3 20h18",
};

export const icon = (name) => drawing(20, 20, "0 0 24 24", [ICONS[name]]);

// The AWBB describes shirts in words, such as "bleu et jaune". That is enough to draw them.

const COLOURS = {
  "bleu ciel": "#8fc1e6",
  "bleu clair": "#8fc1e6",
  "bleu marine": "#24365c",
  "bleu foncé": "#24365c",
  "vert foncé": "#1f5a3a",
  blanc: "#fbfaf7",
  noir: "#26262a",
  rouge: "#c63a30",
  bleu: "#3565ad",
  marine: "#24365c",
  vert: "#36885a",
  jaune: "#f0c63c",
  orange: "#e97b2e",
  mauve: "#7f5fae",
  violet: "#6b479c",
  rose: "#e58fab",
  bordeaux: "#76263a",
  grenat: "#76263a",
  gris: "#9ca1a8",
  argent: "#b9bdc3",
  turquoise: "#3aa9ab",
  brun: "#7a5234",
  beige: "#dccbab",
  doré: "#c9a24a",
  or: "#c9a24a",
};

const paints = (words) =>
  words.toLowerCase().split(/\s*(?:,|\/|-|\bet\b)\s*/)
    .map((word) => COLOURS[word] ?? COLOURS[Object.keys(COLOURS).find((name) => word.split(" ").includes(name))])
    .filter(Boolean);

const TOP = "M9 2Q9.3 8 5 11v10.5h18V11q-4.3-3-4-9h-2.8q.1 5-2.2 5t-2.2-5z";
const SHORTS = "M5.5 23h17L24 30.5h-9L14 27l-1 3.5H4z";

export function shirt(kit, height = 30) {
  const [body = "transparent", side = body] = kit ? paints(kit.shirt) : [];
  const [shorts = "transparent", stripe = shorts] = kit ? paints(kit.shorts) : [];
  const flat = (fill) => ({ fill, stroke: "none" });
  const svg = drawing(height * 0.875, height, "0 0 28 32",
    [TOP, flat(body)],
    ["M5 11q1.6-1.1 2.5-2.5v13H5zM23 11q-1.6-1.1-2.5-2.5v13H23z", flat(side)],
    [SHORTS, flat(shorts)],
    ["M5.5 23H8l-1.3 7.5H4zM22.5 23H20l1.3 7.5H24z", flat(stripe)],
    [TOP + SHORTS]);
  svg.classList.add("shirt");
  return svg;
}
