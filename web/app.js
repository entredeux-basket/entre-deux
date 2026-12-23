import { setUpColours } from "./colours.js";
import {
  $, calm, choose, element, fill, formatDay, formatLongDay, formatMoment, keepLetter, load, month,
  morph, readAt, today,
} from "./common.js";

const [province, club, slider] = [$("province"), $("club"), $("season")];
const SHORT_LIST = 5; // results shown before asking for more

const site = await load("index.json");
let current = null; // the selected club
let team = null; // the selected team
let season = []; // its matches, in order
let next = 0; // the position of the first one still to play
let usualVenue = ""; // no need to repeat where the team plays at home

// Menus

function fillClubs() {
  const names = site.provinces[province.value]?.clubs ?? [];
  const [followed, others] = [true, false].map((wanted) =>
    names.filter((name) => name in site.followed === wanted).map((name) => [name, name]),
  );
  fill(club, [["Déjà suivis", followed], ["À demander", others]], "Club");
}

function select(name) {
  const position = site.provinces.findIndex(({ clubs }) => clubs.includes(name));
  choose(province, position < 0 ? "" : position);
  fillClubs();
  choose(club, name ?? "");
}

// Showing a club, then one of its teams

async function showClub(wanted) {
  const name = club.value;
  const folder = site.followed[name];
  const loaded = folder ? await load(`${folder}/matches.json`) : null;
  if (name !== club.value) return; // another club was picked in the meantime
  morph(() => {
    current = loaded;
    if (current) showTeam(current.teams.find(({ slug }) => slug === wanted) ?? current.teams[0]);
    else showNobody(name);
  });
}

function showNobody(name) {
  team = null;
  season = [];
  document.body.classList.remove("open");
  for (const id of ["list", "rows", "help"]) $(id).hidden = true;
  $("request").hidden = !name;
  $("request").firstElementChild.href = `https://github.com/${site.repository}/issues/new?${new URLSearchParams({
    title: `Ajouter ${name}`,
    body: "Envoie cette demande sans rien changer : le club sera ajouté au site.",
  })}`;
  $("when").textContent = "";
  $("clock").textContent = name ? "Pas encore suivi" : "Quel est ton club ?";
  $("clock").classList.add("words");
  $("opponent").textContent = name
    ? "Envoie la demande sur GitHub, le club arrive ici quelques minutes après l'accord du propriétaire."
    : "";
  const followed = name ? [] : Object.keys(site.followed);
  $("groups").className = "tiles wide";
  $("groups").replaceChildren(...followed.map((name) => tile(name, false, () => { select(name); showClub(); })));
  $("variants").replaceChildren();
  drawSeason();
  remember();
}

function showTeam(wanted) {
  team = wanted;
  const entries = [...team.matches, ...team.days];
  usualVenue = mostCommon(team.matches.filter(({ atHome }) => atHome).map(({ venue }) => venue));
  const upcoming = entries.filter((entry) => !isOver(entry)).sort(byDate);
  const results = entries.filter(isOver).sort(byDate).reverse();

  document.body.classList.add("open");
  for (const id of ["list", "rows", "help"]) $(id).hidden = false;
  $("request").hidden = true;
  $("clock").classList.remove("words");
  $("source").href = current.source;
  $("message").textContent = current.upToDate
    ? "" : "La dernière lecture du site de l'AWBB a échoué. Voici la précédente.";

  showTiles();
  showList("upcoming", upcoming);
  showList("results", results, SHORT_LIST);
  offerCalendar(`${site.followed[current.name]}/${team.slug}.ics`);
  showCups();

  season = team.matches.filter(({ date }) => date).sort(byDate);
  next = season.findIndex((match) => !isOver(match) && match.status !== "remis");
  if (next < 0) next = season.length - 1;
  drawSeason();
  remember();
}

const isOver = (entry) => Boolean(entry.score) || (entry.date && entry.date < today);
const moment = ({ date, time, score }) => `${date || (score ? "0000" : "9999")} ${time ?? ""}`;
const byDate = (a, b) => moment(a).localeCompare(moment(b));

// Teams, first by age, then within an age

function tile(text, pressed, onclick) {
  const button = element("button", { type: "button", onclick }, text);
  button.setAttribute("aria-pressed", pressed);
  return button;
}

function showTiles() {
  const groups = [...new Set(current.teams.map(({ group }) => group))];
  const within = current.teams.filter(({ group }) => group === team.group);
  const pick = (wanted) => () => { showTeam(wanted); swing(); };
  $("groups").className = "tiles";
  $("groups").replaceChildren(...groups.map((group) =>
    tile(group, group === team.group, pick(current.teams.find((team) => team.group === group)))));
  $("variants").replaceChildren(...(within.length > 1 ? within : []).map((other) =>
    tile(other.variant || other.group, other === team, pick(other))));
}

// The net on the wall moves when a team is picked.
function swing() {
  if (calm.matches) return;
  document.querySelector(".net").animate(
    [0, 5, -3.5, 2, -1, 0].map((angle) => ({ transform: `skewX(${angle}deg)` })),
    { duration: 1800, easing: "ease-in-out" },
  );
}

// The season is a shot: it leaves the floor in August and reaches the hoop with the last match.

const flight = (step) => {
  const [a, b, c] = [(1 - step) ** 2, 2 * step * (1 - step), step ** 2];
  return [10 * a + 174 * b + 338 * c, 112 * a - 52 * b + 54 * c];
};
const stepOf = (index) => (season.length > 1 ? index / (season.length - 1) : 1);
let ballStep = 0;
let rolling = 0;

function drawSeason() {
  const circle = (match, index) => {
    const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    const [x, y] = flight(stepOf(index));
    for (const [name, value] of Object.entries({ cx: x, cy: y, r: match.kind === "coupe" ? 3.4 : 1.9 })) {
      dot.setAttribute(name, value);
    }
    dot.classList.toggle("cup", match.kind === "coupe");
    dot.classList.toggle("over", index < next || isOver(match));
    return dot;
  };
  $("dots").replaceChildren(...season.map(circle));
  $("first").textContent = season.length ? month(season[0].date) : "";
  $("last").textContent = season.length ? month(season.at(-1).date) : "";
  slider.disabled = season.length < 2;
  slider.max = Math.max(season.length - 1, 0);
  slider.value = next;
  if (season.length) showMatch(next);
  else if (team) showEmptySeason();
  roll(season.length ? stepOf(next) : 0);
}

function placeBall(step) {
  ballStep = step;
  const [x, y] = flight(step);
  $("ball").setAttribute("transform", `translate(${x} ${y}) rotate(${step * 900})`);
  $("played-width").setAttribute("width", x);
}

function roll(target, duration = 700) {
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

function showEmptySeason() {
  $("when").textContent = team.name;
  $("clock").textContent = "Pas encore de match";
  $("clock").classList.add("words");
  $("opponent").textContent = "";
}

function showMatch(index) {
  const match = season[index];
  const { word, points } = result(match);
  const day = formatLongDay(match);
  $("when").textContent = index === next && !isOver(match) ? `Prochain match, ${day}` : capitalize(day);
  $("clock").textContent = points || match.time || "à fixer";
  const cup = match.kind === "championnat" ? "" : `, ${match.round || match.kind}`;
  $("opponent").replaceChildren(
    `${word ? `${capitalize(word)} contre` : "Contre"} `,
    element("b", {}, keepLetter(opponent(match))),
    cup,
  );
  slider.setAttribute("aria-valuetext", `${day}, contre ${opponent(match)}`);
}

// Drag along the season to see its other matches, let go to come back to the next one.
slider.addEventListener("input", () => {
  showMatch(slider.valueAsNumber);
  roll(stepOf(slider.valueAsNumber), 160);
});
slider.addEventListener("blur", () => {
  if (!season.length) return;
  slider.value = next;
  showMatch(next);
  roll(stepOf(next));
});

// The list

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
    return element("li", {}, day(entry), element("p", {}, element("b", {}, entry.name), note([entry.note])));
  }
  const { word, points } = result(entry);
  return element("li", {},
    day(entry),
    element("p", {}, element("b", {}, keepLetter(opponent(entry))), note(details(entry))),
    element("p", { className: `end ${word}` }, points || (isOver(entry) ? "" : entry.time || "à fixer")),
  );
}

const day = (entry) => element("time", { dateTime: entry.date }, formatDay(entry));
const opponent = (match) => (match.atHome ? match.away : match.home);

// Our points come first, whoever plays at home.
function result(match) {
  if (!match.score) return { word: "", points: "" };
  const points = match.score.split("-").map(Number);
  const [ours, theirs] = match.atHome ? points : points.reverse();
  const word = ours > theirs ? "gagné" : ours < theirs ? "perdu" : "";
  return { word, points: `${ours}–${theirs}` };
}

function details(match) {
  const parts = [];
  if (match.cup) parts.push(element("a", { href: cupPage(match) }, `${match.series}, ${match.round}`));
  else if (match.kind === "coupe") parts.push([match.series, match.round].filter(Boolean).join(", "));
  if (match.kind === "amical") parts.push("Amical");
  if (match.status) parts.push(match.status);
  if (!match.certain) parts.push("équipe à vérifier");
  if (match.movedFrom && !isOver(match)) parts.push(`déplacé, prévu d'abord ${formatMoment(match.movedFrom)}`);
  if (!isOver(match)) {
    if (match.atHome) parts.push("à domicile");
    if (match.venue && !(match.atHome && match.venue === usualVenue)) parts.push(venue(match.venue));
  }
  return parts;
}

function note(parts) {
  const line = element("small");
  parts.forEach((part, index) => {
    if (index) line.append(", ");
    line.append(index || typeof part !== "string" ? part : capitalize(part));
  });
  return line;
}

function venue(name) {
  const search = new URLSearchParams({ api: 1, query: `${name}, Belgique` });
  return element("a", { href: `https://www.google.com/maps/search/?${search}` }, name);
}

// Cups

function cupPage(match) {
  const ours = (match.atHome ? match.home : match.away).replace(/ \(\+\d+\)$/, "");
  return `coupe.html?${new URLSearchParams({ coupe: match.cup, equipe: ours })}`;
}

function showCups() {
  const latest = new Map(team.matches.filter(({ cup }) => cup).map((match) => [match.cup, match]));
  const icon = $("cup-icon").content;
  const rows = [...latest.values()].map((match) =>
    element("li", { className: "cup-row" },
      icon.cloneNode(true),
      element("a", { href: cupPage(match) }, match.series),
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
    setTimeout(() => ($("copy").textContent = "Copier"), 2500);
  };
}

// The address bar and the browser both keep the last team, to share it or to come back to it.

function remember() {
  const search = new URLSearchParams();
  if (club.value) search.set("club", club.value);
  if (team) search.set("equipe", team.slug);
  history.replaceState(null, "", club.value ? `?${search}` : location.pathname);
  document.title = team ? `${current.name} ${team.name}` : "entre-deux";
  try {
    if (team) localStorage.setItem("last", search);
  } catch {
    // Private browsing: too bad, the site asks for the club again next time.
  }
}

function lastVisit() {
  if (location.search) return location.search;
  try {
    return localStorage.getItem("last") ?? "";
  } catch {
    return "";
  }
}

function mostCommon(names) {
  const counts = Map.groupBy(names, (name) => name);
  return [...counts].sort((a, b) => b[1].length - a[1].length)[0]?.[0];
}

const capitalize = (text) => text && text[0].toUpperCase() + text.slice(1);

// Start

fill(province, [["", site.provinces.map(({ name }, index) => [name, index])]], "Province");
const wanted = new URLSearchParams(lastVisit());
select(wanted.get("club"));
showClub(wanted.get("equipe"));

province.addEventListener("change", () => {
  choose(province, province.value);
  fillClubs();
  choose(club, "");
  showClub();
});
club.addEventListener("change", () => {
  choose(club, club.value);
  showClub();
});

$("code").href = `https://github.com/${site.repository}`;
$("updated").textContent = `Dernière lecture ${readAt(site.updated)}.`;
setUpColours();
