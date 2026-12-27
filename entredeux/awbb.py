# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Read clubs and matches from the AWBB website.

The calendar data is only served to the website's own pages. So we open those pages in a real
browser, like any visitor, and read the tables they display.
"""

from __future__ import annotations

import logging
import re
import time
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import Locator, Page, Route, sync_playwright
from playwright.sync_api import TimeoutError as PageTimeout

from . import referees
from .matches import Match
from .rankings import Row
from .sheets import HEAD_START, Sheet

log = logging.getLogger(__name__)

CALENDAR = "https://www.awbb.be/competitions-awbb/"

# Where each provincial committee lists its clubs. Liège still runs an older website, so its
# list lives on the one of the AWBB.
PROVINCES = {
    "brabant": (
        "Bruxelles et Brabant wallon",
        "https://www.basket-brabant.be/championnats-2023-2024/",
    ),
    "hainaut": (
        "Hainaut",
        "https://baskethainaut.be/competitions/championnat-provincial/calendriers-classements/",
    ),
    "liege": (
        "Liège",
        "https://www.awbb.be/calendriers-et-resultats-liege/",
    ),
    "luxembourg": (
        "Luxembourg",
        "https://www.basketlux.be/championnats-2024-2025/",
    ),
    "namur": (
        "Namur",
        "https://www.cpnamur.be/competitions/championnat-provincial/calendrier-resultats/",
    ),
}

# Where each organiser lists its cups. The first two letters of a match number tell them apart.
# The Belgian cup is missing: its page works in another way.
CUPS = {
    "AW": "https://www.awbb.be/coupe-awbb/",
    "BW": "https://www.basket-brabant.be/coupes-2024-2025/",
    "HA": "https://baskethainaut.be/competitions/coupes-provinciales/calendrier-des-coupes/",
    "LG": "https://www.awbb.be/calendriers-et-resultats-liege/",
    "LU": "https://www.basketlux.be/coupes-provinciales-2024-2025/",
    "NA": "https://www.cpnamur.be/competitions/coupes-provinciales/calendrier-resultats/",
}

# Where each organiser shows its rankings. The calendar of the AWBB has all the matches, but only
# the rankings of its own series.
RANKINGS = {
    "AW": CALENDAR,
    "BW": PROVINCES["brabant"][1],
    "HA": PROVINCES["hainaut"][1],
    "LG": PROVINCES["liege"][1],
    "LU": PROVINCES["luxembourg"][1],
    "NA": PROVINCES["namur"][1],
}

# Where we can read who referees. The other committees use files that all look different.
REFEREES = {
    "AW": "https://www.awbb.be/designations-des-arbitres/",
    "NA": "https://www.cpnamur.be/les-designations/",
}

# Seconds between two pages. All of these websites ask for it in their robots.txt.
PAUSE = 10

# Seconds between two matches that we open on the same page.
SHORT_PAUSE = 1

# Milliseconds to wait for a page to fill itself in.
PATIENCE = 45_000

# Failed visits in a row before we stop knocking on a server's door.
MISSES = 2

BYE = re.compile(r"bye\b", re.I)

VENUE = re.compile(r"_path=venue")


def _script(name: str) -> str:
    return Path(__file__).with_name(name).read_text(encoding="utf-8")


READ_MATCHES = _script("read_matches.js")
READ_RANKING = _script("read_ranking.js")
READ_SHEET = _script("read_sheet.js")
READ_TABLES = _script("read_tables.js")

# The page lists every match twice, once by date and once by series, and fills both lists
# separately. Reading before they agree would miss matches.
BOTH_LISTS_READY = """() => {
  const rows = [...document.querySelectorAll("tr.bps-game-row")];
  const byDate = rows.filter((row) => row.querySelector(".game-serie-short-name"));
  return byDate.length > 0 && rows.length === 2 * byDate.length;
}"""


def calendar_url(club_id: int) -> str:
    return f"{CALENDAR}?club_id={club_id}&serie_tab=ranking"


def series_url(series_id: int) -> str:
    return f"{CALENDAR}?serie_id={series_id}"


class Unreachable(BrowserError):
    """The server does not answer. Some of GitHub's machines never get through, others always do."""


class Website:
    def __init__(self, page: Page) -> None:
        self._page = page
        self._next_visit = 0.0
        self._misses: Counter[str] = Counter()  # by server, since its last answer

    def list_clubs(self, url: str) -> list[str]:
        """Names in the "Par club" menu of a provincial calendar."""
        self._open(url)
        options = self._options("Par club")
        options.first.wait_for(state="attached")
        return [name.strip() for name in options.all_text_contents()]

    def find_club(self, name: str) -> int:
        self._open(CALENDAR)
        return self._pick("Par club", name, "club_id")

    def find_series(self, url: str, name: str) -> int:
        self._open(url)
        return self._pick("Par série", name, "serie_id")

    def read_matches(self, club_id: int) -> list[Match]:
        """Every match of a club this season, all teams and competitions together."""
        self._open(calendar_url(club_id))
        try:
            self._page.wait_for_function(BOTH_LISTS_READY)
        except PageTimeout:
            # Before a season is published, a club has a table but nothing in it.
            tables = self._page.locator(".bps-full-calendar").count()
            rows = self._page.locator("tr.bps-game-row").count()
            if tables and not rows:
                return []
            raise
        return self._matches("series")

    def read_series(self, series_id: int, name: str) -> list[Match]:
        """Every match of a series. On its own, a series only shows up in the list by date."""
        self._open(series_url(series_id))
        self._page.locator("tr.bps-game-row").first.wait_for(state="attached")
        return self._matches("dates", series=name)

    def read_ranking(self, url: str, series_id: int, name: str) -> tuple[list[Row], list[Match]]:
        """The ranking of a series, and its matches to know when it will change again."""
        self._open(f"{url}?serie_id={series_id}&serie_tab=ranking")
        self._page.locator(".bps-ranking tbody tr").first.wait_for(state="attached")
        self._page.locator("tr.bps-game-row").first.wait_for(state="attached")
        rows = [Row.from_cells(cells) for cells in self._page.evaluate(READ_RANKING)]
        return rows, self._matches("dates", series=name)

    def read_sheet(self, number: str) -> Sheet | None:
        """Open a match of the current page to read what the list leaves out, and close it."""
        # Opened too soon after the previous one, the window stays without an address.
        time.sleep(SHORT_PAUSE)
        row = self._page.locator("tr.bps-game-row").filter(has_text=number).first
        if not row.is_visible():
            self._page.locator(".nav-link", has_text="Calendrier complet").first.click()
        # It also starts with the address of the previous match, until the right one comes in.
        with self._page.expect_response(VENUE, timeout=10_000):
            row.dispatch_event("click")
        self._page.wait_for_timeout(500)
        shown = self._page.evaluate(READ_SHEET)
        close = self._page.locator(".modal .close").filter(visible=True).first
        close.dispatch_event("click")
        close.wait_for(state="hidden")
        if not shown or number not in shown["title"]:
            return None
        kits = {HEAD_START.sub("", name): kit for name, *kit in shown["kits"]}
        return Sheet(kits, shown["address"])

    def read_referees(self, url: str) -> dict[str, list[str]]:
        """Referees by match number, from the page itself or from the file it links to."""
        self._open(url)
        file = self._page.locator('a[href$=".pdf"]', has_text=re.compile("désignations", re.I))
        if not file.count():
            return referees.from_rows(self._page.evaluate(READ_TABLES))
        response = self._page.request.get(file.first.evaluate("link => link.href"))
        return referees.from_rows(referees.read_pdf(response.body()))

    def _matches(self, shown: str, **known: str) -> list[Match]:
        rows = self._page.evaluate(READ_MATCHES, shown)
        matches = [Match.from_row({**row, **known}) for row in rows]
        # An uneven cup is filled up with teams such as "bye-1", which do not exist.
        return [match for match in matches if not (BYE.match(match.home) or BYE.match(match.away))]

    def _open(self, url: str) -> None:
        server = urlsplit(url).netloc
        if self._misses[server] >= MISSES:
            raise Unreachable(f"{server} does not answer")
        time.sleep(max(0.0, self._next_visit - time.monotonic()))
        try:
            self._page.goto(url, wait_until="domcontentloaded")
        except BrowserError as error:
            self._misses[server] += 1
            if self._misses[server] == MISSES:
                log.warning("%s does not answer, we leave it alone until the next run", server)
            raise Unreachable(error.message) from error
        finally:
            self._next_visit = time.monotonic() + PAUSE
        self._misses[server] = 0

    def _options(self, menu: str) -> Locator:
        box = self._page.locator(".multiselect").filter(has=self._page.get_by_placeholder(menu))
        return box.locator("li.multiselect__element")

    def _pick(self, menu: str, name: str, parameter: str) -> int:
        """Pick a name in a menu and return its number, which then shows in the address."""
        option = self._options(menu).filter(has_text=re.compile(rf"^\s*{re.escape(name)}\s*$"))
        option.first.wait_for(state="attached")
        field = self._page.get_by_placeholder(menu)
        field.focus()
        field.fill(name)
        option.first.click()
        self._page.wait_for_url(re.compile(rf"[?&]{parameter}=\d+"), wait_until="commit")
        return int(parse_qs(urlsplit(self._page.url).query)[parameter][0])


@contextmanager
def visit(contact: str) -> Iterator[Website]:
    """Open the website, with an address in the user agent for whoever reads their logs."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        chrome = browser.new_page().evaluate("navigator.userAgent")
        page = browser.new_page(user_agent=f"{chrome} entre-deux (+{contact})", locale="fr-BE")
        page.set_default_timeout(PATIENCE)
        page.route("**/*", _skip_media)
        yield Website(page)
        browser.close()


def _skip_media(route: Route) -> None:
    # Logos and fonts make up most of the weight of these pages, and we only want the text.
    if route.request.resource_type in {"image", "media", "font"}:
        route.abort()
    else:
        route.continue_()
