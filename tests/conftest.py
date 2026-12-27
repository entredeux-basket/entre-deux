# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

import json
import threading
from datetime import UTC, datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from entredeux import awbb
from entredeux.cups import Cup
from entredeux.matches import Match, merge

HERE = Path(__file__).parent
NOW = datetime(2026, 12, 22, 21, 17, tzinfo=UTC)


@pytest.fixture
def rows() -> list[dict]:
    """Some matches of BC Fernelmont, as shown on awbb.be on 22 December 2026."""
    return json.loads((HERE / "fernelmont.json").read_text(encoding="utf-8"))


@pytest.fixture
def matches(rows) -> list[Match]:
    return merge([], [Match.from_row(row) for row in rows], NOW)


@pytest.fixture
def cup() -> Cup:
    """The whole women's cup of Namur on the same day, with the quarter-finals still to play."""
    rows = json.loads((HERE / "coupe-dames.json").read_text(encoding="utf-8"))
    name = "Coupe Dames Namur"
    matches = [Match.from_row({**row, "series": name, "postponed": False}) for row in rows]
    return Cup(6450, "NA202", name, "2026-12-22", matches)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def local_page():
    """Point the reader at page.html, so that testing never bothers the AWBB."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=HERE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with pytest.MonkeyPatch.context() as patch:
        site = f"http://127.0.0.1:{server.server_port}"
        page = f"{site}/page.html"
        patch.setattr(awbb, "CALENDAR", page)
        patch.setitem(awbb.CUPS, "NA", page)
        patch.setitem(awbb.RANKINGS, "NA", page)
        patch.setitem(awbb.REFEREES, "NA", f"{site}/referees.html")
        patch.setattr(awbb, "PAUSE", 0)
        patch.setattr(awbb, "SHORT_PAUSE", 0)
        patch.setattr(awbb, "PATIENCE", 1500)
        yield
    server.shutdown()
