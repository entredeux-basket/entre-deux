import { setUpColours } from "./colours.js";
import {
  $, calm, choose, element, fill, formatDay, load, longDay, morph, today,
} from "./common.js";
import { openMatch } from "./sheets.js";

const search = new URLSearchParams(location.search);
const cup = await load(`coupes/${encodeURIComponent(search.get("coupe"))}.json`);

const board = $("bracket");
const from = $("from"); // the first round on the page
const follow = $("team"); // the team whose path is lit

// The data is a tree, from the final back to the first round. `round` counts from the first one.

const sides = (tie) => [tie.home, tie.away];

function* walk(tie, round) {
  yield [tie, round];
  for (const { before } of sides(tie)) if (before) yield* walk(before, round - 1);
}

const byDate = ([a], [b]) => `${a.date} ${a.time}`.localeCompare(`${b.date} ${b.time}`);
const last = cup ? cup.rounds.length - 1 : 0;
const ties = cup ? cup.ties.flatMap((tie) => [...walk(tie, last)]).sort(byDate) : [];
const inRound = (wanted) => ties.filter(([tie, round]) => round === wanted && tie.date).map(([tie]) => tie);
const teams = [...new Set(ties.flatMap(([tie]) => sides(tie).map(({ team }) => team)))]
  .filter(Boolean)
  .sort((a, b) => a.localeCompare(b, "fr"));

// Drawing the tree. Each match comes after the two that led to it, as nested lists.

function branch(tie, round) {
  const item = element("li");
  const before = sides(tie).filter((side) => side.before && round > Number(from.value));
  if (before.length) {
    item.append(element("ul", {}, ...before.map((side) => branch(side.before, round - 1))));
  }
  const plate = element("article", { className: "tie", tie, round }, ...sides(tie).map((side) => line(tie, side)));
  if (tie.date) plate.append(element("p", { className: "when" }, ...when(tie)));
  if (tie.number) plate.prepend(opener(tie, round));
  plate.classList.toggle("open", !tie.over);
  plate.classList.toggle("empty", sides(tie).every(({ team }) => !team));
  plate.style.viewTransitionName = `tie-${tie.number ?? "final"}`;
  item.append(plate);
  return item;
}

// It lies under the names of the teams, and takes the clicks on the rest of the plate.
function opener(tie, round) {
  const button = element("button", { type: "button", className: "opener", onclick: () => show(tie, round) });
  const names = sides(tie).map(({ team }) => team || "à désigner");
  button.setAttribute("aria-label", `Infos du match ${names.join(" – ")}`);
  return button;
}

function show(tie, round) {
  openMatch({
    ...tie,
    ...cup.sheets[tie.number],
    title: `${cup.name}, ${cup.rounds[round].toLowerCase().replace(/s\b/g, "")}`,
    sides: sides(tie).map((side) => ({ ...side, kits: cup.shirts[side.team], notes: path(side, round - 1) })),
  });
}

// How a team got here, latest match first.
function path({ team, before }, round) {
  if (!before) return [];
  const [own, other] = before.home.team === team ? sides(before) : sides(before).reverse();
  const points = own.points == null ? "qualifié" : `${own.points}\u2060–\u2060${other.points}`;
  const known = team && own.team === team;
  const step = `${cup.rounds[round].replace(" de finale", "")} : ${points}${other.team ? ` contre ${other.team}` : ""}`;
  return [known && step, ...path({ team, before: own.before }, round - 1)].filter(Boolean);
}

function line(tie, side) {
  // Names can be cut short, but never the letter of the team.
  const [, name, letter = ""] = side.team.match(/^(.*?)( \w)?$/);
  const button = element("button", { type: "button", disabled: !side.team, title: side.team },
    element("span", {}, name || (tie.over ? "aucune équipe" : "")), letter.trim());
  if (side.bonus) button.append(element("small", { title: "Points d'avance au départ" }, `+${side.bonus}`));
  button.addEventListener("click", () => {
    choose(follow, follow.value === side.team ? "" : side.team);
    light();
  });
  const points = element("span", {}, side.points ?? "");
  const text = element("p", { className: side.won ? "won" : "", side }, button, points);
  text.classList.toggle("out", tie.over && !side.won);
  return text;
}

function when(tie) {
  const day = [formatDay(tie), tie.time && !tie.over && ` à ${tie.time}`, tie.status && `, ${tie.status}`];
  return [element("span", {}, ...day.filter(Boolean)), element("span", {}, tie.venue ?? "")];
}

function draw() {
  const start = Number(from.value);
  const heads = cup.rounds.slice(start).map((name, index) =>
    element("li", {}, element("b", {}, name), element("span", {}, period(inRound(start + index)))));
  const tree = element("ul", { className: "tree" }, ...cup.ties.map((tie) => branch(tie, last)));
  const links = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  board.style.setProperty("--rounds", cup.rounds.length - start);
  board.replaceChildren(element("ol", { className: "heads" }, ...heads), element("div", {}, links, tree));
  connect();
  light();
}

function period(matches) {
  if (!matches.length) return "date à fixer";
  const [first, end] = [matches[0], matches.at(-1)].map(formatDay);
  return first === end ? first : `${first} – ${end}`;
}

// Lines between the matches

function connect() {
  const svg = board.querySelector("svg");
  const frame = svg.parentElement.getBoundingClientRect();
  const paths = [...board.querySelectorAll(".tie")].flatMap((plate) =>
    [...plate.querySelectorAll("p:not(.when)")].map((text) => {
      const { before, team } = text.side;
      if (!before) return null;
      const end = text.getBoundingClientRect();
      const source = [...board.querySelectorAll(".tie")].find((other) => other.tie === before);
      const start = source?.getBoundingClientRect();
      const [x, y] = [plate.getBoundingClientRect().left - frame.left, end.top + end.height / 2 - frame.top];
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("pathLength", 1);
      path.setAttribute("d", start
        ? elbow(start.right - frame.left, start.top + start.height / 2 - frame.top, x, y)
        : `M${x - 18} ${y}H${x}`); // the rounds before are folded away
      path.classList.toggle("folded", !start);
      path.classList.toggle("lit", Boolean(team) && team === follow.value);
      return path;
    }),
  );
  svg.replaceChildren(...paths.filter(Boolean));
}

function elbow(x1, y1, x2, y2) {
  const middle = (x1 + x2) / 2;
  const radius = Math.min(10, Math.abs(y2 - y1) / 2, (x2 - x1) / 2);
  const turn = Math.sign(y2 - y1) * radius;
  return `M${x1} ${y1}H${middle - radius}q${radius} 0 ${radius} ${turn}V${y2 - turn}q0 ${turn} ${radius} ${turn}H${x2}`;
}

// The path of a team

function light() {
  const team = follow.value;
  for (const plate of board.querySelectorAll(".tie")) {
    plate.classList.toggle("lit", Boolean(team) && sides(plate.tie).some((side) => side.team === team));
  }
  for (const text of board.querySelectorAll(".tie p:not(.when)")) {
    text.classList.toggle("ours", Boolean(team) && text.side.team === team);
  }
  connect(); // lit matches also show their date and venue, so everything moves a little
  if (!calm.matches) {
    [...board.querySelectorAll("path.lit")].reverse().forEach((path, step) => path.animate(
      { strokeDasharray: ["0 1", "1 0"], opacity: [1, 1] },
      { duration: 350, delay: step * 300, easing: "ease-in-out", fill: "backwards" },
    ));
  }
  if (team) search.set("equipe", team);
  else search.delete("equipe");
  history.replaceState(null, "", `?${search}`);
}

// A team that is already out may only have played in rounds that are folded away.
function reveal() {
  const played = ties.filter(([tie]) => sides(tie).some(({ team }) => team === follow.value));
  const latest = Math.max(...played.map(([, round]) => round));
  if (follow.value && latest < Number(from.value)) choose(from, latest);
}

// Where the cup stands

function state() {
  const left = ties.filter(([tie]) => !tie.over);
  if (!left.length) {
    const winner = sides(cup.ties[0]).find(({ won }) => won);
    return winner ? `Victoire de ${winner.team}.` : "";
  }
  const round = Math.min(...left.map(([, round]) => round));
  const count = left.filter(([, other]) => other === round).length;
  const end = inRound(round).at(-1);
  const deadline = end && !end.week && end.date >= today ? ` d'ici le ${longDay(end.date)}` : "";
  return `${cup.rounds[round]} : ${count > 1 ? `${count} matchs` : "un match"} à jouer${deadline}.`;
}

// Start with the last round that was played, and what comes next. The rest is one click away.
function firstRound() {
  const played = ties.filter(([tie]) => tie.over).map(([, round]) => round);
  const open = ties.filter(([tie]) => !tie.over).map(([, round]) => round);
  return open.length ? Math.max(0, Math.min(...open) - 1) : Math.max(0, Math.max(...played) - 3);
}

if (cup) {
  document.title = `${cup.name}, entre-deux`;
  $("name").textContent = cup.name;
  $("state").textContent = state();
  $("source").href = cup.source;
  $("updated").textContent = `Dernière lecture le ${longDay(cup.read)}.`;
  $("choices").hidden = $("hint").hidden = false;
  const starts = cup.rounds.map((name, index) => [`Depuis ${/^\d/.test(name) ? "le" : "les"} ${name.toLowerCase()}`, index]);
  if (starts.length > 1) starts.pop(); // a final on its own is no tree
  fill(from, [["", starts]]);
  fill(follow, [["", teams.map((team) => [team, team])]], "Suivre une équipe");
  choose(from, firstRound());
  choose(follow, teams.includes(search.get("equipe")) ? search.get("equipe") : "");
  reveal();
  draw();

  from.addEventListener("change", () => morph(() => { choose(from, from.value); draw(); }));
  follow.addEventListener("change", () => morph(() => { choose(follow, follow.value); reveal(); draw(); }));
  document.fonts.ready.then(connect);
  new ResizeObserver(connect).observe(board);
} else {
  $("name").textContent = "Coupe introuvable";
  $("state").textContent = "Elle n'est peut-être pas encore lue. Reviens par la page de ton équipe.";
}
if (search.get("club")) {
  const page = new URLSearchParams({ club: search.get("club"), equipe: search.get("page") ?? "" });
  $("back").href = `./?${page}`;
  $("back").textContent = `Retour à ${search.get("club")}`;
  $("back").hidden = false;
}
setUpColours();
