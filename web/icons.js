// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Drawings. Each one says its size: without it, Safari stretches them.

const SVG = "http://www.w3.org/2000/svg";

const ICONS = {
  back: "M19 12H5m6-6.5L4.5 12l6.5 6.5",
  before: "M14.5 5l-7 7 7 7",
  after: "M9.5 5l7 7-7 7",
  calendar: "M4 6h16v14H4zM4 10.5h16M8 3.5V8m8-4.5V8",
  close: "M6 6l12 12M18 6L6 18",
  cup: "M7 4h10v5a5 5 0 0 1-10 0zM7 6H3.5q0 5 4 5M17 6h3.5q0 5-4 5M12 14v6m-4 0h8",
  place: "M12 21q-7-7.2-7-11.5a7 7 0 0 1 14 0Q19 13.8 12 21zM9.6 9.6a2.4 2.4 0 1 0 4.8 0a2.4 2.4 0 1 0-4.8 0",
  recent: "M3.5 12a8.5 8.5 0 1 0 17 0a8.5 8.5 0 1 0-17 0M12 7v5.3l3.4 2",
  search: "M4 10.5a6.5 6.5 0 1 0 13 0a6.5 6.5 0 1 0-13 0M15.3 15.3L20.5 20.5",
  whistle: "M20.5 5.5V9l-7.2 1.5A5.3 5.3 0 1 1 8.7 7H18zM8.5 10.8a1.7 1.7 0 1 0 0 3.4 1.7 1.7 0 0 0 0-3.4",
};

export function icon(name, size = 20) {
  const svg = document.createElementNS(SVG, "svg");
  const attributes = { width: size, height: size, viewBox: "0 0 24 24", "aria-hidden": true };
  for (const [key, value] of Object.entries(attributes)) svg.setAttribute(key, value);
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", ICONS[name]);
  svg.append(path);
  return svg;
}
