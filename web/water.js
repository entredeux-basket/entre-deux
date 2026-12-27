// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// From the home page to a team, the two pills melt into one drop, which runs to where the pills go
// next and sets again. Each pill is a string of beads held by springs, and a shader draws the
// surface of the water around them.

import { calm, element, sleep } from "./common.js";

const BEADS = 6; // in each string
const POINTS = 3 * (BEADS - 1) + 1; // drawn along each string, so that it bends without a corner
const STEP = 1 / 240; // seconds between two positions, short enough for the springs
const LONGEST = 1.4; // seconds to reach the new place, whatever happens

const SURFACE = `#version 300 es
precision highp float;

uniform float height;
uniform float ratio; // pixels of the screen for each of ours
uniform vec3 points[${2 * POINTS}]; // x, y and radius
uniform float melted; // from 0 for a pill to 1 for water
uniform float soft; // how much a string clings to itself
uniform vec3 pill;
uniform vec3 shade;
out vec4 result;

const vec3 LIGHT = normalize(vec3(-.55, -.7, .62)); // from the window
const float EDGE = 18.; // how far from its edge a drop is still curved

float cone(vec2 at, vec3 a, vec3 b) {
  vec2 along = b.xy - a.xy;
  float part = clamp(dot(at - a.xy, along) / max(dot(along, along), .001), 0., 1.);
  return distance(at, a.xy + part * along) - mix(a.z, b.z, part);
}

// The closest of two surfaces. When both are near, they reach out to each other.
float join(float a, float b, float reach) {
  float near = max(0., 1. - abs(a - b) / reach);
  return min(a, b) - near * near * reach * .25;
}

float water(vec2 at) {
  float one = 1e4, other = 1e4;
  for (int i = 0; i < ${POINTS - 1}; i++) {
    one = join(one, cone(at, points[i], points[i + 1]), soft);
    other = join(other, cone(at, points[i + ${POINTS}], points[i + ${POINTS + 1}]), soft);
  }
  return join(one, other, 46.);
}

void main() {
  vec2 at = vec2(gl_FragCoord.x, height * ratio - gl_FragCoord.y) / ratio;
  float away = water(at);
  float shadow = .32 * (1. - smoothstep(-14., 20., water(at - vec2(3., 11.))));
  result = vec4(shade, 1.) * shadow;
  float inside = clamp(.5 - away * ratio, 0., 1.);
  if (inside == 0.) return;

  vec2 slope = normalize(vec2(
    water(at + vec2(1., 0.)) - water(at - vec2(1., 0.)),
    water(at + vec2(0., 1.)) - water(at - vec2(0., 1.))
  ) + 1e-5);
  float tilt = 1. - clamp(-away / EDGE, 0., 1.);
  vec3 normal = vec3(slope * tilt, sqrt(1. - tilt * tilt));
  float towards = dot(slope, normalize(LIGHT.xy));

  // Light goes through a drop and gathers on the far side. The side of the window stays darker.
  float dark = .3 * tilt * smoothstep(-.3, 1., towards);
  float bright = .9 * pow(tilt, 1.5) * smoothstep(.15, 1., -towards);
  float glint = smoothstep(.95, .985, dot(normal, normalize(LIGHT + vec3(0., 0., 1.))));
  float rim = .4 * smoothstep(.88, 1., tilt);
  float white = max(max(bright, glint), rim);
  vec4 clear = vec4(shade, 1.) * dark + vec4(pill, 1.) * .1 * (1. - dark);
  clear = vec4(white) + clear * (1. - white);
  result = mix(result, mix(vec4(pill, 1.), clear, melted), inside);
}`;

// The canvas and what it takes to draw on it. Null when the browser can not.
let screen = null;

function prepare() {
  const canvas = element("canvas", { className: "water" });
  const gl = canvas.getContext("webgl2");
  if (!gl) return null;
  const program = gl.createProgram();
  const corners = "#version 300 es\nin vec2 corner; void main() { gl_Position = vec4(corner, 0, 1); }";
  for (const [type, source] of [[gl.VERTEX_SHADER, corners], [gl.FRAGMENT_SHADER, SURFACE]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, 3); // the first drawing is a slow one, better now than later
  return { canvas, gl, at: (name) => gl.getUniformLocation(program, name) };
}

function cover({ canvas, gl, at }) {
  document.body.append(canvas);
  const ratio = Math.min(devicePixelRatio, 2);
  const { clientWidth, clientHeight } = canvas;
  Object.assign(canvas, { width: clientWidth * ratio, height: clientHeight * ratio });
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.uniform1f(at("height"), clientHeight);
  gl.uniform1f(at("ratio"), ratio);
  for (const name of ["pill", "shade"]) gl.uniform3fv(at(name), colour(`--${name}`));
}

function colour(name) {
  const pen = element("canvas", { width: 1, height: 1 }).getContext("2d");
  pen.fillStyle = getComputedStyle(document.documentElement).getPropertyValue(name);
  pen.fillRect(0, 0, 1, 1);
  return [...pen.getImageData(0, 0, 1, 1).data.slice(0, 3)].map((value) => value / 255);
}

// Where the beads want to be

const inPills = (pills) => pills.flatMap((pill) => {
  const { left, top, width, height } = pill.getBoundingClientRect();
  return Array.from({ length: BEADS }, (_, index) => ({
    x: left + height / 2 + (index / (BEADS - 1)) * (width - height),
    y: top + height / 2,
    radius: height / 2,
  }));
});

// In a drop that never stands still, they turn around the middle, each at its own pace.
const inDrop = ({ x, y }, time) => Array.from({ length: 2 * BEADS }, (_, index) => {
  const turn = 2.4 * time + (index * Math.PI) / BEADS;
  const away = 13 + 5 * Math.sin(3.1 * time + 1.7 * index);
  return {
    x: x + 1.2 * away * Math.cos(turn),
    y: y + away * Math.sin(turn),
    radius: 25 + 4 * Math.sin(2.3 * time + 2.4 * index),
  };
});

function middle(beads) {
  const mean = (axis) => beads.reduce((sum, bead) => sum + bead[axis], 0) / beads.length;
  return { x: mean("x"), y: mean("y") };
}

// Water that is drawn out gets thinner.
function stretched(string) {
  return string.map(({ x, y, radius }, index) => {
    const [before, after] = [string[index - 1] ?? string[index], string[index + 1] ?? string[index]];
    const length = Math.hypot(after.x - before.x, after.y - before.y);
    return { x, y, radius: radius * (1 - 0.42 * Math.min(1, length / 260)) };
  });
}

// The numbers of a smooth curve through the beads (a Catmull-Rom spline).
function curve(string) {
  const points = [];
  for (let point = 0; point < POINTS; point++) {
    const index = Math.min(Math.floor(point / 3), BEADS - 2);
    const [a, b, c, d] = [-1, 0, 1, 2].map((step) => string[Math.min(Math.max(index + step, 0), BEADS - 1)]);
    const t = point / 3 - index;
    for (const axis of ["x", "y", "radius"]) {
      points.push(b[axis] + (t / 2) * (c[axis] - a[axis]
        + t * (2 * a[axis] - 5 * b[axis] + 4 * c[axis] - d[axis]
        + t * (3 * (b[axis] - c[axis]) + d[axis] - a[axis]))));
    }
  }
  return points;
}

if (!calm.matches) setTimeout(() => { screen ??= prepare(); }, 600);

// Gives back null when there is nothing to animate, and then the page just changes.
export function melt(pills) {
  if (calm.matches) return null;
  if (!screen || screen.gl.isContextLost()) screen = prepare();
  if (!screen) return null;
  const { canvas, gl, at } = screen;
  const beads = inPills(pills).map((bead) => ({ ...bead, speed: { x: 0, y: 0, radius: 0 }, stiff: 1 }));
  const centre = middle(beads);
  let goals = (time) => inDrop(centre, time);
  let time = 0;
  let melted = 0;
  let soft = 0;
  let leaving = false;
  let setting = false;
  let last = performance.now();
  let frame = 0;

  function step() {
    const wanted = goals(time);
    beads.forEach((bead, index) => {
      for (const axis of ["x", "y", "radius"]) {
        const pull = 120 * bead.stiff * (wanted[index][axis] - bead[axis]) - 14 * bead.speed[axis];
        bead.speed[axis] += pull * STEP;
        bead[axis] += bead.speed[axis] * STEP;
      }
    });
    melted = Math.min(1, Math.max(0, melted + (setting ? -3.4 : 3.6) * STEP));
    soft = Math.min(9, Math.max(0.01, soft + (leaving ? -40 : 30) * STEP));
    time += STEP;
  }

  function draw() {
    const strings = [beads.slice(0, BEADS), beads.slice(BEADS)];
    gl.uniform3fv(at("points"), strings.flatMap((string) => curve(melted ? stretched(string) : string)));
    gl.uniform1f(at("melted"), melted);
    gl.uniform1f(at("soft"), soft);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  function run(now) {
    const steps = Math.round(Math.min((now - last) / 1000, 0.25) / STEP);
    for (let done = 0; done < steps; done++) step();
    last = now;
    draw();
    frame = requestAnimationFrame(run);
  }

  cover(screen);
  draw();
  for (const pill of pills) pill.classList.add("wet");
  frame = requestAnimationFrame(run);

  return {
    // `change` shows the page where the places are.
    async pour(places, change) {
      for (const place of places) place.classList.add("wet");
      change();
      const next = inPills(places);
      // The beads that are ahead pull the others along.
      for (const start of [0, BEADS]) {
        const [mine, theirs] = [beads, next].map((list) => list.slice(start, start + BEADS));
        const [from, to] = [middle(mine), middle(theirs)];
        const way = Math.hypot(to.x - from.x, to.y - from.y) || 1;
        const half = to.x - theirs[0].x || 1;
        mine.forEach((bead, index) => {
          bead.stiff = 0.74 + (0.34 * (theirs[index].x - to.x) * (to.x - from.x)) / (half * way);
        });
      }
      goals = () => next;
      leaving = true;
      const start = time;
      await sleep(240);
      setting = true;
      await sleep(330);
      for (const place of places) place.classList.add("set"); // time to read what is on it
      const still = () => beads.every(({ x, y, speed }, index) =>
        Math.hypot(next[index].x - x, next[index].y - y) < 0.5 && Math.hypot(speed.x, speed.y) < 10);
      while (!still() && time - start < LONGEST) await new Promise(requestAnimationFrame);
      cancelAnimationFrame(frame);
      canvas.remove();
      for (const pill of [...pills, ...places]) pill.classList.remove("wet", "set");
    },
  };
}
