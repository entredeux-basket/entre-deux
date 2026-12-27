# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Keep the calendars of a few AWBB clubs up to date.

python -m entredeux                     read the clubs we follow, then build the website
python -m entredeux --add "RBC Ciney"   follow one more club first
python -m entredeux --only-new          only read the clubs that were never read
python -m entredeux --offline           only build the website, from the last reading
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import time
import tomllib
from collections import ChainMap
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from functools import partial
from pathlib import Path

from playwright.sync_api import Error as BrowserError

from . import cups, rankings, sheets
from .awbb import CUPS, PROVINCES, RANKINGS, REFEREES, Unreachable, Website, visit
from .cups import Cup
from .matches import Match, SuspiciousRead, load, merge, save
from .rankings import Championship
from .teams import Series, slug
from .website import Club, Extras, build

ROOT = Path(__file__).resolve().parent.parent
FOLLOWED = ROOT / "clubs.toml"
EVENTS = ROOT / "events.toml"
THEME = ROOT / "theme.toml"
DATA = ROOT / "data"
DIRECTORY = DATA / "directory.json"
SQUADS = ROOT / "teams"
CACHE = ROOT / ".cache"  # kept from one run to the next, but never committed
DIST = ROOT / "dist"

# Set by GitHub Actions. The fallback only matters when running on another machine.
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "entredeux-basket/entre-deux")

# Seconds for the calendars. A club takes about twelve, nearly all of it spent waiting between two
# pages, so this is enough for some 200 clubs. The others go first in the next run.
CALENDAR_TIME = 40 * 60

# Seconds for everything but the calendars. What does not fit waits for the next run, so a club
# with many teams takes a day or two to get all its rankings and shirts.
SPARE_TIME = 10 * 60

# The same when someone is waiting for a new club.
SHORT_SPARE_TIME = 3 * 60

# The AWBB does not answer every time. We only worry when it lasts.
LONG_SILENCE = timedelta(days=1)

# Matches to open on a page, at most, to learn about shirts and addresses.
SHEETS_PER_PAGE = 40

log = logging.getLogger("entredeux")


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="entredeux", description=__doc__.splitlines()[0])
    parser.add_argument(
        "--add",
        metavar="CLUB",
        action="append",
        default=[],
        help="follow this club, named as on awbb.be (can be repeated)",
    )
    parser.add_argument(
        "--only-new", action="store_true", help="only read the clubs that were never read"
    )
    parser.add_argument("--offline", action="store_true", help="do not read anything")
    options = parser.parse_args(arguments)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    now = datetime.now(UTC)
    readings = load_readings()
    worries = 0
    if not options.offline:
        with visit(f"https://github.com/{REPOSITORY}") as website:
            refresh_directory(website, now.date())
            for name in options.add:
                follow(website, name.strip())
            clubs = to_read(readings, options.only_new)
            stop = time.monotonic() + CALENDAR_TIME
            for done, club in enumerate(clubs):
                if time.monotonic() > stop:
                    log.info("%d clubs wait for the next run", len(clubs) - done)
                    break
                error = refresh(website, club, now)
                last = readings.get(club["name"])
                if not error:
                    readings[club["name"]] = now
                elif not isinstance(error, Unreachable) or not last or now - last > LONG_SILENCE:
                    worries += 1
            save_readings(readings)
            if not options.only_new:
                refresh_referees(website)
            stop = time.monotonic() + (SHORT_SPARE_TIME if options.only_new else SPARE_TIME)
            for name, read in extra_readings(website, clubs, now.date()):
                if time.monotonic() > stop:
                    log.info("the rest waits for the next run")
                    break
                try:
                    read()
                except Unreachable:
                    continue  # the log already says so
                except Exception:
                    # Whatever we find there, it must not hold back the calendars.
                    log.exception("%s: not read", name)

    clubs = [
        Club(**club, matches=load(matches_file(club)), read=readings.get(club["name"]))
        for club in followed()
    ]
    known_cups = [cup for code in cup_matches(followed()) if (cup := cups.load(cup_file(code)))]
    known_rankings = [rankings.load(ranking_file(code)) for code in ranked_matches(followed())]
    extras = Extras(
        rankings={known.code: known for known in known_rankings if known and known.table},
        sheets=sheets.load(sheets_file()),
        referees=dict(ChainMap(*referees().values())),
        squads=SQUADS,
    )
    build(
        DIST,
        clubs,
        directory()["provinces"],
        known_cups,
        read_toml(EVENTS).get("event", []),
        read_toml(THEME),
        REPOSITORY,
        now,
        extras,
    )
    names = {club["name"] for club in followed()}
    refused = [name for name in options.add if name.strip() not in names]
    return 1 if worries or refused else 0


def read_toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def followed() -> list[dict]:
    return read_toml(FOLLOWED).get("club", [])


def to_read(readings: dict[str, datetime], only_new: bool) -> list[dict]:
    """The new clubs, then the ones we have not read for the longest time."""
    new = [club for club in followed() if club["name"] not in readings]
    if only_new:
        return new
    known = [club for club in followed() if club["name"] in readings]
    return new + sorted(known, key=lambda club: readings[club["name"]])


def matches_file(club: dict) -> Path:
    return DATA / f"{slug(club['name'])}.json"


def cup_file(code: str) -> Path:
    return DATA / "cups" / f"{code.lower()}.json"


def ranking_file(code: str) -> Path:
    return DATA / "rankings" / f"{code.lower()}.json"


def sheets_file() -> Path:
    return DATA / "sheets.json"


def readings_file() -> Path:
    return DATA / "readings.json"


def referees_file() -> Path:
    return CACHE / "referees.json"


def load_readings() -> dict[str, datetime]:
    """When each club was last read with success."""
    if not readings_file().exists():
        return {}
    stamps = json.loads(readings_file().read_text(encoding="utf-8"))
    return {club: datetime.fromisoformat(stamp) for club, stamp in stamps.items()}


def save_readings(readings: dict[str, datetime]) -> None:
    """Once a day is precise enough, and spares the history a commit for each reading.

    Unless some clubs had to wait: the next run needs to know which ones.
    """
    known = load_readings()
    everyone = len({readings.get(club["name"]) for club in followed()}) <= 1
    if everyone and {club: read.date() for club, read in known.items()} == {
        club: read.date() for club, read in readings.items()
    }:
        return
    stamps = {club: read.isoformat(timespec="minutes") for club, read in readings.items()}
    text = json.dumps(stamps, ensure_ascii=False, indent=1)
    readings_file().write_text(text + "\n", encoding="utf-8")


def cup_matches(clubs: list[dict]) -> dict[str, list[Match]]:
    """The matches of these clubs in each cup we can follow as a whole."""
    found: dict[str, list[Match]] = {}
    for club in clubs:
        for match in load(matches_file(club)):
            if match.number[:2] in CUPS and cups.has_tree(match):
                found.setdefault(cups.code(match), []).append(match)
    return found


def ranked_matches(clubs: list[dict]) -> dict[str, list[Match]]:
    """The same for the championships with a ranking."""
    found: dict[str, list[Match]] = {}
    for club in clubs:
        for match in load(matches_file(club)):
            if match.number[:2] in RANKINGS:
                found.setdefault(match.number[:-3], []).append(match)
    return {code: ours for code, ours in found.items() if rankings.is_ranked(ours)}


def directory() -> dict:
    return json.loads(DIRECTORY.read_text(encoding="utf-8"))


def refresh(website: Website, club: dict, now: datetime) -> Exception | None:
    """Give back what went wrong, if anything did."""
    path = matches_file(club)
    for last_try in (False, True):
        try:
            matches = merge(load(path), website.read_matches(club["id"]), now)
        except (BrowserError, SuspiciousRead, ValueError) as error:
            if last_try:
                log.warning("%s: %s", club["name"], str(error).splitlines()[0])
                return error
        else:
            save(path, matches)
            log.info("%s: %d matches", club["name"], len(matches))
            read_sheets(website, matches)
            return None


def extra_readings(
    website: Website, clubs: list[dict], today: date
) -> list[tuple[str, Callable[[], None]]]:
    """What we can do with the time that is left, the most useful first."""
    known_sheets = sheets.load(sheets_file())
    news, bare = [], []
    for code, ours in cup_matches(clubs).items():
        known = known_cup(code, ours)
        reading = (ours[0].series, partial(refresh_cup, website, ours, today))
        if not known or cups.is_outdated(known, ours, today):
            news.append(reading)
        elif any(map(known_sheets.is_missing, known.matches)):
            bare.append(reading)

    old = []
    for code, ours in ranked_matches(clubs).items():
        known = known_ranking(code, ours)
        if rankings.is_outdated(known, today):
            reading = (ours[0].series, partial(refresh_ranking, website, ours, today))
            old.append((known.read if known else "", _youth(ours[0]), reading))
    old.sort(key=lambda item: item[:2])
    return [*news, *(reading for *_, reading in old), *bare]


def _youth(match: Match) -> int:
    """To start with the seniors, whose pages are the most visited."""
    return -Series.parse(match.series).ages[0]


def known_cup(code: str, ours: list[Match]) -> Cup | None:
    known = cups.load(cup_file(code))
    # Last year's cup had the same code, but it was another series.
    return known if known and cups.season(known.matches) == cups.season(ours) else None


def known_ranking(code: str, ours: list[Match]) -> Championship | None:
    known = rankings.load(ranking_file(code))
    return known if known and known.season == cups.season(ours) else None


def read_sheets(website: Website, matches: list[Match]) -> None:
    """Open a few matches of the page we are on, for the shirts and addresses we do not have."""
    known = sheets.load(sheets_file())
    known.start(cups.season(matches))
    left = SHEETS_PER_PAGE
    try:
        for match in sorted(matches, key=_youth):
            if not left:
                break
            if Series.parse(match.series).kind == "amical" or not known.is_missing(match):
                continue
            if sheet := website.read_sheet(match.number):
                known.add(match, sheet)
            left -= 1
    except Exception:
        # The page got stuck, or changed. The calendars do not need any of this.
        log.exception("%s: not opened", match.number)
    sheets.save(sheets_file(), known)


def referees() -> dict[str, dict[str, list[str]]]:
    """Who referees which match, for each of the pages that say it."""
    if not referees_file().exists():
        return {}
    return json.loads(referees_file().read_text(encoding="utf-8"))


def refresh_referees(website: Website) -> None:
    """A committee takes the names off its page after a while, and so do we."""
    organisers = {match.number[:2] for club in followed() for match in load(matches_file(club))}
    known = referees()
    for organiser in organisers & REFEREES.keys():
        try:
            known[organiser] = website.read_referees(REFEREES[organiser])
        except Unreachable:
            continue
        except Exception:
            log.exception("%s: no referees", REFEREES[organiser])
        else:
            log.info("%s: referees of %d matches", organiser, len(known[organiser]))
    CACHE.mkdir(exist_ok=True)
    referees_file().write_text(json.dumps(known, ensure_ascii=False), encoding="utf-8")


def refresh_ranking(website: Website, ours: list[Match], today: date) -> None:
    code, name, season = ours[0].number[:-3], ours[0].series, cups.season(ours)
    url = RANKINGS[code[:2]]
    known = known_ranking(code, ours)
    try:
        series = known.id if known and known.id else website.find_series(url, name)
        table, matches = website.read_ranking(url, series, name)
    except Unreachable:
        raise  # that says nothing about this series
    except BrowserError as error:
        log.warning("%s: %s", name, str(error).splitlines()[0])
        if known and known.table:
            return
        # The later rounds of young teams are missing from the menus. No need to insist all day.
        series, table, matches = 0, [], []
    if matches and {cups.code(match) for match in matches} != {code}:
        log.warning("%s: the page shows another series", name)
        return
    due = rankings.first_due(matches, today)
    table = rankings.with_streaks(table, matches)
    championship = Championship(series, code, name, season, today.isoformat(), due, table)
    rankings.save(ranking_file(code), championship)
    log.info("%s: %d teams", name, len(table))


def refresh_cup(website: Website, ours: list[Match], today: date) -> None:
    """Without its cup a club is still up to date, so a failure here only waits for the next run."""
    code, name = cups.code(ours[0]), ours[0].series
    known = known_cup(code, ours)
    try:
        series = known.id if known else website.find_series(CUPS[code[:2]], name)
        matches = website.read_series(series, name)
    except Unreachable:
        raise
    except BrowserError as error:
        log.warning("%s: %s", name, str(error).splitlines()[0])
        return
    if {cups.code(match) for match in matches} != {code}:
        log.warning("%s: the page shows another series", name)
        return
    cups.save(cup_file(code), Cup(series, code, name, today.isoformat(), matches))
    log.info("%s: %d matches", name, len(matches))
    read_sheets(website, matches)


def refresh_directory(website: Website, today: date) -> None:
    """Clubs come and go once a year, so reading their names weekly is plenty."""
    known = directory()
    if today - date.fromisoformat(known["read"]) < timedelta(days=7):
        return
    for province, (_, url) in PROVINCES.items():
        try:
            known["provinces"][province] = sorted(set(website.list_clubs(url)), key=slug)
        except BrowserError as error:
            log.warning("%s: %s", url, str(error).splitlines()[0])
    known["read"] = today.isoformat()
    DIRECTORY.write_text(json.dumps(known, ensure_ascii=False, indent=1) + "\n", "utf-8")


def follow(website: Website, name: str) -> None:
    if any(club["name"] == name for club in followed()):
        return
    provinces = directory()["provinces"].items()
    province = next((key for key, clubs in provinces if name in clubs), None)
    if province is None:
        log.warning("%s: not in the list of clubs", name)
        return
    try:
        club_id = website.find_club(name)
    except BrowserError as error:
        log.warning("%s: %s", name, str(error).splitlines()[0])
        return
    with FOLLOWED.open("a", encoding="utf-8") as file:
        quoted = json.dumps(name, ensure_ascii=False)
        file.write(f'\n[[club]]\nid = {club_id}\nname = {quoted}\nprovince = "{province}"\n')


if __name__ == "__main__":
    raise SystemExit(main())
