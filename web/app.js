const $ = (id) => document.getElementById(id);
const [province, club, team] = [$("province"), $("club"), $("team")];

const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Brussels" }).format();
const shortDay = new Intl.DateTimeFormat("fr-BE", { weekday: "short", day: "numeric", month: "short" });
const longDay = new Intl.DateTimeFormat("fr-BE", { weekday: "long", day: "numeric", month: "long" });

const site = await (await fetch("index.json", { cache: "no-cache" })).json();
let current = null; // the matches of the selected club

// Menus

function fill(select, groups, placeholder) {
  const nodes = [new Option(placeholder, "")];
  for (const [label, options] of groups) {
    if (!options.length) continue;
    const parent = document.createElement("optgroup");
    parent.label = label;
    parent.append(...options.map(([text, value]) => new Option(text, value)));
    nodes.push(...(label ? [parent] : parent.children));
  }
  select.replaceChildren(...nodes);
  select.disabled = nodes.length === 1;
}

function fillClubs() {
  const names = site.provinces[province.value]?.clubs ?? [];
  const [followed, others] = [true, false].map((wanted) =>
    names.filter((name) => (name in site.followed) === wanted).map((name) => [name, name]),
  );
  fill(club, [["Déjà suivis", followed], ["À ajouter", others]], "Choisis un club");
  if (followed.length === 1) club.value = followed[0][0];
}

// Showing a club, then one of its teams

async function showClub(wantedTeam) {
  const name = club.value;
  const folder = site.followed[name];
  const loaded = folder ? await (await fetch(`${folder}/matches.json`, { cache: "no-cache" })).json() : null;
  if (name !== club.value) return; // another club was picked in the meantime
  current = loaded;

  const teams = current?.teams ?? [];
  const options = teams.map(({ name, slug, series }) => [series ? `${name}, ${series}` : name, slug]);
  fill(team, [["", options]], name && !folder ? "Club pas encore suivi" : "Choisis une équipe");
  if (teams.length) team.value = teams.some(({ slug }) => slug === wantedTeam) ? wantedTeam : teams[0].slug;

  $("request").hidden = !name || Boolean(folder);
  $("request-title").textContent = `${name} n'est pas encore suivi`;
  $("request-link").href = `https://github.com/${site.repository}/issues/new?${new URLSearchParams({
    title: `Ajouter ${name}`,
    body: "Envoie cette demande sans rien changer : le club sera ajouté au site.",
  })}`;
  $("source").href = current?.source ?? "https://www.awbb.be/competitions-awbb/";
  showTeam();
}

function showTeam() {
  const shown = current?.teams.find(({ slug }) => slug === team.value);
  const entries = shown ? [...shown.matches, ...shown.days] : [];
  const isOver = (entry) => entry.date && (entry.date < today || Boolean(entry.score));
  const upcoming = entries.filter((entry) => !isOver(entry)).sort(byDate);
  const results = entries.filter(isOver).sort(byDate).reverse();

  showNext(upcoming.find((entry) => entry.home && entry.date && entry.status !== "remis"));
  showRows("upcoming", upcoming);
  showRows("results", results);
  $("calendar").hidden = !shown;
  $("message").textContent = message(shown, upcoming);
  if (shown) offerCalendar(`${site.followed[club.value]}/${shown.slug}.ics`);
  document.title = shown ? `${current.name} ${shown.name}` : "entre-deux";
  remember(shown);
}

function message(shown, upcoming) {
  if (!club.value) return "Choisis un club pour voir ses équipes.";
  if (!current) return "";
  if (!current.upToDate) return "La dernière lecture du site de l'AWBB a échoué. Voici la précédente.";
  if (!shown) return "Choisis une équipe.";
  return upcoming.length ? "" : "Aucun match prévu pour l'instant.";
}

const moment = ({ date, time }) => `${date || "9999"} ${time ?? ""}`;
const byDate = (a, b) => moment(a).localeCompare(moment(b));

function showNext(match) {
  $("next-home").textContent = match ? keepLetter(match.home) : "";
  $("next-away").textContent = match ? keepLetter(match.away) : "";
  $("next-date").textContent = match ? formatDay(match.date) : "";
  $("next-time").textContent = match?.time ?? "";
  $("next-venue").textContent = match?.venue ?? "";
}

function showRows(id, entries) {
  $(id).hidden = !entries.length;
  $(id).querySelector("tbody").replaceChildren(...entries.map(row));
}

function row(entry) {
  const cells = entry.home
    ? [formatDay(entry.date), entry.date < today || entry.score ? result(entry) : entry.time,
       [...teams(entry), ...remarks(entry)], venue(entry.venue)]
    : [formatDay(entry.date), "", [entry.name, note(entry.note)], ""];
  const tr = document.createElement("tr");
  for (const content of cells) tr.insertCell().append(...[content].flat());
  return tr;
}

function teams(match) {
  const [home, away] = [keepLetter(match.home), keepLetter(match.away)];
  const opponent = (textContent) => element("span", { className: "opponent", textContent });
  return match.atHome ? [home, " – ", opponent(away)] : [opponent(home), " – ", away];
}

// A plain championship match needs no comment, everything else does.
function remarks(match) {
  const lines = [];
  if (match.kind === "coupe") lines.push(match.series + (match.round && `, tour ${match.round}`));
  if (match.kind === "amical") lines.push("Amical");
  if (!match.certain) lines.push("équipe à vérifier");
  if (match.status) lines.push(match.status);
  if (match.movedFrom && match.date >= today) {
    lines.push(`déplacé, prévu d'abord ${formatMoment(match.movedFrom)}`);
  }
  return lines.length ? [note(capitalize(lines.join(", ")))] : [];
}

function result(match) {
  if (!match.score) return "";
  const [home, away] = match.score.split("-").map(Number);
  const won = match.atHome ? home > away : away > home;
  return `${home}–${away}${home === away ? "" : won ? " gagné" : " perdu"}`;
}

function venue(name) {
  if (!name) return "";
  const search = new URLSearchParams({ api: 1, query: `${name}, Belgique` });
  return element("a", { textContent: name, href: `https://www.google.com/maps/search/?${search}` });
}

// Subscribing

function offerCalendar(path) {
  const address = new URL(path, document.baseURI).href;
  const webcal = address.replace(/^https?/, "webcal");
  $("google").href = `https://calendar.google.com/calendar/render?${new URLSearchParams({ cid: webcal })}`;
  $("apple").href = webcal;
  $("copy").onclick = async () => {
    await navigator.clipboard.writeText(address);
    $("copy").textContent = "Adresse copiée";
    setTimeout(() => ($("copy").textContent = "Copier l'adresse"), 2500);
  };
}

// The address bar and the browser both keep the last team, to share it or to come back to it.

function remember(shown) {
  const search = new URLSearchParams();
  if (club.value) search.set("club", club.value);
  if (shown) search.set("equipe", shown.slug);
  history.replaceState(null, "", club.value ? `?${search}` : location.pathname);
  try {
    if (shown) localStorage.setItem("last", search);
  } catch {
    // Private browsing: too bad, the site opens on the first team next time.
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

// Small helpers

const element = (tag, properties) => Object.assign(document.createElement(tag), properties);
const note = (text) => element("span", { className: "note", textContent: text });
const capitalize = (text) => text[0].toUpperCase() + text.slice(1);
const keepLetter = (team) => team.replace(/ (\w)(?= |$)/, "\u00a0$1"); // no lone "A" on the next line
const formatDay = (date) => (date ? shortDay.format(new Date(`${date}T12:00`)) : "À fixer");

function formatMoment(moment) {
  const [date, time] = moment.split(" ");
  return `le ${longDay.format(new Date(`${date}T12:00`))}${time ? ` à ${time}` : ""}`;
}

// Start

const wanted = new URLSearchParams(lastVisit());
const known = (name) => site.provinces.findIndex(({ clubs }) => clubs.includes(name));
const first = known(wanted.get("club")) >= 0 ? wanted.get("club") : Object.keys(site.followed)[0];

fill(province, [["", site.provinces.map(({ name }, index) => [name, index])]], "Choisis une province");
if (first) province.value = known(first);
fillClubs();
if (first) club.value = first;
showClub(wanted.get("equipe"));

province.addEventListener("change", () => { fillClubs(); showClub(); });
club.addEventListener("change", () => showClub());
team.addEventListener("change", showTeam);

$("code").href = `https://github.com/${site.repository}`;
$("updated").textContent = `Dernière lecture ${formatMoment(
  new Date(site.updated).toLocaleString("sv-SE", { timeZone: "Europe/Brussels" }).slice(0, 16),
)}.`;
