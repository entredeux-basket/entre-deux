# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Build the website: the pages, the matches of each club, and a calendar for each team."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from . import cups, squads, theme
from .awbb import PROVINCES, calendar_url, series_url
from .cups import Cup
from .ics import calendar, day_event, full_venue, match_event
from .matches import Match
from .rankings import Championship
from .sheets import Sheets
from .teams import SENIORS, Fixture, Team, by_team, is_provisional, level, slug

log = logging.getLogger(__name__)

PAGE = Path(__file__).resolve().parent.parent / "web"
ADDRESS = "https://entredeux-basket.me/"

# How the pages and the scripts call each other: "app.js", "./common.js", "style.css".
LINK = re.compile(r'(?<=")[\w./-]+\.(?:css|js)(?=")')


@dataclass(frozen=True)
class Club:
    id: int
    name: str
    province: str
    matches: list[Match]
    read: datetime | None = None  # the last time it worked

    @property
    def folder(self) -> str:
        return slug(self.name)


@dataclass(frozen=True)
class Extras:
    """All that the calendars can do without."""

    rankings: dict[str, Championship] = field(default_factory=dict)  # by code
    sheets: Sheets = field(default_factory=Sheets)
    referees: dict[str, list[str]] = field(default_factory=dict)  # by match number
    squads: Path = Path()


def build(
    target: Path,
    clubs: list[Club],
    directory: dict[str, list[str]],
    followed_cups: list[Cup],
    events: list[dict],
    colours: dict,
    repository: str,
    now: datetime,
    extras: Extras,
) -> None:
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(PAGE, target)
    (target / "theme.css").write_text(theme.stylesheet(colours), encoding="utf-8")
    _write_json(target / "theme.json", colours)
    _stamp(target)

    rounds: dict[str, str] = {}
    (target / "coupes").mkdir()
    (target / "matchs").mkdir()
    pages = [""]
    today = now.date().isoformat()
    for cup in followed_cups:
        try:
            names, tree = cups.round_names(cup), cups.describe(cup)
        except Exception:
            # Same here: the calendars matter more than the trees.
            log.exception("%s: no tree", cup.name)
            continue
        rounds |= names
        content = {
            **tree,
            "name": level(cup.matches[0]),
            "source": series_url(cup.id),
            "shirts": extras.sheets.shirts(cup.code),
            "sheets": {match.number: _describe_sheet(match, extras) for match in cup.matches},
        }
        _write_json(target / "coupes" / f"{cup.code.lower()}.json", content)
        pages.append(f"coupe.html?{urlencode({'coupe': cup.code.lower()})}")
        for match in cup.matches:
            match = replace(match, changed=f"{cup.read}T00:00:00Z")
            _write_match(
                target / "matchs", Fixture(match, "coupe", True), content["source"], extras, today
            )
    for club in clubs:
        for team in _write_club(target, club, events, rounds, extras, today):
            pages.append(f"?{urlencode({'club': club.name, 'equipe': team})}")
    _write_sitemap(target / "sitemap.xml", pages)

    index = {
        "updated": now.isoformat(timespec="seconds"),
        "repository": repository,
        "provinces": [
            {"name": name, "clubs": directory.get(key, [])} for key, (name, _) in PROVINCES.items()
        ],
        "followed": {club.name: club.folder for club in clubs},
    }
    _write_json(target / "index.json", index)


def _stamp(folder: Path) -> None:
    """Browsers keep what they load for ten minutes. A version in every link makes sure that right
    after a change, nobody gets the new page with the old scripts."""
    files = sorted(path for path in folder.iterdir() if path.suffix in (".css", ".html", ".js"))
    version = hashlib.sha256(b"".join(path.read_bytes() for path in files)).hexdigest()[:8]
    for path in files:
        text = path.read_text(encoding="utf-8")
        path.write_text(LINK.sub(rf"\g<0>?{version}", text), encoding="utf-8")


def _write_sitemap(path: Path, pages: list[str]) -> None:
    """Search engines need this list: the home page leads to the teams with menus, not links."""
    lines = [f"  <url><loc>{escape(ADDRESS + page)}</loc></url>" for page in pages]
    path.write_text(
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
                *lines,
                "</urlset>\n",
            ]
        ),
        encoding="utf-8",
    )


def _write_club(
    target: Path,
    club: Club,
    events: list[dict],
    rounds: dict[str, str],
    extras: Extras,
    today: str,
) -> list[str]:
    """Gives the teams, as they are named in the addresses."""
    folder = target / club.folder
    folder.mkdir()
    source = calendar_url(club.id)
    teams = []
    codes = set()
    for team, fixtures in by_team(club.matches, club.name).items():
        days = [event for event in events if _concerns(event, club, team)]
        dated = [fixture for fixture in fixtures if fixture.match.date]
        entries = [match_event(fixture, source, _place(fixture.match, extras)) for fixture in dated]
        entries += [day_event(day["date"], day["name"], day["note"], day["source"]) for day in days]

        name = slug(team.label)
        (folder / f"{name}.ics").write_text(
            calendar(f"{club.name} {team.label}", entries), encoding="utf-8", newline=""
        )
        for fixture in fixtures:
            codes.add(cups.code(fixture.match))
            _write_match(target / "matchs", fixture, source, extras, today)
        season = _season(fixtures)
        teams.append(
            {
                "slug": name,
                "name": team.label,
                "group": team.group,
                "variant": team.variant,
                "young": team.age != SENIORS,
                "season": season,
                "squad": squads.load(extras.squads / club.folder / f"{name}.toml", team, season),
                "competitions": _competitions(fixtures, today),
                "matches": [_describe(fixture, rounds, extras) for fixture in fixtures],
                "days": [{**day, "date": day["date"].isoformat()} for day in days],
            }
        )
    content = {
        "name": club.name,
        "source": source,
        "read": club.read.isoformat(timespec="seconds") if club.read else "",
        "teams": teams,
        "rankings": {
            code: {"read": ranking.read, "table": [asdict(row) for row in ranking.table]}
            for code, ranking in extras.rankings.items()
            if code in codes
        },
        "shirts": {code: extras.sheets.shirts(code) for code in codes},
    }
    _write_json(folder / "matches.json", content)
    return [team["slug"] for team in teams]


def _write_match(folder: Path, fixture: Fixture, source: str, extras: Extras, today: str) -> None:
    """A calendar with a single match, for those who only want that one."""
    match = fixture.match
    if match.date < today or not match.time or is_provisional(match):
        return
    if not (match.home and match.away):
        return
    event = match_event(fixture, source, _place(match, extras))
    content = calendar(f"{match.home} – {match.away}", [event])
    (folder / f"{match.number}.ics").write_text(content, encoding="utf-8", newline="")


def _concerns(event: dict, club: Club, team: Team) -> bool:
    return event["province"] == club.province and team.age >= event["youngest"]


def _season(fixtures: list[Fixture]) -> str:
    year = cups.season([fixture.match for fixture in fixtures])
    return f"{year}-{year + 1}" if year else ""


def _competitions(fixtures: list[Fixture], today: str) -> list[dict]:
    """Championships first, starting with the one of the last match: young teams change halfway."""
    found = {}
    latest: dict[str, str] = {}
    for fixture in fixtures:
        if fixture.kind == "amical":
            continue
        match = fixture.match
        code = cups.code(match)
        found[code] = {"code": code, "kind": fixture.kind, "name": level(match)}
        if match.date < today or (match.date == today and match.score):
            latest[code] = max(latest.get(code, ""), match.date)
    championships = [one for one in found.values() if one["kind"] == "championnat"]
    championships.sort(key=lambda one: latest.get(one["code"], ""), reverse=True)
    return [*championships, *(one for one in found.values() if one["kind"] == "coupe")]


def _place(match: Match, extras: Extras) -> str:
    return ", ".join(filter(None, [full_venue(match.venue), extras.sheets.address(match)]))


def _describe_sheet(match: Match, extras: Extras) -> dict:
    return {
        "venue": full_venue(match.venue),
        "address": extras.sheets.address(match),
        "referees": extras.referees.get(match.number, []),
    }


def _describe(fixture: Fixture, rounds: dict[str, str], extras: Extras) -> dict:
    match = fixture.match
    round_name = rounds.get(match.number, "")
    waiting = is_provisional(match)
    return {
        "number": match.number,
        "date": match.date,
        "time": "" if waiting else match.time,
        "week": waiting,
        "home": match.home,
        "away": match.away,
        "atHome": fixture.at_home,
        "code": cups.code(match),
        "competition": level(match),
        "kind": fixture.kind,
        "round": round_name or (match.round and f"tour {match.round}"),
        "tree": bool(round_name),
        "score": match.score,
        "status": match.status,
        "movedFrom": match.moved_from,
        "certain": fixture.certain,
        **_describe_sheet(match, extras),
    }


def _write_json(path: Path, content: dict) -> None:
    path.write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), "utf-8")
