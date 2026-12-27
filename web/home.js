// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// The home page: pick a province and a club, or type its name.

import { $, calm, choose, element, fill } from "./common.js";
import { icon } from "./icons.js";
import { favourites, forget, visits } from "./visits.js";

const SUGGESTED = 3;
const FOUND = 6;

const [province, club, search, query, found] = ["province", "club", "search", "query", "found"].map($);
const [field, back, clear] = [".field", ".back", ".clear"].map((name) => search.querySelector(name));
const phone = matchMedia("(max-width: 40rem)");

const simple = (text) => text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
const wordsOf = (text) => simple(text).split(/[^a-z0-9]+/).filter(Boolean);

let site;
let open; // what to do with the club that was picked
let clubs = []; // every club of the AWBB: { name, province, followed, words, letters }

// Menus

function fillClubs() {
  const names = site.provinces[province.value]?.clubs ?? [];
  const [followed, others] = [true, false].map((wanted) =>
    names.filter((name) => name in site.followed === wanted).map((name) => [name, name]),
  );
  fill(club, [["Déjà suivis", followed], ["À demander", others]], "Club");
}

export function select(name = "") {
  const position = site.provinces.findIndex(({ clubs }) => clubs.includes(name));
  choose(province, position < 0 ? "" : position);
  fillClubs();
  choose(club, name);
}

// Searching

function matching(text) {
  const [words, letters] = [wordsOf(text), wordsOf(text).join("")];
  const starts = (club) => words.every((start) => club.words.some((word) => word.startsWith(start)));
  // "R.B.C. Belgrade" is also "rbc belgrade".
  return clubs.filter((club) => starts(club) || club.letters.includes(letters))
    .sort((a, b) => b.followed - a.followed || a.letters.indexOf(letters) - b.letters.indexOf(letters));
}

const line = (name, detail = "") =>
  element("li", {}, element("button", { type: "button", onclick: () => open(name) },
    element("span", {}, name, detail && element("small", {}, detail))));

function showFound() {
  const text = query.value.trim();
  clear.hidden = !query.value;
  $("suggested").hidden = Boolean(text) || !$("request").hidden;
  if (text) {
    $("request").hidden = true;
    const results = matching(text).slice(0, FOUND);
    found.replaceChildren(...results.map(({ name, province, followed }) =>
      line(name, followed ? province : `${province}, pas encore suivi`)));
    if (!results.length) found.append(element("li", { className: "quiet" }, "Aucun club ne porte ce nom."));
    return;
  }
  // On the full screen of a phone, start with the clubs from the last time.
  const recent = visits();
  found.replaceChildren(...recent.map(({ club }) => {
    const item = line(club);
    item.firstChild.prepend(icon("recent"));
    item.append(element("button", {
      type: "button",
      ariaLabel: `Retirer ${club}`,
      onclick: () => { forget(club); showFound(); showSuggested(); },
    }, icon("close", 18)));
    return item;
  }));
  if (!recent.length) found.append(element("li", { className: "quiet hint" }, "Quelques lettres du nom suffisent."));
}

function showSuggested() {
  const names = [...favourites().map(({ club }) => club), ...Object.keys(site.followed)];
  $("suggested").querySelector("ul").replaceChildren(
    ...[...new Set(names)].slice(0, SUGGESTED).map((name) => line(name)));
}

// On a phone the search takes the whole screen, and grows out of its pill.

const GROW = { duration: 420, easing: "cubic-bezier(0.32, 0.72, 0, 1)" };

function pillShape() {
  const { top, left, right, bottom } = field.getBoundingClientRect();
  return `inset(${top}px ${innerWidth - right}px ${innerHeight - bottom}px ${left}px round 2rem)`;
}

function openSearch() {
  if (!phone.matches || search.classList.contains("open")) return;
  const from = pillShape();
  search.classList.add("open");
  if (!calm.matches) search.animate({ clipPath: [from, "inset(0 round 0)"] }, GROW);
}

export async function closeSearch() {
  query.blur();
  if (!search.classList.contains("open")) return;
  search.classList.remove("open");
  if (calm.matches) return;
  const to = pillShape(); // now that the pill is back in its place
  search.classList.add("open");
  const shrinking = search.animate(
    { clipPath: ["inset(0 round 0)", to] },
    { ...GROW, duration: 300, fill: "forwards" },
  );
  await shrinking.finished;
  search.classList.remove("open");
  shrinking.cancel();
}

// When there is nothing to show for a club

const REASONS = {
  unknown: " n'est pas encore suivi. Envoie la demande sur GitHub, le club arrive ici quelques minutes après l'accord du propriétaire.",
  empty: " n'a pas encore de match cette saison.",
  offline: " ne se charge pas. Vérifie ta connexion et réessaie.",
};

export function explain(name, reason) {
  select(name);
  query.value = "";
  showFound();
  if (!club.value) return; // no club has that name
  const [text, button] = $("request").children;
  text.replaceChildren(element("b", {}, name), REASONS[reason]);
  button.hidden = reason !== "unknown";
  button.href = `https://github.com/${site.repository}/issues/new?${new URLSearchParams({
    title: `Ajouter ${name}`,
    body: "Envoie cette demande sans rien changer : le club sera ajouté au site.",
  })}`;
  $("request").hidden = false;
  $("suggested").hidden = true;
}

export function resetHome() {
  select();
  query.value = "";
  $("request").hidden = true;
  showSuggested();
  showFound();
}

export function setUpHome(content, openClub) {
  [site, open] = [content, openClub];
  clubs = site.provinces.flatMap(({ name: province, clubs }) => clubs.map((name) => ({
    name, province, followed: name in site.followed, words: wordsOf(name), letters: wordsOf(name).join(""),
  })));

  fill(province, [["", site.provinces.map(({ name }, index) => [name, index])]], "Province");
  province.addEventListener("change", () => {
    choose(province, province.value);
    fillClubs();
    choose(club, "");
  });
  club.addEventListener("change", () => {
    choose(club, club.value);
    if (club.value) open(club.value);
  });

  back.append(icon("search"), icon("back"));
  clear.append(icon("close"));
  query.addEventListener("focus", openSearch);
  // An iPhone pushes the page up when its keyboard opens, as if the field were still further down.
  visualViewport?.addEventListener("resize", () => { if (search.classList.contains("open")) scrollTo(0, 0); });
  query.addEventListener("input", showFound);
  back.addEventListener("click", () => search.classList.contains("open") ? closeSearch() : query.focus());
  clear.addEventListener("click", () => { query.value = ""; showFound(); query.focus(); });
  search.addEventListener("submit", (event) => {
    event.preventDefault();
    if (query.value.trim()) found.querySelector("button")?.click();
  });
  search.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeSearch();
    const steps = { ArrowDown: 1, ArrowUp: -1 };
    if (!(event.key in steps)) return;
    event.preventDefault();
    const stops = [query, ...found.querySelectorAll("li > button:first-child")];
    stops.at(Math.max(0, stops.indexOf(document.activeElement) + steps[event.key]) % stops.length).focus();
  });
}
