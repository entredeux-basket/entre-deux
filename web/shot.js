// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// The season is a shot: it leaves the floor in August and reaches the hoop with the last match.

import { $, calm, month } from "./common.js";
import { icon } from "./icons.js";

const slider = $("season");
let season = [];
let next = 0; // the position of the first match still to play
let show = () => {};

// Where the ball is at each step, from 0 to 1. The same curve is drawn in index.html.
const flight = (step) => {
  const [a, b, c] = [(1 - step) ** 2, 2 * step * (1 - step), step ** 2];
  return [10 * a + 174 * b + 338 * c, 112 * a - 52 * b + 54 * c];
};
const stepOf = (index) => (season.length > 1 ? index / (season.length - 1) : 1);

let ballStep = 0;
let rolling = 0;

function placeBall(step) {
  ballStep = step;
  const [x, y] = flight(step);
  $("ball").setAttribute("transform", `translate(${x} ${y}) rotate(${step * 900})`);
  $("played-width").setAttribute("width", x);
}

function roll(target, duration) {
  cancelAnimationFrame(rolling);
  if (calm.matches) return placeBall(target);
  const [from, start] = [ballStep, performance.now()];
  const frame = (now) => {
    const progress = Math.min(Math.max(now - start, 0) / duration, 1);
    placeBall(from + (target - from) * (1 - (1 - progress) ** 3));
    if (progress < 1) rolling = requestAnimationFrame(frame);
  };
  rolling = requestAnimationFrame(frame);
}

function go(index, duration = 350) {
  slider.value = index;
  $("before").disabled = index <= 0;
  $("after").disabled = index >= season.length - 1;
  $("now").hidden = index === next || season.length < 2;
  if (season.length) slider.setAttribute("aria-valuetext", show(season[index], index === next));
  roll(season.length ? stepOf(index) : 0, duration);
}

// `matches` are in order, and `tell` shows one of them and gives back how to say it.
export function drawShot(matches, first, isOver, tell) {
  [season, next, show] = [matches, first, tell];
  $("dots").replaceChildren(...season.map((match, index) => {
    const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    const [x, y] = flight(stepOf(index));
    for (const [name, value] of Object.entries({ cx: x, cy: y, r: match.kind === "coupe" ? 3.6 : 2 })) {
      dot.setAttribute(name, value);
    }
    dot.classList.toggle("over", index < next || isOver(match));
    return dot;
  }));
  $("first").textContent = season.length ? month(season[0].date) : "";
  $("last").textContent = season.length ? month(season.at(-1).date) : "";
  slider.max = Math.max(season.length - 1, 0);
  slider.disabled = season.length < 2;
  go(next, 700);
}

export const shown = () => season[slider.valueAsNumber];

slider.addEventListener("input", () => go(slider.valueAsNumber, 160));
for (const [id, step] of [["before", -1], ["after", 1]]) {
  $(id).append(icon(id, 26));
  $(id).addEventListener("click", () => go(slider.valueAsNumber + step));
}
$("now").addEventListener("click", () => go(next, 500));
