"""Keep the calendars of a few AWBB clubs up to date.

python -m entredeux                     read the clubs we follow, then build the website
python -m entredeux --add "RBC Ciney"   follow one more club first
python -m entredeux --offline           only build the website, from the last reading
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import tomllib
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from playwright.sync_api import Error as BrowserError

from . import cups
from .awbb import CUPS, PROVINCES, Website, visit
from .cups import Cup
from .matches import Match, SuspiciousRead, load, merge, save
from .teams import slug
from .website import Club, build

ROOT = Path(__file__).resolve().parent.parent
FOLLOWED = ROOT / "clubs.toml"
EVENTS = ROOT / "events.toml"
THEME = ROOT / "theme.toml"
DATA = ROOT / "data"
DIRECTORY = DATA / "directory.json"
DIST = ROOT / "dist"

# Set by GitHub Actions. The fallback only matters when running on another machine.
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "entredeux-basket/entre-deux")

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
    parser.add_argument("--offline", action="store_true", help="do not read anything")
    options = parser.parse_args(arguments)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    now = datetime.now(UTC)
    failed: set[int] = set()
    if not options.offline:
        with visit(f"https://github.com/{REPOSITORY}") as website:
            refresh_directory(website, now.date())
            for name in options.add:
                follow(website, name.strip())
            for club in followed():
                if not refresh(website, club, now):
                    failed.add(club["id"])
            for ours in cup_matches().values():
                try:
                    refresh_cup(website, ours, now.date())
                except Exception:
                    # Whatever we find in a cup, it must not hold back the calendars.
                    log.exception("%s: not read", ours[0].series)

    clubs = [
        Club(**club, matches=load(matches_file(club)), up_to_date=club["id"] not in failed)
        for club in followed()
    ]
    known_cups = [cup for code in cup_matches() if (cup := cups.load(cup_file(code)))]
    build(
        DIST,
        clubs,
        directory()["provinces"],
        known_cups,
        read_toml(EVENTS).get("event", []),
        read_toml(THEME),
        REPOSITORY,
        now,
    )
    names = {club["name"] for club in followed()}
    refused = [name for name in options.add if name.strip() not in names]
    return 1 if failed or refused else 0


def read_toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def followed() -> list[dict]:
    return read_toml(FOLLOWED).get("club", [])


def matches_file(club: dict) -> Path:
    return DATA / f"{slug(club['name'])}.json"


def cup_file(code: str) -> Path:
    return DATA / "cups" / f"{code.lower()}.json"


def cup_matches() -> dict[str, list[Match]]:
    """The matches of our clubs in each cup we can follow as a whole."""
    found: dict[str, list[Match]] = {}
    for club in followed():
        for match in load(matches_file(club)):
            if match.number[:2] in CUPS and cups.has_tree(match):
                found.setdefault(cups.code(match), []).append(match)
    return found


def directory() -> dict:
    return json.loads(DIRECTORY.read_text(encoding="utf-8"))


def refresh(website: Website, club: dict, now: datetime) -> bool:
    path = matches_file(club)
    for last_try in (False, True):
        try:
            matches = merge(load(path), website.read_matches(club["id"]), now)
        except (BrowserError, SuspiciousRead, ValueError) as error:
            log.warning("%s: %s", club["name"], str(error).splitlines()[0])
            if last_try:
                return False
        else:
            save(path, matches)
            log.info("%s: %d matches", club["name"], len(matches))
            return True


def refresh_cup(website: Website, ours: list[Match], today: date) -> None:
    """Without its cup a club is still up to date, so a failure here only waits for the next run."""
    code, name = cups.code(ours[0]), ours[0].series
    path = cup_file(code)
    known = cups.load(path)
    if known and cups.season(known.matches) != cups.season(ours):
        known = None  # last year's cup had the same code, but it was another series
    if known and not cups.is_outdated(known, ours, today):
        return
    try:
        series = known.id if known else website.find_series(CUPS[code[:2]], name)
        matches = website.read_series(series, name)
    except BrowserError as error:
        log.warning("%s: %s", name, str(error).splitlines()[0])
        return
    if {cups.code(match) for match in matches} != {code}:
        log.warning("%s: the page shows another series", name)
        return
    cups.save(path, Cup(series, code, name, today.isoformat(), matches))
    log.info("%s: %d matches", name, len(matches))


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
