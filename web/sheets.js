// The sheets that open over the page, for a match or for a team.

import { capitalize, element, formatLongDay, formatMoment, keepLetter, today } from "./common.js";
import { icon, shirt } from "./icons.js";

function open(className, heading, ...content) {
  const title = element("h2", { id: "sheet-title" }, heading);
  const sheet = element("dialog", { className: `sheet ${className}` },
    element("div", {},
      element("form", { method: "dialog" }, element("button", { ariaLabel: "Fermer" }, "×")),
      title,
      ...content.filter(Boolean),
    ),
  );
  sheet.setAttribute("aria-labelledby", title.id);
  // What is inside fills the whole sheet, so a click on the sheet itself lands next to it.
  sheet.addEventListener("click", (event) => { if (event.target === sheet) sheet.close(); });
  sheet.addEventListener("close", () => sheet.remove());
  document.body.append(sheet);
  sheet.showModal();
}

const link = (href, text, properties) => element("a", { href, target: "_blank", rel: "noopener", ...properties }, text);

const line = (name, text, small, links = []) =>
  element("li", {},
    icon(name),
    element("span", {}, text, small ? element("small", {}, small) : ""),
    links.length ? element("span", { className: "links" }, ...links) : "",
  );

// Places

const place = ({ venue, address }) => [venue, address || "Belgique"].join(", ");

export const googleMaps = (match) =>
  `https://www.google.com/maps/search/?${new URLSearchParams({ api: 1, query: place(match) })}`;

const appleMaps = (match) => `https://maps.apple.com/?${new URLSearchParams({ q: place(match) })}`;

const placeLine = (match) =>
  match.venue && line("place", match.venue, match.address?.replace(/, (\d{4}) /, ", $1\u00a0"), [
    link(googleMaps(match), "Google Maps"),
    link(appleMaps(match), "Plans"),
  ]);

// Colours

function kitLines(kits = []) {
  const say = ({ shirt, shorts }) => (shirt === shorts ? shirt : `${shirt}, short ${shorts}`);
  return kits.map((kit, index) => `${index ? "réserve : " : "maillot "}${say(kit)}`);
}

// A match. `sides` are the two teams, the home team first:
// { team, bonus, points, won, kits, notes }

export function openMatch(match) {
  const { sides, status, movedFrom } = match;
  const played = sides.some(({ points }) => points != null);
  const upcoming = !played && !match.over && match.date >= today;
  const middle = played ? sides.map(({ points }) => points).join("–") : match.time || (upcoming ? "à fixer" : "");
  const day = formatLongDay(match);

  open("match", match.title,
    element("p", {}, [day, status].filter(Boolean).join(", ")),
    movedFrom && upcoming && element("p", { className: "quiet" }, `Prévu d'abord ${formatMoment(movedFrom)}.`),
    element("div", { className: "teams" },
      side(sides[0]),
      element("p", { className: /\d/.test(middle) ? "clock" : "clock words" }, middle),
      side(sides[1]),
    ),
    element("ul", { className: "rows" },
      ...[placeLine(match), refereeLine(match, upcoming), upcoming && calendarLine(match)].filter(Boolean)),
    match.number && element("p", { className: "quiet" }, `Match n° ${match.number}`),
  );
}

function side({ team, bonus, won, kits, notes = [] }) {
  return element("div", { className: won ? "won" : "" },
    shirt(kits?.[0], 46),
    element("p", {}, element("b", {}, keepLetter(team || "À désigner"))),
    element("small", {},
      ...[...kitLines(kits), bonus && `${bonus} points d'avance`, ...notes]
        .filter(Boolean)
        .map((text) => element("span", {}, text))),
  );
}

// Only two of the organisers publish these names in a way we can follow.
function refereeLine({ referees = [], number = "" }, upcoming) {
  if (referees.length) return line("whistle", referees.join(" et "), "Arbitres");
  return upcoming && /^(NA|AW)/.test(number) && line("whistle", "Arbitres pas encore publiés");
}

// Adding a single match

function calendarLine(match) {
  if (match.week || !match.time || match.sides.some(({ team }) => !team)) return null;
  return line("calendar", "Ajouter à son agenda", "Ce match seulement, tel qu'il est prévu aujourd'hui", [
    link(googleEvent(match), "Google"),
    element("a", { href: `matchs/${match.number}.ics` }, "Apple"),
  ]);
}

function googleEvent(match) {
  const start = new Date(`${match.date}T${match.time}Z`); // local time, whatever the clock says
  const end = new Date(start.getTime() + 105 * 60_000);
  const compact = (date) => date.toISOString().slice(0, 19).replace(/[-:]/g, "");
  return `https://calendar.google.com/calendar/render?${new URLSearchParams({
    action: "TEMPLATE",
    text: match.sides.map(({ team }) => team).join(" – "),
    dates: `${compact(start)}/${compact(end)}`,
    ctz: "Europe/Brussels",
    location: place(match),
    details: `${match.title}\nMatch ${match.number}`,
  })}`;
}

// A team. `squad` comes from a file in the repository, because no federation page has it.

export function openTeam({ name, club, season, standing, venue, kits = [], squad, young, edit }) {
  const people = (title, rows) =>
    rows.length > 0 && element("section", {}, element("h3", {}, title), element("ul", { className: "people" }, ...rows));

  open("team", name,
    element("p", {}, [club, season && `saison ${season}`].filter(Boolean).join(", ")),
    element("ul", { className: "rows" },
      ...[
        standing && line("ranking", standing.text, standing.small),
        kits.length > 0 && kitLine(kits),
        venue && placeLine(venue),
      ].filter(Boolean)),
    squad && people("Staff", squad.staff.map(({ role, name }) =>
      element("li", {}, element("b", {}, name), element("small", {}, role)))),
    squad && people("Effectif", squad.players.map(({ number, name, position }) =>
      element("li", {}, element("span", {}, number), element("b", {}, name), element("small", {}, position)))),
    !squad?.staff.length && !squad?.players.length && element("section", {},
      element("h3", {}, young ? "Staff" : "Staff et effectif"),
      element("p", {}, young
        ? "L'AWBB ne les publie pas. Le club peut les ajouter ici, sans le nom des jeunes."
        : "L'AWBB ne les publie pas. Le club peut les ajouter ici, avec l'accord des personnes citées.")),
    element("p", {}, link(edit, squad ? "Modifier la fiche sur GitHub" : "Remplir la fiche sur GitHub")),
  );
}

function kitLine(kits) {
  const [usual, spare] = kitLines(kits);
  const row = line("place", capitalize(usual), spare);
  row.firstChild.replaceWith(shirt(kits[0], 25));
  return row;
}
