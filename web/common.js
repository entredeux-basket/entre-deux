// What the two pages share.

export const $ = (id) => document.getElementById(id);

export const today = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Brussels" }).format();

export const load = async (path) => {
  const response = await fetch(path, { cache: "no-cache" });
  return response.ok ? response.json() : null;
};

export function element(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children);
  return node;
}

export const calm = matchMedia("(prefers-reduced-motion: reduce)");

// Let the browser animate from the old layout to the new one, when it knows how to.
export function morph(update) {
  if (!document.startViewTransition || calm.matches) update();
  else document.startViewTransition(update);
}

// Menus look like plain text: the real menu lies on top of it, transparent.

export function fill(select, groups, placeholder = "") {
  const nodes = placeholder ? [new Option(placeholder, "")] : [];
  for (const [label, options] of groups) {
    if (!options.length) continue;
    const parent = element("optgroup", { label }, ...options.map((option) => new Option(...option)));
    nodes.push(...(label ? [parent] : parent.children));
  }
  select.replaceChildren(...nodes);
  select.disabled = nodes.length < 2;
}

export function choose(select, value) {
  select.value = value;
  if (select.selectedIndex < 0) select.selectedIndex = 0;
  select.previousElementSibling.textContent = select.selectedOptions[0]?.text ?? "";
}

// Dates

const format = (options) => {
  const formatter = new Intl.DateTimeFormat("fr-BE", options);
  return (date) => formatter.format(new Date(`${date}T12:00`));
};
export const month = format({ month: "long" });
export const longDay = format({ weekday: "long", day: "numeric", month: "long" });
const shortDay = format({ weekday: "short", day: "numeric", month: "short" });
const dayOnly = format({ day: "numeric", month: "short" });
export const shortDate = format({ day: "2-digit", month: "2-digit" });

// A cup match that is not planned yet only has the week it will be played in.

export function formatDay(match) {
  if (!match.date) return match.score ? "non joué" : "à fixer";
  return match.week ? `sem. du ${dayOnly(match.date)}` : shortDay(match.date);
}

export function formatLongDay(match) {
  if (!match.date) return "date à fixer";
  return match.week ? `semaine du ${longDay(match.date)}` : longDay(match.date);
}

export function formatMoment(moment) {
  const [date, time] = moment.split(" ");
  return `le ${longDay(date)}${time ? ` à ${time}` : ""}`;
}

export const readAt = (stamp) =>
  formatMoment(new Date(stamp).toLocaleString("sv-SE", { timeZone: "Europe/Brussels" }).slice(0, 16));

export const capitalize = (text) => text && text[0].toUpperCase() + text.slice(1);

export const keepLetter = (team) => team.replace(/ (\w)(?= |$)/, "\u00a0$1"); // no lone "A" on the next line
