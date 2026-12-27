// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

import { showAbout } from "./about.js";
import { setUpColours } from "./colours.js";
import {
  $, calm, capitalize, element, formatDay, formatLongDay, formatMoment, introduce, keepLetter, load, readAt, sleep,
  today,
} from "./common.js";
import { setUpCursor } from "./cursor.js";
import { closeSearch, explain, resetHome, select, setUpHome } from "./home.js";
import { icon } from "./icons.js";
import { hasPoints, showSeason } from "./season.js";
import { googleMaps, openMatch } from "./sheets.js";
import { drawShot, shown } from "./shot.js";
import { remember, visited } from "./visits.js";
import { melt } from "./water.js";

const VIEWS = ["matchs", "saison", "a-propos"];
const SHORT_LIST = 5; // results shown before asking for more
const LONG_SILENCE = 36 * 3600 * 1000; // without any news from the AWBB, before we say so
const GATHERING = 750; // milliseconds for the drop to form, even when the matches are there at once

const [home, page, panel, tabs, menus] = ["home", "team", "panel", "tabs", "menus"].map($);
const field = document.querySelector(".field");
const welcome = $("welcome").textContent;
const homePage = ["./", document.title, document.querySelector("meta[name=description]").content];

const site = await load("index.json");
let current = null; // the club on the page
let team = null; // the one of its teams
let usualVenue = ""; // no need to repeat where the team plays at home
let view = VIEWS[0]; // the open tab

// The address says where we are: nothing for the home page, or else a club, a team and a tab.

function note(method = "replaceState") {
  if (!team) {
    history[method](null, "", location.pathname);
    return introduce(...homePage);
  }
  const address = `?${new URLSearchParams({ club: current.name, equipe: team.slug })}`;
  history[method](null, "", view === VIEWS[0] ? address : `${address}&vue=${view}`);
  const name = `${current.name} ${team.name}`;
  introduce(address, `${name} : matchs, résultats et classement`,
    `Les prochains matchs, les résultats et le classement de ${name}, à ajouter dans ton agenda.`);
}

async function followAddress() {
  const wanted = new URLSearchParams(location.search);
  const name = wanted.get("club");
  view = VIEWS.includes(wanted.get("vue")) ? wanted.get("vue") : VIEWS[0];
  if (name && document.documentElement.classList.contains("direct")) home.hidden = true;
  document.documentElement.classList.remove("direct");
  if (name) await visit(name, wanted.get("equipe") ?? undefined);
  else await goHome("replaceState");
}

// From one page to the other. Each move waits for the one before it.

let moving = Promise.resolve();
const move = (task) => { moving = moving.then(task).catch(console.error); };

async function visit(name, slug = visited(name)?.team, method = "replaceState") {
  const folder = site.followed[name];
  await closeSearch();
  if (!folder) {
    if (home.hidden) await goHome();
    return explain(name, "unknown");
  }
  select(name);

  const drop = home.hidden ? null : melt([menus, field]);
  if (drop) {
    home.classList.add("loading");
    $("welcome").textContent = name;
    $("welcome").animate({ opacity: [0, 1] }, 300);
  }
  const [club] = await Promise.all([
    load(`${folder}/matches.json`).catch(() => null),
    drop && sleep(GATHERING),
  ]);
  if (!club?.teams.length) {
    if (home.hidden) await goHome();
    return flow(drop, [menus, field], () => {
      showWelcome();
      explain(name, club ? "empty" : "offline");
    });
  }
  if (drop) {
    home.classList.add("over");
    await sleep(180);
  }

  await flow(drop, [menus, tabs], () => {
    current = club;
    home.hidden = true;
    page.hidden = false;
    $("card").prepend(menus);
    scrollTo(0, 0);
    showTeam(club.teams.find((one) => one.slug === slug) ?? club.teams[0]);
    showView();
    note(method);
    remember(name, team.slug);
    page.classList.remove("arriving");
    void page.offsetWidth; // so that the squares unroll again for another club
    page.classList.add("arriving");
    page.focus({ preventScroll: true });
  });
}

async function goHome(method = page.hidden ? "replaceState" : "pushState") {
  const drop = page.hidden ? null : melt([menus, tabs]);
  if (!page.hidden && !calm.matches) {
    page.classList.replace("arriving", "leaving") || page.classList.add("leaving");
    await sleep(380);
    page.classList.remove("leaving");
  }
  await flow(drop, [menus, field], () => {
    current = team = null;
    view = VIEWS[0];
    page.hidden = true;
    home.hidden = false;
    document.querySelector(".finder").prepend(menus);
    note(method);
    showWelcome();
    resetHome();
    $("updated").textContent = `Dernière lecture ${readAt(site.updated)}.`;
    scrollTo(0, 0);
    if (drop) home.animate({ opacity: [0, 1] }, 350);
  });
}

// The small square is the last one to unroll.
$("card").addEventListener("animationend", ({ target }) => {
  if (target.matches(".face")) page.classList.remove("arriving");
});

// Water needs to know where it goes. Without it the page just changes.
async function flow(drop, places, change) {
  if (drop) await drop.pour(places, change);
  else change();
}

function showWelcome() {
  home.classList.remove("loading", "over");
  $("welcome").textContent = welcome;
}

// Showing a team

function showTeam(wanted) {
  team = wanted;
  const entries = [...team.matches, ...team.days];
  usualVenue = mostCommon(team.matches.filter(({ atHome }) => atHome).map(({ venue }) => venue));

  $("source").href = current.source;
  $("updated").textContent = `Dernière lecture ${readAt(current.read || site.updated)}.`;
  $("message").textContent = Date.now() - new Date(current.read) > LONG_SILENCE
    ? "Le site de l'AWBB ne nous répond plus. Vérifie chez eux avant de te déplacer." : "";

  showTiles();
  showList("upcoming", entries.filter((entry) => !isOver(entry)).sort(byDate));
  showList("results", entries.filter(isOver).sort(byDate).reverse(), SHORT_LIST);
  offerCalendar(`${site.followed[current.name]}/${team.slug}.ics`);
  showCups();
  showSeason(current, team, { row, result, opponent, isOver, cupPage, show: showSheet });
  showAbout({ ...team, club: current.name, ...homeOf(team), edit: editPage() });

  const season = team.matches.filter(({ date }) => date).sort(byDate);
  const next = season.findIndex((match) => !isOver(match) && match.status !== "remis");
  if (!season.length) showEmptySeason();
  drawShot(season, next < 0 ? season.length - 1 : next, isOver, tell);
}

const isOver = (entry) => Boolean(entry.score) || (entry.date && entry.date < today);
const moment = ({ date, time, score }) => `${date || (score ? "0000" : "9999")} ${time ?? ""}`;
const byDate = (a, b) => moment(a).localeCompare(moment(b));

function mostCommon(names) {
  const counts = Map.groupBy(names, (name) => name);
  return [...counts].sort((a, b) => b[1].length - a[1].length)[0]?.[0];
}

// Tabs. The filled bubble has its own copy of the labels, in white, and only a part of it shows:
// it can slide along without ever leaving a label half readable.

tabs.append(element("span", { className: "bubble", ariaHidden: true },
  ...[...tabs.children].map((tab) => element("span", {}, tab.textContent))));

function showView() {
  for (const part of panel.querySelectorAll("[data-view]")) part.hidden = part.dataset.view !== view;
  for (const tab of tabs.querySelectorAll("button")) {
    tab.setAttribute("aria-pressed", tab.value === view);
    if (tab.value !== view) continue;
    tabs.style.setProperty("--from", `${tab.offsetLeft}px`);
    tabs.style.setProperty("--to", `${tab.offsetLeft + tab.offsetWidth}px`);
  }
}

tabs.addEventListener("click", ({ target }) => {
  if (!target.value || target.value === view) return;
  const forward = VIEWS.indexOf(target.value) > VIEWS.indexOf(view);
  tabs.classList.toggle("backwards", !forward);
  view = target.value;
  showView();
  note();
  const { top } = panel.getBoundingClientRect();
  if (top < 0 || getComputedStyle(tabs).position === "fixed") {
    panel.scrollIntoView({ behavior: calm.matches ? "auto" : "smooth" });
  }
  if (calm.matches) return;
  panel.querySelector(`[data-view="${view}"]`).animate(
    { opacity: [0, 1], translate: [`${forward ? 2 : -2}rem 0`, "0 0"] },
    { duration: 420, easing: "cubic-bezier(0.23, 1, 0.32, 1)" },
  );
});

new ResizeObserver(() => { if (!page.hidden) showView(); }).observe(tabs);

// Teams, first by age, then within an age

function tile(text, pressed, onclick) {
  const button = element("button", { type: "button", onclick }, text);
  button.setAttribute("aria-pressed", pressed);
  return button;
}

function showTiles() {
  const groups = [...new Set(current.teams.map(({ group }) => group))];
  const within = current.teams.filter(({ group }) => group === team.group);
  const pick = (wanted) => () => {
    showTeam(wanted);
    note();
    remember(current.name, wanted.slug, true);
    swing();
  };
  $("groups").replaceChildren(...groups.map((group) =>
    tile(group, group === team.group, pick(current.teams.find((team) => team.group === group)))));
  $("variants").replaceChildren(...(within.length > 1 ? within : []).map((other) =>
    tile(other.variant || other.group, other === team, pick(other))));
}

// The net on the wall moves when a team is picked.
function swing() {
  if (calm.matches) return;
  for (const net of document.querySelectorAll(".net")) {
    net.animate(
      [0, 5, -3.5, 2, -1, 0].map((angle) => ({ transform: `skewX(${angle}deg)` })),
      { duration: 1800, easing: "ease-in-out" },
    );
  }
}

// The match next to the shot

function tell(match, isNext) {
  const { word, points } = result(match);
  const day = formatLongDay(match);
  const time = points || match.time;
  $("shown").disabled = false;
  $("when").textContent = isNext && !isOver(match) ? `Prochain match, ${day}` : capitalize(day);
  $("clock").textContent = time || "à fixer";
  $("clock").classList.toggle("words", !time);
  $("opponent").replaceChildren(
    `${word ? `${capitalize(word)} contre` : "Contre"} `,
    element("b", {}, keepLetter(opponent(match))),
    match.kind === "championnat" ? "" : `, ${match.round || match.kind}`,
  );
  return `${day}, contre ${opponent(match)}`;
}

function showEmptySeason() {
  $("shown").disabled = true;
  $("when").textContent = team.name;
  $("clock").textContent = "Pas encore de match";
  $("clock").classList.add("words");
  $("opponent").textContent = "";
}

$("shown").addEventListener("click", () => showSheet(shown()));

// The lists

function showList(id, entries, limit = Infinity) {
  const [section, more] = [$(id), $(id).querySelector(".more")];
  section.hidden = !entries.length && id !== "upcoming";
  const rows = entries.slice(0, limit).map(row);
  if (!entries.length) rows.push(element("li", { className: "empty" }, "Aucun match prévu pour l'instant."));
  section.querySelector("ol").replaceChildren(...rows);
  if (!more) return;
  more.hidden = entries.length <= limit;
  more.textContent = `Voir les ${entries.length} résultats`;
  more.onclick = () => showList(id, entries);
}

function row(entry) {
  if (!entry.home) {
    return element("li", {}, day(entry), element("p", {}, element("b", {}, entry.name), details([entry.note])));
  }
  const { word, points } = result(entry);
  const name = keepLetter(opponent(entry) || "adversaire à désigner");
  return element("li", {},
    day(entry),
    element("p", {},
      element("button", { type: "button", className: "whole", onclick: () => showSheet(entry) }, name),
      details(describe(entry))),
    element("p", { className: `end ${word}` }, points || (isOver(entry) ? "" : entry.time || "à fixer")),
  );
}

const plain = (name) => name.replace(/ \(\+\d+\)$/, ""); // without the points given in a cup

const day = (entry) => element("time", { dateTime: entry.date }, formatDay(entry));
const opponent = (match) => plain(match.atHome ? match.away : match.home);

// Our points come first, whoever plays at home.
function result(match) {
  if (!match.score) return { word: "", points: "" };
  const points = match.score.split("-").map(Number);
  const [ours, theirs] = match.atHome ? points : points.reverse();
  const word = ours > theirs ? "gagné" : ours < theirs ? "perdu" : "";
  return { word, points: `${ours}–${theirs}` };
}

function describe(match) {
  const parts = [];
  const stage = [match.competition, match.round].filter(Boolean).join(", ");
  if (match.tree) parts.push(element("a", { href: cupPage(match) }, stage));
  else if (match.kind === "coupe") parts.push(stage);
  if (match.kind === "amical") parts.push("Amical");
  if (match.status) parts.push(match.status);
  if (!match.certain) parts.push("équipe à vérifier");
  if (match.movedFrom && !isOver(match)) parts.push(`déplacé, prévu d'abord ${formatMoment(match.movedFrom)}`);
  if (!isOver(match) && match.venue) {
    if (match.atHome) parts.push(venue(match, parts.length ? "à domicile" : "À domicile"));
    if (!match.atHome || match.venue !== usualVenue) parts.push(venue(match, match.venue));
  } else if (!isOver(match) && match.atHome) parts.push("à domicile");
  return parts;
}

function details(parts) {
  const line = element("small");
  parts.forEach((part, index) => {
    if (index) line.append(", ");
    line.append(index || typeof part !== "string" ? part : capitalize(part));
  });
  return line;
}

const venue = (match, text) =>
  element("a", { href: googleMaps(match), target: "_blank", rel: "noopener", title: match.venue }, text);

// The sheet of a match

function showSheet(match) {
  const points = match.score ? match.score.split("-").map(Number) : [];
  const table = current.rankings[match.code]?.table ?? [];
  const sides = [match.home, match.away].map((name, index) => {
    const row = match.kind === "championnat" && table.find((row) => row.team === plain(name));
    return {
      team: plain(name),
      bonus: Number(name.match(/\(\+(\d+)\)$/)?.[1] ?? 0),
      points: points[index],
      won: points[index] > points[1 - index],
      kits: current.shirts[match.code]?.[plain(name)],
      note: row && hasPoints(row) && row.played ? `${ordinal(row.rank)} avec ${row.points} points` : "",
    };
  });
  const title = [match.competition, match.round && match.kind === "coupe" && match.round];
  openMatch({ ...match, sides, over: isOver(match), title: title.filter(Boolean).join(", ") });
}

const ordinal = (rank) => (rank === 1 ? `1${team.group === "Dames" ? "re" : "er"}` : `${rank}e`);

// What the "À propos" tab needs to know

function homeOf({ matches, competitions }) {
  const league = matches.find(({ code }) => code === competitions[0]?.code);
  const name = league && (league.atHome ? league.home : league.away);
  return {
    venue: matches.find(({ atHome, venue }) => atHome && venue && venue === usualVenue),
    kit: current.shirts[league?.code]?.[name]?.[0],
  };
}

// GitHub opens a new file with these lines in it, ready to be filled in.
function editPage() {
  const file = `teams/${site.followed[current.name]}/${team.slug}.toml`;
  const page = `https://github.com/${site.repository}`;
  if (team.squad) return `${page}/edit/main/${file}`;
  const person = (group, facts) => [`[[${group}]]`, ...facts, ""];
  const value = [
    `# ${current.name} ${team.name}. Copie un bloc par personne, et demande d'abord leur accord :`,
    "# cette fiche est publique et peut sortir dans Google.",
    `season = "${team.season}"`,
    "",
    ...person("staff", ['role = "Coach"', 'name = ""']),
    ...(team.young ? [] : person("players", ["number = 4", 'name = ""', 'position = ""'])),
  ].join("\n");
  return `${page}/new/main?${new URLSearchParams({ filename: file, value })}`;
}

// Cups

function cupPage(match) {
  const ours = plain(match.atHome ? match.home : match.away);
  const back = { club: current.name, page: team.slug };
  return `coupe.html?${new URLSearchParams({ coupe: match.code.toLowerCase(), equipe: ours, ...back })}`;
}

function showCups() {
  const latest = new Map(team.matches.filter(({ tree }) => tree).map((match) => [match.code, match]));
  const rows = [...latest.values()].map((match) =>
    element("li", { className: "cup-row" },
      icon("cup"),
      element("a", { href: cupPage(match) }, match.competition),
      element("span", {}, match.round),
    ));
  for (const old of document.querySelectorAll(".cup-row")) old.remove();
  $("rows").append(...rows);
}

// Subscribing

function offerCalendar(path) {
  const address = new URL(path, document.baseURI).href;
  const webcal = address.replace(/^https?/, "webcal");
  $("google").href = `https://calendar.google.com/calendar/render?${new URLSearchParams({ cid: webcal })}`;
  $("apple").href = webcal;
  $("copy").onclick = async () => {
    await navigator.clipboard.writeText(address);
    $("copy").textContent = "Copié";
    setTimeout(() => ($("copy").textContent = "Copier le lien"), 2500);
  };
}

// Start

$("subscribe").prepend(icon("calendar"));
$("code").href = `https://github.com/${site.repository}`;
document.querySelector(".brand").addEventListener("click", (event) => {
  if (event.metaKey || event.ctrlKey || event.shiftKey) return; // to open it next to this page
  event.preventDefault();
  move(() => goHome());
});
addEventListener("popstate", () => move(followAddress));

setUpHome(site, (name) => move(() => visit(name, undefined, "pushState")));
setUpColours();
setUpCursor();
move(followAddress);
