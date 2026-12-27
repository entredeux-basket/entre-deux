// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Runs inside a page with plain tables. Gives their rows by the names of the columns, which come
// in another order from one table to the next.
() => {
  const text = (node) => node.textContent.replace(/\s+/g, " ").trim();
  return [...document.querySelectorAll("table")].flatMap((table) => {
    const [head, ...rows] = [...table.rows].map((row) => [...row.cells].map(text));
    return (rows ?? []).map((cells) => Object.fromEntries(cells.map((cell, at) => [head[at], cell])));
  });
};
