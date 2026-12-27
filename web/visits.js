// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// The clubs opened in this browser, the latest first. The list stays there: without a server,
// nobody else gets to see it.

const KEY = "visits";
const KEPT = 12;

export function visits() {
  try {
    return JSON.parse(localStorage.getItem(KEY)) ?? [];
  } catch {
    return [];
  }
}

function save(list) {
  try {
    localStorage.setItem(KEY, JSON.stringify(list.slice(0, KEPT)));
  } catch {
    // Private browsing: there is just nothing to suggest next time.
  }
}

export const visited = (club) => visits().find((visit) => visit.club === club);

export const favourites = () => visits().sort((a, b) => b.times - a.times);

// Looking at another team of the same club is still the same visit.
export function remember(club, team, again = false) {
  const times = (visited(club)?.times ?? 0) + (again ? 0 : 1);
  save([{ club, team, times }, ...visits().filter((visit) => visit.club !== club)]);
}

export const forget = (club) => save(visits().filter((visit) => visit.club !== club));
