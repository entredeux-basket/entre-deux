# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""The matches of a club, and what changed since the last time we looked."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from pathlib import Path

# What the website prints instead of a score.
STATUSES = {"ARR": "arrêté", "REM": "remis", "NJ": "non joué"}


@dataclass(frozen=True)
class Match:
    number: str
    series: str
    home: str = ""  # both are empty in a cup match, until the draw
    away: str = ""
    round: str = ""
    date: str = ""  # 2027-01-08, empty as long as nothing is planned
    time: str = ""  # 19:00
    venue: str = ""
    score: str = ""  # 57-56
    status: str = ""  # forfait, remis, arrêté or non joué
    moved_from: str = ""  # the previous date and time
    revision: int = 0
    changed: str = ""

    @classmethod
    def from_row(cls, row: dict) -> Match:
        # A match that was given to a team without being played has dashes for a date and a time.
        day, time = (row[name].strip("-") for name in ("date", "time"))
        if day:
            day = datetime.strptime(day, "%d/%m/%Y").date().isoformat()
        score = re.match(r"(\d+) - (\d+)", row["score"])
        # 0-0 is how a friendly shows up when nobody entered the result.
        points = "-".join(score.groups()) if score and any(map(int, score.groups())) else ""
        if row["forfeit"]:
            status = "forfait"
        elif row["postponed"]:
            status = "remis"
        else:
            status = STATUSES.get(row["score"], "")
        return cls(
            number=row["number"],
            series=row["series"],
            home=row["home"],
            away=row["away"],
            round=row["round"],
            date=day,
            time="" if time == "00:00" else time,
            venue=row["venue"],
            score=points,
            status=status,
        )

    @property
    def season(self) -> int | None:
        """The year it starts in. A season runs from July to June."""
        if not self.date:
            return None
        day = date.fromisoformat(self.date)
        return day.year if day.month >= 7 else day.year - 1

    @property
    def key(self) -> str:
        """Match numbers start over every season."""
        return f"{self.number}-{self.season}" if self.date else self.number


class SuspiciousRead(Exception):
    """The page loaded, but what it shows is hard to believe."""


def merge(known: list[Match], read: list[Match], now: datetime) -> list[Match]:
    """Take over a fresh reading, keeping track of the matches that changed."""
    today = now.date().isoformat()
    before = sum(match.date >= today for match in known)
    after = sum(match.date >= today for match in read)
    if before >= 10 and after < before / 2:
        raise SuspiciousRead(f"{after} matchs à venir, contre {before} à la lecture précédente")
    if not read:
        return known

    previous = {match.key: match for match in known}
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    merged = [_follow(previous.get(match.key), match, stamp) for match in read]
    return sorted(merged, key=lambda match: (match.date or "9999", match.time, match.number))


def _follow(old: Match | None, new: Match, stamp: str) -> Match:
    if old is None:
        return replace(new, changed=stamp)
    same = replace(new, moved_from=old.moved_from, revision=old.revision, changed=old.changed)
    if same == old:
        return old
    if old.date != new.date or (old.time and old.time != new.time):
        same = replace(same, moved_from=f"{old.date} {old.time}".strip())
    return replace(same, revision=old.revision + 1, changed=stamp)


def load(path: Path) -> list[Match]:
    if not path.exists():
        return []
    return from_rows(json.loads(path.read_text(encoding="utf-8")))


def save(path: Path, matches: list[Match]) -> None:
    path.write_text(to_lines(matches) + "\n", encoding="utf-8")


def from_rows(rows: list[dict]) -> list[Match]:
    return [Match(**row) for row in rows]


def to_lines(matches: list[Match]) -> str:
    """One match per line, so that the history of the file reads like a list of changes."""
    lines = []
    for match in matches:
        filled = {name: value for name, value in asdict(match).items() if value}
        lines.append(json.dumps(filled, ensure_ascii=False))
    return "[\n" + ",\n".join(lines) + "\n]"
