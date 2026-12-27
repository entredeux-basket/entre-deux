# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

import json
import tomllib
from datetime import UTC, date, datetime

import pytest
from playwright.sync_api import Error as BrowserError

from entredeux import __main__ as cli
from entredeux import awbb
from entredeux.awbb import Website


@pytest.fixture
def project(tmp_path, monkeypatch, local_page):
    """A fresh copy of the project, which does not follow any club yet."""
    paths = {
        "FOLLOWED": "clubs.toml",
        "EVENTS": "events.toml",
        "THEME": "theme.toml",
        "DATA": "data",
        "DIRECTORY": "data/directory.json",
        "CACHE": ".cache",
        "DIST": "dist",
        "SQUADS": "teams",
    }
    for name, path in paths.items():
        monkeypatch.setattr(cli, name, tmp_path / path)
    # Most tests can do without these, and they take a while.
    monkeypatch.setattr(cli, "RANKINGS", {})
    monkeypatch.setattr(cli, "SHEETS_PER_PAGE", 1)
    (tmp_path / "data").mkdir()
    (tmp_path / "clubs.toml").touch()
    (tmp_path / "events.toml").touch()
    (tmp_path / "theme.toml").write_text('palette = "8da7be"\n[colours]\nwall = 1\n', "utf-8")
    directory = {"read": date.today().isoformat(), "provinces": {"namur": ["BC Fernelmont"]}}
    (tmp_path / "data/directory.json").write_text(json.dumps(directory), encoding="utf-8")
    return tmp_path


def club_page(project):
    return json.loads((project / "dist/bc-fernelmont/matches.json").read_text(encoding="utf-8"))


def test_follows_a_new_club(project, rows):
    assert cli.main(["--add", "BC Fernelmont"]) == 0

    clubs = tomllib.loads((project / "clubs.toml").read_text(encoding="utf-8"))["club"]
    assert clubs == [{"id": 1477, "name": "BC Fernelmont", "province": "namur"}]
    saved = json.loads((project / "data/bc-fernelmont.json").read_text(encoding="utf-8"))
    assert len(saved) == len(rows)
    assert (project / "dist/bc-fernelmont/dames-a.ics").exists()

    # The stand-in only has the women's cup. The others do not get in the way.
    assert [path.name for path in (project / "dist/coupes").iterdir()] == ["na202.json"]

    cli.main(["--add", "BC Fernelmont"])
    assert (project / "clubs.toml").read_text(encoding="utf-8").count("[[club]]") == 1


def test_reads_rankings_shirts_and_referees(project, monkeypatch):
    monkeypatch.setattr(cli, "RANKINGS", awbb.RANKINGS)
    monkeypatch.setattr(cli, "SHEETS_PER_PAGE", 3)
    cli.main(["--add", "BC Fernelmont"])

    page = json.loads((project / "dist/bc-fernelmont/matches.json").read_text(encoding="utf-8"))
    assert [row["team"] for row in page["rankings"]["NA121"]["table"]] == [
        "RBC Erpent A",
        "BC Fernelmont A",
    ]
    played = next(one for one in page["teams"][0]["matches"] if one["number"] == "NA121037")
    assert played["referees"] == ["Anne Van Loo", "Jean Marc Petit"]
    assert not any("Van Loo" in path.read_text("utf-8") for path in project.glob("data/**/*.json"))

    # Building the website again does not lose them.
    cli.main(["--offline"])
    again = next(one for one in club_page(project)["teams"][0]["matches"] if one == played)
    assert again["referees"] == played["referees"]

    # The stand-in does not have the other series. We remember it, to look again tomorrow.
    missing = json.loads((project / "data/rankings/na125.json").read_text(encoding="utf-8"))
    assert (missing["id"], missing["table"]) == (0, [])

    sheets = json.loads((project / "data/sheets.json").read_text(encoding="utf-8"))
    assert sheets["season"] == 2026
    assert 3 <= len(sheets["addresses"]) <= 6, "three from the club, three from its cup"


def test_leaves_the_rest_for_the_next_run(project, monkeypatch):
    monkeypatch.setattr(cli, "SPARE_TIME", -1)
    assert cli.main(["--add", "BC Fernelmont"]) == 0
    assert not (project / "data/cups").exists()
    assert (project / "dist/bc-fernelmont/dames-a.ics").exists()


def test_only_reads_the_new_clubs_when_someone_waits(project, monkeypatch):
    cli.main(["--add", "BC Fernelmont"])
    asked = []
    monkeypatch.setattr(cli, "refresh", lambda website, club, now: asked.append(club["name"]))
    with (project / "clubs.toml").open("a", encoding="utf-8") as file:
        file.write('\n[[club]]\nid = 1\nname = "RBC Ciney"\nprovince = "namur"\n')
    assert cli.main(["--only-new"]) == 0
    assert asked == ["RBC Ciney"]


def test_the_clubs_that_had_to_wait_go_first(project, monkeypatch):
    names = ["A", "B", "C"]
    clubs = [
        f'[[club]]\nid = {id}\nname = "{name}"\nprovince = "namur"\n'
        for id, name in enumerate(names)
    ]
    (project / "clubs.toml").write_text("\n".join(clubs), encoding="utf-8")
    today = datetime.now(UTC).replace(hour=0, minute=0).isoformat(timespec="minutes")
    (project / "data").joinpath("readings.json").write_text(json.dumps(dict.fromkeys(names, today)))
    asked = []

    def refresh(website, club, now):
        asked.append(club["name"])
        clock.append(cli.CALENDAR_TIME * 0.6)

    clock = [0]
    monkeypatch.setattr(cli, "refresh", refresh)
    monkeypatch.setattr(cli.time, "monotonic", lambda: sum(clock))
    cli.main([])
    assert asked == ["A", "B"], "C does not fit"
    cli.main([])
    assert asked[2:] == ["C", "A"]


def test_an_unknown_club_does_not_stop_the_others(project):
    assert cli.main(["--add", "$(rm -rf /)", "--add", "BC Fernelmont"]) == 1
    assert (project / "clubs.toml").read_text(encoding="utf-8").count("[[club]]") == 1
    assert (project / "dist/bc-fernelmont/dames-a.ics").exists()


def test_a_strange_cup_does_not_hold_back_the_calendars(project, monkeypatch):
    def strange(*args):
        raise ValueError("time data '-' does not match format '%d/%m/%Y'")

    monkeypatch.setattr(Website, "read_series", strange)
    assert cli.main(["--add", "BC Fernelmont"]) == 0
    assert (project / "dist/bc-fernelmont/dames-a.ics").exists()


def test_keeps_the_last_matches_when_reading_fails(project, rows, monkeypatch):
    def broken(*args):
        raise BrowserError("page introuvable")

    cli.main(["--add", "BC Fernelmont"])
    before = club_page(project)["read"]
    monkeypatch.setattr(Website, "read_matches", broken)

    assert cli.main([]) == 1
    assert club_page(project)["read"] == before[:16] + ":00+00:00"
    assert len(club_page(project)["teams"][0]["matches"]) > 30


def test_only_worries_when_the_silence_lasts(project, monkeypatch):
    cli.main(["--add", "BC Fernelmont"])
    nobody = "http://127.0.0.1:9/"
    monkeypatch.setattr(awbb, "CALENDAR", nobody)
    monkeypatch.setitem(awbb.RANKINGS, "NA", nobody)
    monkeypatch.setattr(cli, "RANKINGS", awbb.RANKINGS)
    assert cli.main([]) == 0
    assert not (project / "data/rankings").exists(), "we did not even get to look"

    long_ago = json.dumps({"BC Fernelmont": "2026-08-01T04:23+00:00"})
    (project / "data/readings.json").write_text(long_ago, encoding="utf-8")
    assert cli.main([]) == 1
    assert club_page(project)["read"] == "2026-08-01T04:23:00+00:00"
