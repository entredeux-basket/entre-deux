# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""What the federation only shows after a click on a match: shirts and addresses.

Every click is one more request for them, so we open as few matches as we can and never ask for
the same thing twice.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .matches import Match
from .teams import split_name

UNDECIDED = re.compile(r"Vainqueur |bye\b", re.I)
HEAD_START = re.compile(r" ?\(\+\d+\)$")
KIT = re.compile(r"maillot (?P<shirt>.+?) et short (?P<shorts>.+?)\)?$", re.I)


@dataclass(frozen=True)
class Sheet:
    kits: dict[str, list[str]]  # what the page says of the first and second shirts of each team
    address: str


@dataclass
class Sheets:
    season: int | None = None
    # By series, because the women and the men of a club can share a name but not a shirt.
    kits: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    # By venue, then by home team. Many clubs play in a "Hall Sportif Communal" of their own.
    addresses: dict[str, dict[str, str]] = field(default_factory=dict)

    def start(self, season: int | None) -> None:
        """Clubs can change shirts over the summer. Their buildings stay where they are."""
        if season and season != self.season:
            self.season = season
            self.kits = {}

    def is_missing(self, match: Match) -> bool:
        home = split_name(match.home)[0]
        # The page of a match without a venue never finishes loading.
        if not match.venue or not home or UNDECIDED.match(home):
            return False
        known = self.kits.get(_series(match), {})
        return home not in self.addresses.get(match.venue, {}) or any(
            team not in known for team in teams(match)
        )

    def add(self, match: Match, sheet: Sheet) -> None:
        kits = self.kits.setdefault(_series(match), {})
        for team in teams(match):
            kits.setdefault(team, sheet.kits.get(team, ["", ""]))
        address = re.sub(r"\s*,\s*", ", ", sheet.address)
        self.addresses.setdefault(match.venue, {})[split_name(match.home)[0]] = address

    def address(self, match: Match) -> str:
        return self.addresses.get(match.venue, {}).get(split_name(match.home)[0], "")

    def shirts(self, series: str) -> dict[str, list[dict[str, str]]]:
        """The colours of each team in a series: first the usual kit, then the spare one."""
        found = {team: _colours(kit) for team, kit in self.kits.get(series, {}).items()}
        return {team: kit for team, kit in found.items() if kit}


def teams(match: Match) -> list[str]:
    names = (HEAD_START.sub("", name) for name in (match.home, match.away))
    return [name for name in names if name and not UNDECIDED.match(name)]


def load(path: Path) -> Sheets:
    if not path.exists():
        return Sheets()
    return Sheets(**json.loads(path.read_text(encoding="utf-8")))


def save(path: Path, sheets: Sheets) -> None:
    content = {"season": sheets.season, "kits": sheets.kits, "addresses": sheets.addresses}
    text = json.dumps(content, ensure_ascii=False, indent=1, sort_keys=True)
    # The two shirts of a team fit on its line.
    text = re.sub(r"\[\s+(\".*?\"),\s+(\".*?\")\s+\]", r"[\1, \2]", text)
    path.write_text(text + "\n", encoding="utf-8")


def _series(match: Match) -> str:
    return match.number[:-3]


def _colours(kit: list[str]) -> list[dict[str, str]]:
    """Turn "maillot rouge et noir et short noir" into a shirt and shorts."""
    found = (KIT.search(text) for text in kit)
    return [
        {part: _plain(words) for part, words in kit.groupdict().items()} for kit in found if kit
    ]


def _plain(words: str) -> str:
    """Some clubs write more than a colour: "R2 hommes - noir (à domicile)"."""
    return re.sub(r"\(.*?\)", "", words).split(" - ")[-1].strip()
