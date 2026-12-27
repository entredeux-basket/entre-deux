// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// The pointer is a drop of water: it stretches when it moves fast and spreads over the buttons.
// Only for a mouse. A finger does not need it, and neither does someone who prefers less motion.

import { calm, element } from "./common.js";

const SIZE = 14;
const BUTTONS = "button:not(:disabled), a, summary, .choice, .pick, input[type=radio], input[type=checkbox]";
const LARGEST = [380, 72]; // it does not spread over anything wider or higher

const drop = element("div", { className: "drop", popover: "manual" });
const mouse = { x: 0, y: 0 };
const shape = { x: 0, y: 0, width: SIZE, height: SIZE, radius: SIZE / 2 };
const speed = { x: 0, y: 0, width: 0, height: 0, radius: 0 };
const pace = { x: 0, y: 0 }; // of the mouse
const gap = { x: 0, y: 0 }; // between the mouse and the drop, as long as it holds on to a button
let button = null; // under the mouse
let previous = { ...mouse, time: 0 };
let frame = 0;

function goal() {
  if (!button) return { ...mouse, width: SIZE, height: SIZE, radius: SIZE / 2 };
  const { left, top, width, height } = button.getBoundingClientRect();
  const [x, y] = [left + width / 2, top + height / 2];
  const margin = button.closest(".pill, .tiles") ? 0 : 6;
  return {
    // It leans a little towards the mouse, as if it were pulled.
    x: x + (mouse.x - x) * 0.05,
    y: y + (mouse.y - y) * 0.05,
    width: width + 2 * margin,
    height: height + 2 * margin,
    radius: button.closest(".tiles") ? 0 : height / 2 + margin,
  };
}

function run(now) {
  const elapsed = Math.min((now - previous.time) / 1000, 0.05) || 0.016;
  const wanted = goal();
  let still = true;
  for (const side in shape) {
    for (let left = elapsed; left > 0; left -= 0.004) {
      speed[side] += (520 * (wanted[side] - shape[side]) - 38 * speed[side]) * 0.004;
      shape[side] += speed[side] * 0.004;
    }
    still &&= Math.abs(wanted[side] - shape[side]) < 0.1 && Math.abs(speed[side]) < 1;
  }
  for (const axis of ["x", "y"]) {
    if (button) gap[axis] = shape[axis] - mouse[axis];
    else {
      // On its own it is exactly where the mouse is. Nothing is as tiring as a pointer that lags.
      gap[axis] *= Math.exp(-30 * elapsed);
      shape[axis] = mouse[axis] + gap[axis];
      speed[axis] = 0;
    }
    pace[axis] += ((mouse[axis] - previous[axis]) / elapsed - pace[axis]) * 0.3;
  }

  const back = !button && Math.hypot(gap.x, gap.y) < 2;
  const fast = back ? Math.min(Math.hypot(pace.x, pace.y) / 2600, 0.9) : 0;
  const angle = fast > 0.02 ? Math.atan2(pace.y, pace.x) : 0;
  const { width, height, radius } = shape;
  const behind = (fast * width) / 2; // so that its front stays under the mouse
  const [x, y] = [shape.x - width / 2 - behind * Math.cos(angle), shape.y - height / 2 - behind * Math.sin(angle)];
  Object.assign(drop.style, {
    width: `${width}px`,
    height: `${height}px`,
    borderRadius: `${radius}px`,
    transform: `translate(${x}px, ${y}px) rotate(${angle}rad) scale(${1 + fast}, ${1 - 0.45 * fast})`,
  });
  previous = { ...mouse, time: now };
  frame = still && fast < 0.02 ? 0 : requestAnimationFrame(run);
}

function wake() {
  if (!frame) {
    previous.time = performance.now();
    frame = requestAnimationFrame(run);
  }
}

// A sheet opens above everything else, so the drop has to come back on top.
export function raise() {
  if (!drop.isConnected) return;
  if (drop.matches(":popover-open")) drop.hidePopover();
  drop.showPopover();
}

// What is under the mouse also changes when the mouse does not move.
function look(target = document.elementFromPoint(mouse.x, mouse.y)) {
  const found = target?.closest(BUTTONS);
  const { width = 0, height = 0 } = found?.getBoundingClientRect() ?? {};
  button = found && width < LARGEST[0] && height < LARGEST[1] ? found : null;
  drop.classList.toggle("spread", Boolean(button));
  drop.classList.toggle("light", Boolean(target?.closest(".face") && !target.closest(".pill")));
  drop.classList.toggle("away", Boolean(target?.closest("input[type=search], input[type=url], input[type=range]")));
  wake();
}

function follow({ target, clientX, clientY, pointerType }) {
  const mine = pointerType === "mouse";
  document.documentElement.classList.toggle("with-drop", mine);
  if (!mine) return;
  Object.assign(mouse, { x: clientX, y: clientY });
  look(target instanceof Element ? target : null);
}

export function setUpCursor() {
  if (calm.matches || !matchMedia("(hover: hover) and (pointer: fine)").matches || !drop.showPopover) return;
  document.body.append(drop);
  raise();
  addEventListener("pointermove", follow);
  for (const type of ["scroll", "transitionend", "animationend"]) addEventListener(type, () => look(), { passive: true });
  for (const [type, on] of [["pointerdown", true], ["pointerup", false]]) {
    addEventListener(type, () => drop.classList.toggle("pressed", on));
  }
  document.documentElement.addEventListener("pointerleave", () => document.documentElement.classList.remove("with-drop"));
}
