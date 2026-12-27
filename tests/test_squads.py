# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

from entredeux import squads
from entredeux.teams import SENIORS, Team

FILE = """
season = "2026-2027"

[[staff]]
role = "Coach"
name = "Anne Petit"

[[players]]
number = 7
name = "Zoé Lambert"

[[players]]
number = 8
name = ""
"""
WOMEN = Team(SENIORS, True, "A")


def write(folder, text):
    path = folder / "dames-a.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_reads_a_team(tmp_path):
    squad = squads.load(write(tmp_path, FILE), WOMEN, "2026-2027")
    assert squad["staff"] == [{"role": "Coach", "name": "Anne Petit"}]
    assert squad["players"] == [{"number": "7", "name": "Zoé Lambert", "position": ""}]


def test_never_names_young_players(tmp_path):
    squad = squads.load(write(tmp_path, FILE), Team(16, True, "A"), "2026-2027")
    assert squad["staff"]
    assert squad["players"] == []


def test_ignores_what_it_cannot_use(tmp_path):
    assert squads.load(tmp_path / "missing.toml", WOMEN, "2026-2027") is None
    assert squads.load(write(tmp_path, FILE), WOMEN, "2027-2028") is None
    assert squads.load(write(tmp_path, 'season = "2026-2027'), WOMEN, "2026-2027") is None
    assert squads.load(write(tmp_path, 'staff = ["Anne"]'), WOMEN, "2026-2027") is None
