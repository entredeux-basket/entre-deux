// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Try other palettes on the live page. Nothing changes for anyone else: to keep one, copy the
// lines it gives into theme.toml.

import { element, load } from "./common.js";
import { icon } from "./icons.js";

const ROLES = { wall: "Mur", card: "Petit carré", panel: "Grand carré", light: "Lumière", text: "Texte" };
const KEY = "palette";

const codes = (source) => source.toLowerCase().match(/(?<![0-9a-f])[0-9a-f]{6}(?![0-9a-f])/g) ?? [];

function apply({ palette, colours, gradient = true }) {
  const found = codes(palette);
  for (const [role, choice] of Object.entries(colours)) {
    const code = typeof choice === "string" ? codes(choice)[0] : found[(choice - 1) % found.length];
    document.documentElement.style.setProperty(`--${role}`, `#${code}`);
  }
  document.documentElement.style.setProperty("--gradient", Number(gradient));
}

function recall() {
  try {
    return JSON.parse(localStorage.getItem(KEY));
  } catch {
    return null;
  }
}

function keep(theme) {
  try {
    if (theme) localStorage.setItem(KEY, JSON.stringify(theme));
    else localStorage.removeItem(KEY);
  } catch {
    // Private browsing: the colours last until the page is closed.
  }
}

export function setUpColours() {
  const tried = recall();
  if (tried) apply(tried);
  document.getElementById("colours").addEventListener("click", async () => {
    open(await load("theme.json"));
  });
}

function open(original) {
  document.querySelector(".colours")?.remove();
  let theme = recall() ?? structuredClone(original);

  const source = element("input", { type: "url", value: theme.palette, spellcheck: false });
  const grid = element("div", { className: "swatches" });
  const gradient = element("input", {
    type: "checkbox",
    role: "switch",
    onchange: () => update({ gradient: gradient.checked }),
  });
  const button = (text, onclick) => element("button", { type: "button", onclick }, text);
  const copy = button("Copier pour theme.toml", async () => {
    await navigator.clipboard.writeText(toToml(theme));
    copy.textContent = "Copié";
    setTimeout(() => (copy.textContent = "Copier pour theme.toml"), 2500);
  });

  const update = (changes) => {
    theme = { ...theme, ...changes };
    apply(theme);
    keep(theme);
    show();
  };

  function show() {
    gradient.checked = theme.gradient ?? true;
    const palette = codes(theme.palette);
    grid.replaceChildren(...Object.entries(ROLES).map(([role, name]) =>
      element("fieldset", {}, element("legend", {}, name), ...palette.map((code, index) => {
        const swatch = element("input", {
          type: "radio",
          name: role,
          checked: (theme.colours[role] - 1) % palette.length === index,
          ariaLabel: `${name} en #${code}`,
          onchange: () => update({ colours: { ...theme.colours, [role]: index + 1 } }),
        });
        swatch.style.setProperty("--swatch", `#${code}`);
        return swatch;
      }))));
  }

  source.addEventListener("input", () => {
    if (codes(source.value).length) update({ palette: source.value });
  });

  const panel = element("dialog", { className: "colours" },
    element("form", { method: "dialog" }, element("button", { ariaLabel: "Fermer" }, icon("close", 22))),
    element("label", {}, "Colle une palette de coolors.co", source),
    grid,
    element("label", { className: "switch" }, "Dégradé", gradient),
    element("p", {},
      button("Mélanger", () => {
        const pick = () => 1 + Math.floor(Math.random() * codes(theme.palette).length);
        update({ colours: Object.fromEntries(Object.keys(ROLES).map((role) => [role, pick()])) });
      }),
      button("Revenir au site", () => {
        source.value = original.palette;
        update(structuredClone(original));
        keep(null);
      }),
      copy,
    ),
  );
  show();
  document.body.append(panel);
  panel.show();
}

function toToml({ palette, colours, gradient = true }) {
  const lines = Object.entries(colours).map(([role, choice]) => `${role} = ${JSON.stringify(choice)}`);
  return [`palette = ${JSON.stringify(palette)}`, `gradient = ${gradient}`, "", "[colours]", ...lines, ""].join("\n");
}
