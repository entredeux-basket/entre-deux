// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// The sheet of a match, which opens over the page.

import { element, formatLongDay, formatMoment, keepLetter, today } from "./common.js";
import { raise } from "./cursor.js";
import { icon } from "./icons.js";
import { shirt } from "./shirts.js";

function open(heading, ...content) {
  const title = element("h2", { id: "sheet-title" }, heading);
  const sheet = element("dialog", { className: "sheet" },
    element("div", {},
      element("form", { method: "dialog" }, element("button", { ariaLabel: "Fermer" }, icon("close", 24))),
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
  raise();
}

const link = (href, text) => element("a", { href, target: "_blank", rel: "noopener" }, text);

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

// "Rue de la Rénovation, 8, 5380 Noville" without the first comma, and cut in the right place.
const tidy = (address = "") =>
  address.replace(/, (\d+\w?), (?=\d{4} )/, "\u00a0$1, ").replace(/, (\d{4}) /, ", $1\u00a0");

export const placeLine = (match) =>
  line("place", match.venue, tidy(match.address), [
    link(googleMaps(match), "Google Maps"),
    link(appleMaps(match), "Plans"),
  ]);

// `sides` are the two teams, the home team first: { team, bonus, points, won, kits, note }

export function openMatch(match) {
  const { sides, status, movedFrom } = match;
  const played = sides.some(({ points }) => points != null);
  const upcoming = !played && !match.over && match.date >= today;
  const middle = played ? sides.map(({ points }) => points).join("–") : match.time || (upcoming ? "à fixer" : "");
  const day = formatLongDay(match);

  open(match.title,
    element("p", {}, [day, status].filter(Boolean).join(", ")),
    movedFrom && upcoming && element("p", { className: "quiet" }, `Prévu d'abord ${formatMoment(movedFrom)}.`),
    element("div", { className: "teams" },
      side(sides[0]),
      element("p", { className: /\d/.test(middle) ? "clock" : "clock words" }, middle),
      side(sides[1]),
    ),
    element("ul", { className: "rows" }, ...[
      match.venue && placeLine(match), refereeLine(match, upcoming), upcoming && calendarLine(match),
    ].filter(Boolean)),
    match.number && element("p", { className: "quiet" }, `Match n° ${match.number}`),
  );
}

function side({ team, bonus, won, kits, note }) {
  const small = [bonus && `${bonus} points d'avance`, note].filter(Boolean).join(", ");
  return element("div", { className: won ? "won" : "" },
    shirt(kits?.[0], 124),
    element("p", {}, element("b", {}, keepLetter(team || "À désigner"))),
    small && element("small", {}, small),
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
  return line("calendar", "Ajouter à ton agenda", "Seulement ce match, tel qu'il est prévu aujourd'hui", [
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
