// The "Saison" tab: where the team stands in one competition, and its last matches there.

import { $, capitalize, choose, element, fill, formatDay, keepLetter, shortDate } from "./common.js";
import { shirt } from "./icons.js";

const AROUND = 3; // teams shown around ours before asking for the whole ranking
const LATEST = 5;

// `tools` are the functions of the page itself: { row, result, opponent, isOver, show, cupPage }
export function showSeason(club, team, tools) {
  const menu = $("competition");
  const { competitions } = team;
  const group = (kind) => competitions.filter((one) => one.kind === kind).map(({ name, code }) => [name, code]);
  fill(menu, [["Championnat", group("championnat")], ["Coupe", group("coupe")]]);
  menu.onchange = () => {
    choose(menu, menu.value);
    showCompetition(club, team, competitions.find(({ code }) => code === menu.value), tools);
  };
  if (competitions.length) {
    choose(menu, competitions[0].code);
    menu.onchange();
  } else {
    menu.previousElementSibling.textContent = "Pas encore de compétition";
    for (const id of ["ranking", "latest"]) $(id).replaceChildren();
  }
}

function showCompetition(club, team, { code, kind }, tools) {
  const matches = team.matches.filter((match) => match.code === code);
  if (kind === "coupe") {
    showPath(matches, club.shirts[code] ?? {}, tools);
    $("latest").replaceChildren();
  } else {
    showRanking(club.rankings[code], ourName(matches), club.shirts[code] ?? {});
    showLatest(matches, club.shirts[code] ?? {}, tools);
  }
}

const ourName = ([match]) => (match.atHome ? match.home : match.away);

const more = (text, onclick) => element("button", { type: "button", className: "more", onclick }, text);

// Championship

export const hasPoints = ({ played, scored }) => !played || scored > 0;

const signed = (number) => (number > 0 ? `+${number}` : `${number}`.replace("-", "−"));

function showRanking(ranking, ours, shirts, whole = false) {
  const head = element("h2", {}, "Classement");
  if (!ranking) {
    $("ranking").replaceChildren(head, element("p", {}, "Pas encore de classement pour cette série."));
    return;
  }
  const { table } = ranking;
  const place = table.findIndex(({ team }) => team === ours);
  const first = Math.max(0, Math.min(place - 1, table.length - AROUND));
  const rows = whole ? table : table.slice(first, first + AROUND);

  const cell = (text, className = "") => element("td", { className }, text);
  const line = (row) => element("tr", { className: row.team === ours ? "ours" : "" },
    cell(hasPoints(row) ? row.rank : "–"),
    element("th", { scope: "row" }, element("span", {}, shirt(shirts[row.team]?.[0], 22), keepLetter(row.team))),
    cell(row.played),
    cell(row.won, "extra"),
    cell(row.lost, "extra"),
    cell(hasPoints(row) ? signed(row.scored - row.conceded) : "–"),
    cell(hasPoints(row) ? row.points : "–", "points"),
  );
  const column = (text, title, className = "") => element("th", { scope: "col", title, className }, text);
  $("ranking").replaceChildren(
    element("table", {},
      element("thead", {}, element("tr", {},
        element("th", { scope: "col", colSpan: 2 }, head),
        column("J", "Matchs joués"),
        column("V", "Victoires", "extra"),
        column("D", "Défaites", "extra"),
        column("Diff.", "Points marqués moins points encaissés"),
        column("Pts", "Points au classement"))),
      element("tbody", {}, ...rows.map(line))),
    rows.every(hasPoints) ? "" : element("p", { className: "quiet" }, "Un tiret : l'AWBB ne donne pas de points à cette équipe."),
    more(whole ? "Réduire" : "Tout voir", () => showRanking(ranking, ours, shirts, !whole)),
  );
}

function showLatest(matches, shirts, tools, whole = false) {
  const played = matches.filter(({ score }) => score);
  const content = [element("h2", {}, "Derniers matchs")];
  if (!played.length) content.push(element("p", {}, "Pas encore de résultat."));
  else if (whole) content.push(element("ol", {}, ...played.toReversed().map(tools.row)));
  else {
    content.push(element("ol", { className: "columns" }, ...played.slice(-LATEST).map((match) => {
      const { word, points } = tools.result(match);
      const [ours, theirs] = points.split("–");
      const team = tools.opponent(match);
      const button = element("button", { type: "button", title: team, onclick: () => tools.show(match) },
        element("time", { dateTime: match.date }, match.date ? shortDate(match.date) : ""),
        shirt(shirts[team]?.[0], 30),
        element("span", {}, element("b", {}, ours), `–${theirs}`),
        element("small", {}, keepLetter(nickname(team))));
      button.setAttribute("aria-label", `${team}, ${word} ${points}`);
      return element("li", { className: word }, button);
    })));
  }
  if (played.length > LATEST || whole) {
    content.push(more(whole ? "Réduire" : "Tout voir", () => showLatest(matches, shirts, tools, !whole)));
  }
  $("latest").replaceChildren(...content);
}

// "Royal BC Éghezée A" is known as "Éghezée A", which is all that fits in a narrow column.
const nickname = (team) =>
  team.replace(/^(?:(?:Royale?|Basket|Club|[A-Z]{2,4}) |(?:[A-Z]\.){2,4} ?)+(?=\S{2})/, "");

// Cup

function showPath(matches, shirts, tools) {
  const line = (match) => {
    const { word, points } = tools.result(match);
    const team = tools.opponent(match);
    return element("tr", { className: tools.isOver(match) ? "" : "ours" },
      element("th", { scope: "row" },
        element("button", { type: "button", onclick: () => tools.show(match) },
          shirt(shirts[team]?.[0], 22),
          element("span", {}, keepLetter(team || "À désigner"), element("small", {}, capitalize(match.round))))),
      element("td", { className: `end ${word}` }, points || match.status || formatDay(match)));
  };
  const last = matches.at(-1);
  $("ranking").replaceChildren(
    element("table", { className: "path" },
      element("thead", {}, element("tr", {},
        element("th", { scope: "col", colSpan: 2 }, element("h2", {}, "Parcours")))),
      element("tbody", {}, ...matches.map(line))),
    last.tree ? element("a", { className: "more", href: tools.cupPage(last) }, "Voir tout le tableau") : "",
  );
}
