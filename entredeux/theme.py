# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Turn theme.toml into the colours of the website.

A palette gives the hues. How light or dark each of them gets on the page is up to style.css, so
that the text stays readable whatever the palette.
"""

from __future__ import annotations

import re

CODE = re.compile(r"(?<![0-9a-f])[0-9a-f]{6}(?![0-9a-f])")


def read_palette(source: str) -> list[str]:
    """The codes in an address such as https://coolors.co/8da7be-554640, or in a plain list."""
    codes = CODE.findall(source.lower())
    if not codes:
        raise ValueError(f"no colour in « {source} »")
    return [f"#{code}" for code in codes]


def stylesheet(theme: dict) -> str:
    palette = read_palette(theme["palette"])
    lines = [f"  --{role}: {_pick(palette, choice)};" for role, choice in theme["colours"].items()]
    lines.append(f"  --gradient: {int(theme.get('gradient', True))};")
    return "\n".join([":root {", *lines, "}", ""])


def _pick(palette: list[str], choice: int | str) -> str:
    if isinstance(choice, str):
        return read_palette(choice)[0]
    # Counting starts over at the end, so that shorter palettes work as well.
    return palette[(choice - 1) % len(palette)]
