# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Staff and players, which clubs fill in themselves: no federation page has them.

Each team has its own file, for instance teams/bc-fernelmont/dames-a.toml:

    season = "2026-2027"

    [[staff]]
    role = "Coach"
    name = "..."

    [[players]]
    number = 7
    name = "..."
    position = "Meneuse"
"""

from __future__ import annotations

import logging
import tomllib
from pathlib import Path

from .teams import SENIORS, Team

log = logging.getLogger(__name__)


def load(path: Path, team: Team, season: str) -> dict | None:
    """Nothing when the file belongs to another season, or has a mistake in it."""
    if not path.exists():
        return None
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
        staff = _people(content, "staff", ("role", "name"))
        players = _people(content, "players", ("number", "name", "position"))
    except (tomllib.TOMLDecodeError, AttributeError, TypeError) as error:
        log.warning("%s: %s", path, error)
        return None
    if content.get("season") != season or not (staff or players):
        return None
    # The names of children have no place on a public page, whoever wrote them down.
    return {"staff": staff, "players": players if team.age == SENIORS else []}


def _people(content: dict, group: str, facts: tuple[str, ...]) -> list[dict[str, str]]:
    return [
        {fact: str(person.get(fact, "")) for fact in facts}
        for person in content.get(group, [])
        if person.get("name")
    ]
