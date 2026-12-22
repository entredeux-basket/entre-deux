"""Read clubs and matches from the AWBB website.

The calendar data is only served to the website's own pages. So we open those pages in a real
browser, like any visitor, and read the tables they display.
"""

from __future__ import annotations

import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Locator, Page, Route, sync_playwright
from playwright.sync_api import TimeoutError as PageTimeout

from .matches import Match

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

# Seconds between two pages. All of these websites ask for it in their robots.txt.
PAUSE = 10

READ_MATCHES = Path(__file__).with_name("read_matches.js").read_text(encoding="utf-8")

# The page lists every match twice, once by date and once by series, and fills both lists
# separately. Reading before they agree would miss matches.
BOTH_LISTS_READY = """() => {
  const rows = [...document.querySelectorAll("tr.bps-game-row")];
  const byDate = rows.filter((row) => row.querySelector(".game-serie-short-name"));
  return byDate.length > 0 && rows.length === 2 * byDate.length;
}"""


def calendar_url(club_id: int) -> str:
    return f"{CALENDAR}?club_id={club_id}&serie_tab=ranking"


class Website:
    def __init__(self, page: Page) -> None:
        self._page = page
        self._next_visit = 0.0

    def list_clubs(self, url: str) -> list[str]:
        """Names in the "Par club" menu of a provincial calendar."""
        self._open(url)
        options = self._club_options()
        options.first.wait_for(state="attached")
        return [name.strip() for name in options.all_text_contents()]

    def find_club(self, name: str) -> int:
        """Pick a club in the menu and return its number, which then shows in the address."""
        self._open(CALENDAR)
        option = self._club_options().filter(has_text=re.compile(rf"^\s*{re.escape(name)}\s*$"))
        option.first.wait_for(state="attached")
        menu = self._page.get_by_placeholder("Par club")
        menu.focus()
        menu.fill(name)
        option.first.click()
        self._page.wait_for_url(re.compile(r"[?&]club_id=\d+"), wait_until="commit")
        return int(parse_qs(urlsplit(self._page.url).query)["club_id"][0])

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
        return [Match.from_row(row) for row in self._page.evaluate(READ_MATCHES)]

    def _open(self, url: str) -> None:
        time.sleep(max(0.0, self._next_visit - time.monotonic()))
        self._page.goto(url, wait_until="domcontentloaded")
        self._next_visit = time.monotonic() + PAUSE

    def _club_options(self) -> Locator:
        menu = self._page.locator(".multiselect").filter(
            has=self._page.get_by_placeholder("Par club")
        )
        return menu.locator("li.multiselect__element")


@contextmanager
def visit(contact: str) -> Iterator[Website]:
    """Open the website, with an address in the user agent for whoever reads their logs."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        chrome = browser.new_page().evaluate("navigator.userAgent")
        page = browser.new_page(user_agent=f"{chrome} entre-deux (+{contact})", locale="fr-BE")
        page.set_default_timeout(45_000)
        page.route("**/*", _skip_media)
        yield Website(page)
        browser.close()


def _skip_media(route: Route) -> None:
    # Logos and fonts make up most of the weight of these pages, and we only want the text.
    if route.request.resource_type in {"image", "media", "font"}:
        route.abort()
    else:
        route.continue_()
