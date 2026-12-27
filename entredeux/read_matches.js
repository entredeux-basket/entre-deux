// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Runs inside the AWBB calendar page, on one of its two lists: "series" or "dates". The list by
// series is made of blocks that start with the full name of a series, where the list by date only
// has a column with a code.
(list) => {
  const text = (node) => (node ? node.textContent.replace(/\s+/g, " ").trim() : "");

  const team = (row, side) => {
    const cell = row.querySelector(`.${side}-team-name`).cloneNode(true);
    const forfeit = cell.querySelector(".status-forfeit");
    if (forfeit) forfeit.remove();
    return { name: text(cell), forfeit: Boolean(forfeit) };
  };

  const match = (row, series) => {
    const cell = (name) => text(row.querySelector(`td.game-${name}`));
    const [home, away] = [team(row, "home"), team(row, "away")];
    return {
      series,
      number: cell("reference"),
      round: cell("round"),
      date: cell("date"),
      time: cell("time"),
      venue: cell("venue"),
      home: home.name,
      away: away.name,
      score: cell("score"),
      forfeit: home.forfeit || away.forfeit,
      postponed: Boolean(row.querySelector("td.game-date.postponed")),
    };
  };

  return [...document.querySelectorAll(".bps-full-calendar")]
    .filter((block) => (list === "dates") === Boolean(block.querySelector(".game-serie-short-name")))
    .flatMap((block) => {
      const series = text(block.querySelector("h4"));
      return [...block.querySelectorAll("tr.bps-game-row")].map((row) => match(row, series));
    });
};
