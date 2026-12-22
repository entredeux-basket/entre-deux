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

from .awbb import PROVINCES, Website, visit
from .matches import SuspiciousRead, load, merge, save
from .teams import slug
from .website import Club, build

ROOT = Path(__file__).resolve().parent.parent
FOLLOWED = ROOT / "clubs.toml"
EVENTS = ROOT / "events.toml"
DATA = ROOT / "data"
DIRECTORY = DATA / "directory.json"
DIST = ROOT / "dist"

# Set by GitHub Actions. The fallback only matters when running on another machine.
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "mat-bau/entre-deux")

log = logging.getLogger("entredeux")


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="entredeux", description=__doc__.splitlines()[0])
    parser.add_argument("--add", metavar="CLUB", help="follow this club, named as on awbb.be")
    parser.add_argument("--offline", action="store_true", help="do not read anything")
    options = parser.parse_args(arguments)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    now = datetime.now(UTC)
    failed: set[int] = set()
    if not options.offline:
        with visit(f"https://github.com/{REPOSITORY}") as website:
            refresh_directory(website, now.date())
            if options.add:
                follow(website, options.add.strip())
            for club in followed():
                if not refresh(website, club, now):
                    failed.add(club["id"])

    clubs = [
        Club(**club, matches=load(matches_file(club)), up_to_date=club["id"] not in failed)
        for club in followed()
    ]
    events = tomllib.loads(EVENTS.read_text(encoding="utf-8")).get("event", [])
    build(DIST, clubs, directory()["provinces"], events, REPOSITORY, now)
    return 1 if failed else 0


def followed() -> list[dict]:
    return tomllib.loads(FOLLOWED.read_text(encoding="utf-8")).get("club", [])


def matches_file(club: dict) -> Path:
    return DATA / f"{slug(club['name'])}.json"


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
        raise SystemExit(f"« {name} » n'est pas dans la liste des clubs.")
    club_id = website.find_club(name)
    with FOLLOWED.open("a", encoding="utf-8") as file:
        quoted = json.dumps(name, ensure_ascii=False)
        file.write(f'\n[[club]]\nid = {club_id}\nname = {quoted}\nprovince = "{province}"\n')


if __name__ == "__main__":
    raise SystemExit(main())
