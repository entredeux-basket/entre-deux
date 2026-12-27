// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// The "À propos" tab: where the team plays, and who it is made of.

import { $, element } from "./common.js";
import { placeLine } from "./sheets.js";
import { shirt } from "./shirts.js";

const section = (title, ...content) => element("section", {}, element("h2", {}, title), ...content);

const people = (title, list, describe) =>
  list.length > 0 && section(title, element("ul", { className: "people" },
    ...list.map((person) => element("li", {}, ...describe(person)))));

// `squad` comes from a file in the repository, because the AWBB does not publish any of it.
export function showAbout({ name, club, season, venue, kit, squad, young, edit }) {
  const { staff = [], players = [] } = squad ?? {};
  $("about").replaceChildren(...[
    element("div", { className: "identity" },
      shirt(kit, 150),
      element("div", {},
        element("h2", {}, name),
        element("p", {}, club, season && element("small", {}, `Saison ${season}`)))),
    venue && section("Salle", element("ul", { className: "rows" }, placeLine(venue))),
    people("Staff", staff, ({ role, name }) => [element("b", {}, name), element("small", {}, role)]),
    people("Effectif", players, ({ number, name, position }) =>
      [element("span", {}, number ?? ""), element("b", {}, name), element("small", {}, position ?? "")]),
    !staff.length && !players.length && section(young ? "Staff" : "Staff et effectif",
      element("p", {}, young
        ? "L'AWBB ne les publie pas. Le club peut les ajouter ici, sans le nom des jeunes."
        : "L'AWBB ne les publie pas. Le club peut les ajouter ici, avec l'accord des personnes citées.")),
    element("a", { className: "more", href: edit, target: "_blank", rel: "noopener" },
      squad ? "Modifier la fiche sur GitHub" : "Remplir la fiche sur GitHub"),
  ].filter(Boolean));
}
