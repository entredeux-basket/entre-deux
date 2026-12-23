"""Follow the championships our teams play in."""

from __future__ import annotations

import json
import re
from dataclasses import astuple, dataclass, field
from datetime import date, timedelta
from pathlib import Path

from .matches import Match
from .teams import Series

# Belgium's national series are ranked elsewhere, and their codes look different.
CODE = re.compile(r"[A-Z]{2}\d+")

HEAD = ("id", "code", "name", "season", "read", "due")


@dataclass(frozen=True)
class Row:
    rank: int
    team: str
    played: int
    won: int
    lost: int
    drawn: int
    scored: int
    conceded: int
    points: int

    @classmethod
    def from_cells(cls, cells: dict[str, str]) -> Row:
        team = cells.pop("EQUIPE")
        number = {name: int(value or 0) for name, value in cells.items()}
        return cls(
            rank=number["#"],
            team=team,
            played=number["J"],
            won=number["V"],
            lost=number["D"],
            drawn=number["N"],
            scored=number["+"],
            conceded=number["-"],
            points=number["Pts"],
        )


@dataclass(frozen=True)
class Championship:
    id: int  # serie_id in the address, or 0 when we could not find it
    code: str  # NA121, which starts the number of all its matches
    name: str
    season: int
    read: str  # the day of the last reading
    due: str = ""  # the day of the first match that still had no result
    table: list[Row] = field(default_factory=list)


def is_ranked(ours: list[Match]) -> bool:
    """Under 12s and younger play without a ranking, and their scores are not published."""
    match = ours[0]
    return (
        Series.parse(match.series).kind == "championnat"
        and bool(CODE.fullmatch(match.number[:-3]))
        and any(match.score for match in ours)
    )


def is_outdated(known: Championship | None, today: date) -> bool:
    """A ranking moves the day after a match, or never."""
    if not known:
        return True
    if known.read == today.isoformat():
        return False
    if known.due:
        return known.due < today.isoformat()
    # Matches can still be added to a finished series, and a missing one may show up tomorrow.
    delay = timedelta(days=7 if known.table else 1)
    return today - date.fromisoformat(known.read) >= delay


def first_due(matches: list[Match], today: date) -> str:
    """Results can take a few days to arrive. Older matches without one may never get it."""
    recent = (today - timedelta(days=3)).isoformat()
    waiting = [
        match.date
        for match in matches
        if match.date >= recent and not (match.score or match.status)
    ]
    return min(waiting, default="")


def load(path: Path) -> Championship | None:
    if not path.exists():
        return None
    content = json.loads(path.read_text(encoding="utf-8"))
    return Championship(**{**content, "table": [Row(*row) for row in content["table"]]})


def save(path: Path, championship: Championship) -> None:
    """One team per line, to see in the history of the file who went up and who went down."""
    path.parent.mkdir(exist_ok=True)
    head = {name: getattr(championship, name) for name in HEAD}
    rows = ",\n".join(json.dumps(astuple(row), ensure_ascii=False) for row in championship.table)
    text = json.dumps(head, ensure_ascii=False)
    path.write_text(f'{text[:-1]}, "table": [\n{rows}\n]}}\n', encoding="utf-8")
