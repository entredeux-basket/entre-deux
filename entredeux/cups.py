# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Follow a whole cup, and put its matches back into a tree.

The federation publishes a cup as a flat list. The draw has to be read between the lines: a team
that shows up again has won its previous match, and "Vainqueur NA202057" stands for a match that
still has to be played.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from .matches import Match, from_rows, to_lines
from .teams import Series, is_provisional, split_name

TEAM = re.compile(r"(?P<name>.*?)(?: \(\+(?P<bonus>\d+)\))?")
WINNER_OF = re.compile(r"Vainqueur (\w+)")
POOL = re.compile(r"\bpoule\b", re.I)

# Rounds are named from the end, by the number of matches left to play.
ROUNDS = {
    1: "Finale",
    2: "Demi-finales",
    4: "Quarts de finale",
    8: "Huitièmes de finale",
    16: "Seizièmes de finale",
    32: "Trente-deuxièmes de finale",
}


@dataclass(frozen=True)
class Cup:
    id: int  # serie_id in the address on awbb.be
    code: str  # NA202, which starts the number of all its matches
    name: str
    read: str  # the day of the last reading
    matches: list[Match]


def season(matches: list[Match]) -> int | None:
    return next((match.season for match in matches if match.date), None)


def code(match: Match) -> str:
    return match.number[:-3]


def has_tree(match: Match) -> bool:
    """Some cups start with a group stage, which is a small championship."""
    return Series.parse(match.series).kind == "coupe" and not POOL.search(match.series)


def is_outdated(cup: Cup, ours: list[Match], today: date) -> bool:
    """Only go back to a cup when there is something new to find there.

    We read the matches of our own clubs several times a day, so we already know about their draws
    and their results. What we would miss are the matches of the others.
    """
    known = {match.number: match for match in cup.matches}
    if any(_differs(known.get(match.number), match) for match in ours):
        return True
    if cup.read == today.isoformat():
        return False
    ties = [tie for ties in rounds(draw(cup.matches)) for tie in ties]
    waiting = [tie.match.date for tie in ties if tie.match and not tie.is_over]
    if any(day and day <= today.isoformat() for day in waiting):
        return True
    return bool(waiting) and today - date.fromisoformat(cup.read) >= timedelta(days=7)


def _differs(known: Match | None, match: Match) -> bool:
    facts = ("home", "away", "date", "time", "score", "status")
    return known is None or any(getattr(known, fact) != getattr(match, fact) for fact in facts)


@dataclass(eq=False)
class Side:
    team: str = ""  # empty as long as nobody knows
    bonus: int = 0  # points given to the team from the lower division
    before: Tie | None = None  # the match that brought the team here


@dataclass(eq=False)
class Tie:
    match: Match | None  # None for a final that is certain, but not published yet
    home: Side = field(default_factory=Side)
    away: Side = field(default_factory=Side)
    qualified: str | None = None  # known for sure once the next round is drawn

    @property
    def sides(self) -> tuple[Side, Side]:
        return self.home, self.away

    @property
    def points(self) -> tuple[int | None, int | None]:
        if not self.match or not self.match.score:
            return None, None
        home, away = map(int, self.match.score.split("-"))
        return home, away

    @property
    def is_over(self) -> bool:
        """Even without a score, when one of the teams already plays the next round."""
        decided = self.match and (self.match.score or self.match.status in ("forfait", "non joué"))
        return bool(decided or self.qualified)

    @property
    def winner(self) -> str:
        if self.qualified is not None:
            return self.qualified
        home, away = self.points
        if home is None or home == away:
            return ""
        return self.home.team if home > away else self.away.team


def draw(matches: list[Match]) -> list[Tie]:
    """Link the matches together, and return those of the last round we know about."""
    ties = [Tie(match, _side(match.home), _side(match.away)) for match in _in_order(matches)]
    numbered = {tie.match.number: tie for tie in ties}
    last: list[Tie] = list(ties)  # those that do not lead to another match

    def link(side: Side, before: Tie) -> None:
        side.before = before
        if not side.team or side.team in [other.team for other in before.sides]:
            before.qualified = side.team
        last.remove(before)

    for tie in ties:
        for side in tie.sides:
            if announced := WINNER_OF.search(side.team):
                before = numbered.get(announced[1])
                side.team = before.winner if before else ""
            else:
                before = next(
                    (old for old in _earlier(ties, tie) if _went_through(old, side)), None
                )
            if before in last and before is not tie:
                link(side, before)

    # Some sides are left blank: in a final that was planned before anything else, or when both
    # teams of the previous match withdrew and their opponent went through.
    for tie in ties:
        blank = [side for side in tie.sides if not side.team and not side.before]
        waiting = [old for old in _earlier(ties, tie) if old in last]
        if blank and len(blank) == len(waiting):
            for side, before in zip(blank, reversed(waiting), strict=True):
                if not tie.match.score:
                    side.team = before.winner
                link(side, before)

    # Now and then a club goes on with another letter than the one it won with.
    for tie in ties:
        for side in tie.sides:
            waiting = [old for old in last if _same_club_a_round_before(old, tie, side)]
            if not side.before and len(waiting) == 1:
                link(side, waiting[0])

    last = _latest_round(last)
    if len(last) == 2:
        final = Tie(None)
        for side, before in zip(final.sides, list(last), strict=True):
            side.team = before.winner
            side.before = before
        return [final]
    return last


def _went_through(tie: Tie, side: Side) -> bool:
    return side.team in [other.team for other in tie.sides] and tie.winner in ("", side.team)


def _same_club_a_round_before(old: Tie, tie: Tie, side: Side) -> bool:
    rounds = (old.match.round, tie.match.round)
    return (
        all(number.isdigit() for number in rounds)
        and int(rounds[0]) == int(rounds[1]) - 1
        and split_name(old.winner)[0] == split_name(side.team)[0] != ""
    )


def _in_order(matches: list[Match]) -> list[Match]:
    """By date. Matches without one go next to the previous number, which is in the same round."""
    day = ""
    placed = []
    for match in sorted(matches, key=lambda match: match.number):
        day = match.date or day
        placed.append((day, match.time, match.number, match))
    return [match for *_, match in sorted(placed, key=lambda item: item[:3])]


def _latest_round(last: list[Tie]) -> list[Tie]:
    """Leave out the odd match that led nowhere, for instance when a whole branch withdrew."""
    depths = [len(rounds([tie])) for tie in last]
    # Teams that got a bye have one match less behind them.
    return [tie for tie, depth in zip(last, depths, strict=True) if depth >= max(depths) - 1]


def rounds(last: list[Tie]) -> list[list[Tie]]:
    """The ties of each round, from the first one to the last one."""
    columns = [last]
    while previous := [side.before for tie in columns[0] for side in tie.sides if side.before]:
        columns.insert(0, previous)
    return columns


def round_names(cup: Cup) -> dict[str, str]:
    """The round of each match of a cup, such as "quart de finale"."""
    columns = rounds(draw(cup.matches))
    return {
        tie.match.number: re.sub(r"s\b", "", _name_round(index, columns).lower())
        for index, ties in enumerate(columns)
        for tie in ties
        if tie.match
    }


def describe(cup: Cup) -> dict:
    """What the page of the cup needs to know."""
    columns = rounds(draw(cup.matches))
    return {
        "code": cup.code,
        "name": cup.name,
        "read": cup.read,
        "rounds": [_name_round(index, columns) for index in range(len(columns))],
        "ties": [_describe_tie(tie) for tie in columns[-1]],
    }


def load(path: Path) -> Cup | None:
    if not path.exists():
        return None
    content = json.loads(path.read_text(encoding="utf-8"))
    return Cup(**{**content, "matches": from_rows(content["matches"])})


def save(path: Path, cup: Cup) -> None:
    path.parent.mkdir(exist_ok=True)
    head = json.dumps(
        {"id": cup.id, "code": cup.code, "name": cup.name, "read": cup.read}, ensure_ascii=False
    )
    path.write_text(f'{head[:-1]}, "matches": {to_lines(cup.matches)}}}\n', encoding="utf-8")


def _side(name: str) -> Side:
    team = TEAM.fullmatch(name)
    return Side(team["name"], int(team["bonus"] or 0))


def _earlier(ties: list[Tie], tie: Tie) -> Iterator[Tie]:
    """The ties before this one, latest first."""
    return reversed(ties[: ties.index(tie)])


def _name_round(index: int, columns: list[list[Tie]]) -> str:
    left = len(columns) - 1 - index
    complete = len(columns[-1]) * 2**left
    if complete in ROUNDS and len(columns[index]) == complete:
        return ROUNDS[complete]
    # Some teams skip the first round, which then has fewer matches than it should.
    return "1er tour" if index == 0 else f"{index + 1}e tour"


def _describe_tie(tie: Tie) -> dict:
    match = tie.match
    facts = {"home": _describe_side(tie, tie.home, 0), "away": _describe_side(tie, tie.away, 1)}
    if match:
        waiting = is_provisional(match)
        facts |= {
            "number": match.number,
            "date": match.date,
            "time": "" if waiting else match.time,
            "week": waiting,
            "venue": match.venue,
            "status": match.status,
            "over": tie.is_over,
        }
    return facts


def _describe_side(tie: Tie, side: Side, index: int) -> dict:
    return {
        "team": side.team,
        "bonus": side.bonus,
        "points": tie.points[index],
        "won": bool(side.team) and tie.winner == side.team,
        "before": _describe_tie(side.before) if side.before else None,
    }
