// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Shirts in the colours of each team. The light, the folds and the seams come from a shirt that was
// sewn and draped in 3D (see tools/shirt.py). The picture has them side by side in shades of grey,
// and what is left to do here is to dye the cloth.

import { element } from "./common.js";

const LAYERS = ["light", "shine", "trim", "side", "shape"];
const RATIO = 236 / 400; // width and height of a layer
const BRIGHTEST = 1.5; // the light that white stands for

const picture = new Image();
picture.src = "shirt.webp";
const ready = picture.decode();

// The AWBB describes shirts in words, such as "bleu et jaune".

const COLOURS = {
  "bleu ciel": "8fc1e6",
  "bleu clair": "8fc1e6",
  "bleu marine": "24365c",
  "bleu foncé": "24365c",
  "vert foncé": "1f5a3a",
  blanc: "fbfaf7",
  noir: "26262a",
  rouge: "c63a30",
  bleu: "3565ad",
  marine: "24365c",
  vert: "36885a",
  jaune: "f0c63c",
  orange: "e97b2e",
  mauve: "7f5fae",
  violet: "6b479c",
  rose: "e58fab",
  bordeaux: "76263a",
  grenat: "76263a",
  gris: "9ca1a8",
  argent: "b9bdc3",
  turquoise: "3aa9ab",
  brun: "7a5234",
  beige: "dccbab",
  doré: "c9a24a",
  or: "c9a24a",
};

const dyes = (words) =>
  words.toLowerCase().split(/\s*(?:,|\/|-|\bet\b)\s*/)
    .map((word) => COLOURS[word] ?? COLOURS[Object.keys(COLOURS).find((name) => word.split(" ").includes(name))])
    .filter(Boolean);

const linear = (value) => (value / 255) ** 2.2; // light adds up, the numbers of a screen do not
const channels = (code) => [0, 2, 4].map((at) => linear(parseInt(code.slice(at, at + 2), 16)));

// The layers at a given height, each with one value per pixel.

const sizes = new Map();

function layers(height) {
  if (!sizes.has(height)) sizes.set(height, read(height));
  return sizes.get(height);
}

function read(height) {
  const width = Math.round(height * RATIO);
  let source = picture;
  let pen;
  // By halves: in one go, some browsers would skip most of the pixels.
  do {
    const next = Math.max(height, Math.ceil(source.height / 2));
    const canvas = element("canvas", {
      width: Math.round((width * LAYERS.length * next) / height),
      height: next,
    });
    pen = canvas.getContext("2d", { willReadFrequently: true });
    pen.drawImage(source, 0, 0, canvas.width, canvas.height);
    source = canvas;
  } while (source.height > height);
  const layer = (_, index) => pen.getImageData(index * width, 0, width, height).data.filter((_, at) => at % 4 === 0);
  return { width, ...Object.fromEntries(LAYERS.map((name, index) => [name, layer(name, index)])) };
}

function dye(canvas, colours, height) {
  const { width, light, shine, trim, side, shape } = layers(height);
  const [body, flank = body, edge = flank] = colours.map(channels);
  const image = new ImageData(width, height);
  for (let at = 0; at < width * height; at++) {
    const [onSide, onTrim] = [side[at] / 255, trim[at] / 255];
    for (let channel = 0; channel < 3; channel++) {
      const cloth = body[channel] + (flank[channel] - body[channel]) * onSide;
      const colour = cloth + (edge[channel] - cloth) * onTrim;
      image.data[4 * at + channel] = 255 * (colour * linear(light[at]) * BRIGHTEST + linear(shine[at])) ** (1 / 2.2);
    }
    image.data[4 * at + 3] = shape[at];
  }
  Object.assign(canvas, { width, height });
  canvas.getContext("2d").putImageData(image, 0, 0);
}

export function shirt(kit, height = 30) {
  const colours = kit ? dyes(kit.shirt) : [];
  const canvas = element("canvas", { className: "shirt", width: 0, height: 0 });
  canvas.classList.toggle("unknown", !colours.length);
  Object.assign(canvas.style, { width: `${height * RATIO}px`, height: `${height}px` });
  ready.then(() => dye(canvas, colours.length ? colours : ["e9e2d8"], Math.round(height * devicePixelRatio)));
  return canvas;
}
