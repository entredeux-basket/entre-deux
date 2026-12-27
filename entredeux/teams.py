# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Work out which team plays which match.

The federation names teams after their club and a letter, but a club can have a "BC Fernelmont A"
among the women, the men and the under-16s. Only the name of the series tells them apart, and
every province has its own way of writing it.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date

from .matches import Match

log = logging.getLogger(__name__)

SENIORS = 99

FRIENDLY = re.compile(r"amica|oefenw", re.I)
CUP = re.compile(r"coupe|poule|cprov|bbwcu|\bCS[HD]\b|\bCU\d", re.I)
WOMEN = re.compile(r"dames|filles|women|\bDD\b|\bCSD\b|\bTDW|U\d+ ?[DF]\b", re.I)
MEN = re.compile(r"hommes|messieurs|gar[cç]ons|\bmen\b|\bHH\b|\bMM\b|\bCSH\b|U\d+ ?[HG]\b", re.I)

# Whose cup it is, from the first letters of the match numbers.
CUP_OWNERS = {
    "AW": "AWBB",
    "BN": "de Belgique",
    "BW": "du Brabant",
    "HA": "du Hainaut",
    "LG": "de Liège",
    "LU": "du Luxembourg",
    "NA": "de Namur",
}

# Club, letter if it has several teams, then the head start given in some cup matches.
TEAM_NAME = re.compile(r"(.*?)(?: ([A-Z]|\d))?(?: \(\+\d+\))?")


@dataclass(frozen=True)
class Series:
    kind: str  # championnat, coupe or amical
    ages: range
    women: bool | None  # None when the name leaves it open

    @classmethod
    def parse(cls, name: str) -> Series:
        if FRIENDLY.search(name):
            kind = "amical"
        elif CUP.search(name):
            kind = "coupe"
        else:
            kind = "championnat"

        found = [int(age) for age in re.findall(r"U ?(\d{1,2})", name)]
        if found:
            ages = range(min(found), max(found) + 1)
        elif "jeunes" in name.lower():
            ages = range(13, 22)
        else:
            ages = range(SENIORS, SENIORS + 1)

        if MEN.search(name):
            women = False
        elif WOMEN.search(name):
            women = True
        elif kind == "amical" or (kind == "coupe" and SENIORS in ages):
            women = None
        else:
            women = False  # "U16 - Série A" is the boys' series, next to "U16 Filles"
        return cls(kind, ages, women)

    def accepts(self, team: Team) -> bool:
        return team.age in self.ages and self.women in (None, team.women)


@dataclass(frozen=True)
class Team:
    age: int
    women: bool
    letter: str
    # Young teams play for their province or for the region, and both levels have a team "A".
    regional: bool = False

    @property
    def label(self) -> str:
        return f"{self.group} {self.variant}".strip()

    @property
    def group(self) -> str:
        if self.age == SENIORS:
            return "Dames" if self.women else "Messieurs"
        return f"U{self.age}"

    @property
    def variant(self) -> str:
        """What sets a team apart within its group."""
        words = []
        if self.age != SENIORS and self.women:
            words.append("filles")
        elif 12 < self.age < 21:
            words.append("garçons")
        if self.letter:
            words.append(self.letter)
        if self.regional:
            words.append("(régional)")
        return " ".join(words)

    @property
    def order(self) -> tuple:
        return (-self.age, not self.women, self.letter, self.regional)


@dataclass(frozen=True)
class Fixture:
    """A match, seen from one of our teams."""

    match: Match
    kind: str
    at_home: bool
    certain: bool = True


def is_provisional(match: Match) -> bool:
    """A cup match waits for its date on the Monday before its weekend, at midnight or 18:00."""
    return (
        bool(match.date)
        and date.fromisoformat(match.date).weekday() == 0
        and match.time in ("", "18:00")
        and not (match.score or match.status)
        and Series.parse(match.series).kind == "coupe"
    )


def level(match: Match) -> str:
    """The competition as people call it, such as "Championnat P1" or "Coupe de Namur Dames"."""
    series = Series.parse(match.series)
    if series.kind == "championnat":
        return f"Championnat {_short_series(match.series)}"
    if series.kind == "amical":
        return "Amical"
    if SENIORS in series.ages:
        who = "Dames" if series.women else "Messieurs"
    else:
        who = f"U{series.ages[-1]}" + (" filles" if series.women else "")
    name = f"Coupe {CUP_OWNERS.get(match.number[:2], '')} {who}".replace("  ", " ")
    _, _, stage = match.series.partition(" - ")
    return f"{name}, {stage[0].lower()}{stage[1:]}" if stage else name


def _short_series(name: str) -> str:
    """The team is already on the page, so its age is enough: no "garçons" and no "filles"."""
    name = re.sub(r"\bPU ?(?=\d)", "U", name, flags=re.I)
    name = re.sub(r"\bProvincial (?=[123]\b)", "P", name)
    name = re.sub(r"\bProvincial ", "", name)
    name = re.sub(r"\bU(\d+) ?(?:[HGFD]\b|MX ?)", r"U\1 ", name).replace("  ", " ")
    words = r" ?\b(?:dames|messieurs|hommes|gar[cç]ons(?: et mixtes)?|filles|mixtes?)\b"
    name = re.sub(words, "", name, flags=re.I)
    name = re.sub(r"(\d)ème tour", r"\1e tour", name)
    name = re.sub(r"(?: -|,)? Série\b", ", série", name)
    return name.strip(" $")


def by_team(matches: list[Match], club: str) -> dict[Team, list[Fixture]]:
    """Share out the matches of a club between its teams, in the order of the menu."""
    ours = _own_name(matches, club)
    sides = [
        (match, Series.parse(match.series), letter, at_home)
        for match in matches
        for at_home, name in ((True, match.home), (False, match.away))
        for base, letter in [split_name(name)]
        if base == ours
    ]
    teams: dict[Team, list[Fixture]] = defaultdict(list)

    # The championship tells which teams exist.
    for match, series, letter, at_home in sides:
        if series.kind == "championnat":
            teams[_team(match, series, letter)].append(Fixture(match, series.kind, at_home))

    # Cup matches go to the team with the same letter, at the same level if both have one.
    # Some teams only play in a cup.
    for match, series, letter, at_home in sides:
        if series.kind == "coupe":
            found = _lookup(teams, series, letter)
            found = [team for team in found if team.regional == _is_regional(match)] or found
            if not found and series.women is not None:
                found = [_team(match, series, letter)]
            _share(teams, found, match, series, at_home)

    # Others were entered and then withdrew before their first match.
    for team in [team for team, fixtures in teams.items() if _never_played(fixtures)]:
        del teams[team]

    # Friendlies do not say whether the men or the women play, so several teams may match.
    for match, series, letter, at_home in sides:
        if series.kind == "amical":
            _share(teams, _lookup(teams, series, letter), match, series, at_home)

    for fixtures in teams.values():
        fixtures.sort(key=lambda fixture: (fixture.match.date or "9999", fixture.match.time))
    return dict(sorted(teams.items(), key=lambda item: item[0].order))


def split_name(name: str) -> tuple[str, str]:
    """Club and letter of a team: "BC Boninne D (+8)" gives "BC Boninne" and "D"."""
    club, letter = TEAM_NAME.fullmatch(name).groups()
    return club, letter or ""


def slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def _own_name(matches: list[Match], club: str) -> str:
    """The club as written in its matches, in case the menu spells it another way."""
    names = Counter(
        name for match in matches for name in {split_name(match.home)[0], split_name(match.away)[0]}
    )
    if club in names or not names:
        return club
    return names.most_common(1)[0][0]


def _is_regional(match: Match) -> bool:
    return match.number.startswith("AW")


def _team(match: Match, series: Series, letter: str) -> Team:
    young = SENIORS not in series.ages
    return Team(series.ages[0], bool(series.women), letter, young and _is_regional(match))


def _lookup(teams: dict, series: Series, letter: str) -> list[Team]:
    return [team for team in teams if team.letter == letter and series.accepts(team)]


def _never_played(fixtures: list[Fixture]) -> bool:
    return all(fixture.match.status == "forfait" for fixture in fixtures)


def _share(teams: dict, found: list[Team], match: Match, series: Series, at_home: bool) -> None:
    if not found:
        log.info("no team for %s (%s, %s - %s)", match.number, match.series, match.home, match.away)
    for team in found:
        teams[team].append(Fixture(match, series.kind, at_home, certain=len(found) == 1))
