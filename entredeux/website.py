"""Build the website: a page, the matches of each club, and a calendar for each team."""

from __future__ import annotations

import json
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import cups, theme
from .awbb import PROVINCES, calendar_url, series_url
from .cups import Cup
from .ics import calendar, day_event, full_venue, match_event
from .matches import Match
from .teams import Fixture, Team, by_team, is_provisional, slug

log = logging.getLogger(__name__)

PAGE = Path(__file__).resolve().parent.parent / "web"


@dataclass(frozen=True)
class Club:
    id: int
    name: str
    province: str
    matches: list[Match]
    up_to_date: bool = True

    @property
    def folder(self) -> str:
        return slug(self.name)


def build(
    target: Path,
    clubs: list[Club],
    directory: dict[str, list[str]],
    followed_cups: list[Cup],
    events: list[dict],
    colours: dict,
    repository: str,
    now: datetime,
) -> None:
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(PAGE, target)
    (target / "theme.css").write_text(theme.stylesheet(colours), encoding="utf-8")
    _write_json(target / "theme.json", colours)

    rounds: dict[str, str] = {}
    (target / "coupes").mkdir()
    for cup in followed_cups:
        try:
            names, tree = cups.round_names(cup), cups.describe(cup)
        except Exception:
            # Same here: the calendars matter more than the trees.
            log.exception("%s: no tree", cup.name)
            continue
        rounds |= names
        content = {**tree, "source": series_url(cup.id)}
        _write_json(target / "coupes" / f"{cup.code.lower()}.json", content)
    for club in clubs:
        _write_club(target / club.folder, club, events, rounds)

    index = {
        "updated": now.isoformat(timespec="seconds"),
        "repository": repository,
        "provinces": [
            {"name": name, "clubs": directory.get(key, [])} for key, (name, _) in PROVINCES.items()
        ],
        "followed": {club.name: club.folder for club in clubs},
    }
    _write_json(target / "index.json", index)


def _write_club(folder: Path, club: Club, events: list[dict], rounds: dict[str, str]) -> None:
    folder.mkdir()
    source = calendar_url(club.id)
    teams = []
    for team, fixtures in by_team(club.matches, club.name).items():
        days = [event for event in events if _concerns(event, club, team)]
        dated = [fixture for fixture in fixtures if fixture.match.date]
        entries = [match_event(fixture, source) for fixture in dated]
        entries += [day_event(day["date"], day["name"], day["note"], day["source"]) for day in days]

        name = slug(team.label)
        (folder / f"{name}.ics").write_text(
            calendar(f"{club.name} {team.label}", entries), encoding="utf-8", newline=""
        )
        teams.append(
            {
                "slug": name,
                "name": team.label,
                "group": team.group,
                "variant": team.variant,
                "series": _latest_series(fixtures),
                "matches": [_describe(fixture, rounds) for fixture in fixtures],
                "days": [{**day, "date": day["date"].isoformat()} for day in days],
            }
        )
    _write_json(
        folder / "matches.json",
        {"name": club.name, "source": source, "upToDate": club.up_to_date, "teams": teams},
    )


def _concerns(event: dict, club: Club, team: Team) -> bool:
    return event["province"] == club.province and team.age >= event["youngest"]


def _latest_series(fixtures: list[Fixture]) -> str:
    """Young teams change series halfway through the season."""
    championship = [fixture for fixture in fixtures if fixture.kind == "championnat"]
    return championship[-1].match.series if championship else ""


def _describe(fixture: Fixture, rounds: dict[str, str]) -> dict:
    match = fixture.match
    round_name = rounds.get(match.number, "")
    waiting = is_provisional(match)
    return {
        "date": match.date,
        "time": "" if waiting else match.time,
        "week": waiting,
        "home": match.home,
        "away": match.away,
        "atHome": fixture.at_home,
        "venue": full_venue(match.venue),
        "series": match.series,
        "kind": fixture.kind,
        "round": round_name or (match.round and f"tour {match.round}"),
        "cup": cups.code(match).lower() if round_name else "",
        "score": match.score,
        "status": match.status,
        "movedFrom": match.moved_from,
        "certain": fixture.certain,
    }


def _write_json(path: Path, content: dict) -> None:
    path.write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), "utf-8")
