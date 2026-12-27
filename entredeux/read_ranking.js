// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Runs inside the page of a series. It holds a short ranking and a full one: only the full one
// has the points scored and conceded, under "+" and "-".
() => {
  const text = (node) => node.textContent.replace(/\s+/g, " ").trim();
  for (const table of document.querySelectorAll(".bps-ranking table")) {
    const columns = [...table.tHead.rows[0].cells].map((cell) => text(cell.firstElementChild));
    if (!columns.includes("+")) continue;
    return [...table.tBodies[0].rows].map((row) =>
      Object.fromEntries([...row.cells].map((cell, index) => [columns[index], text(cell)])));
  }
  return [];
};
