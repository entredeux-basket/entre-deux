import json
import tomllib
from datetime import date

import pytest
from playwright.sync_api import Error as BrowserError

from entredeux import __main__ as cli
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
        "DIST": "dist",
    }
    for name, path in paths.items():
        monkeypatch.setattr(cli, name, tmp_path / path)
    (tmp_path / "data").mkdir()
    (tmp_path / "clubs.toml").touch()
    (tmp_path / "events.toml").touch()
    (tmp_path / "theme.toml").write_text('palette = "8da7be"\n[colours]\nwall = 1\n', "utf-8")
    directory = {"read": date.today().isoformat(), "provinces": {"namur": ["BC Fernelmont"]}}
    (tmp_path / "data/directory.json").write_text(json.dumps(directory), encoding="utf-8")
    return tmp_path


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
    monkeypatch.setattr(Website, "read_matches", broken)

    assert cli.main([]) == 1
    club = json.loads((project / "dist/bc-fernelmont/matches.json").read_text(encoding="utf-8"))
    assert club["upToDate"] is False
    assert len(club["teams"][0]["matches"]) > 30
