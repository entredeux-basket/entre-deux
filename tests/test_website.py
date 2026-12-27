# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

import json
import re
from dataclasses import replace
from datetime import date
from xml.etree import ElementTree

import pytest
from conftest import NOW

from entredeux.rankings import Championship, Row
from entredeux.sheets import Sheet, Sheets
from entredeux.teams import Fixture
from entredeux.website import ADDRESS, Club, Extras, _competitions, build

EVENT = {
    "date": date(2027, 5, 15),
    "name": "Coupe 3x3 de Namur",
    "note": "Sur inscription.",
    "source": "https://example.org",
    "province": "namur",
    "youngest": 12,
}


THEME = {"palette": "https://coolors.co/8da7be-554640", "colours": {"wall": 1, "text": 2}}


def test_build(matches, cup, tmp_path):
    club = Club(1477, "BC Fernelmont", "namur", matches)
    target = tmp_path / "dist"
    directory = {"namur": ["BC Fernelmont", "RBC Ciney"]}
    build(target, [club], directory, [cup], [EVENT], THEME, "me/repo", NOW, Extras())

    index = json.loads((target / "index.json").read_text(encoding="utf-8"))
    assert index["followed"] == {"BC Fernelmont": "bc-fernelmont"}
    assert index["provinces"][-1] == {"name": "Namur", "clubs": ["BC Fernelmont", "RBC Ciney"]}
    assert (target / "index.html").exists()
    assert "--text: #554640;" in (target / "theme.css").read_text(encoding="utf-8")

    teams = json.loads((target / "bc-fernelmont/matches.json").read_text(encoding="utf-8"))["teams"]
    women = teams[0]
    assert (women["slug"], women["season"]) == ("dames-a", "2026-2027")
    assert [one["name"] for one in women["competitions"]] == [
        "Championnat P1",
        "Coupe de Namur Dames",
    ]

    quarter = next(match for match in women["matches"] if match["date"] == "2027-01-22")
    assert (quarter["code"], quarter["round"], quarter["tree"]) == (
        "NA202",
        "quart de finale",
        True,
    )
    tree = json.loads((target / "coupes/na202.json").read_text(encoding="utf-8"))
    assert tree["rounds"][-1] == "Finale"

    calendar = (target / "bc-fernelmont/dames-a.ics").read_text(encoding="utf-8")
    assert calendar.count("BEGIN:VEVENT") == len(women["matches"]) + 1
    assert "Coupe 3x3 de Namur" in calendar
    assert "3x3" not in (target / "bc-fernelmont/u10-b.ics").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("today", "first"),
    [("2026-12-26", "NA151"), ("2027-01-16", "NA151"), ("2027-01-17", "NA654")],
)
def test_the_championship_of_the_last_match_comes_first(matches, today, first):
    autumn = replace(matches[0], number="NA151001", date="2026-12-13", score="60-50")
    winter = replace(matches[0], number="NA654001", date="2027-01-16", score="")
    fixtures = [Fixture(match, "championnat", True) for match in (autumn, winter)]
    assert _competitions(fixtures, today)[0]["code"] == first


def test_search_engines_get_every_page(matches, cup, tmp_path):
    club = Club(1477, "BC Fernelmont", "namur", matches)
    target = tmp_path / "dist"
    build(target, [club], {}, [cup], [], THEME, "me/repo", NOW, Extras())

    tree = ElementTree.parse(target / "sitemap.xml")
    pages = [node.text for node in tree.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert pages[:2] == [ADDRESS, f"{ADDRESS}coupe.html?coupe=na202"]
    assert f"{ADDRESS}?club=BC+Fernelmont&equipe=dames-a" in pages
    assert f"Sitemap: {ADDRESS}sitemap.xml" in (target / "robots.txt").read_text("utf-8")
    assert "noindex" not in (target / "index.html").read_text("utf-8")


def test_a_change_gives_every_link_a_new_version(tmp_path):
    def links(theme):
        build(tmp_path / "dist", [], {}, [], [], theme, "me/repo", NOW, Extras())
        pages = [*(tmp_path / "dist").glob("*.html"), *(tmp_path / "dist").glob("*.js")]
        found = [
            re.findall(r'"([\w./-]+\.(?:css|js))(\?\w+)?"', page.read_text("utf-8"))
            for page in pages
        ]
        return {link: version for page in found for link, version in page}

    before = links(THEME)
    assert {"app.js", "style.css", "theme.css", "./common.js"} <= before.keys()
    assert len(set(before.values())) == 1, "they all go together"
    assert before == links(THEME)
    assert before["app.js"] != links({**THEME, "gradient": False})["app.js"]


def test_a_calendar_for_each_match_to_come(matches, cup, tmp_path):
    club = Club(1477, "BC Fernelmont", "namur", matches)
    target = tmp_path / "dist"
    build(target, [club], {}, [cup], [], THEME, "me/repo", NOW, Extras())

    single = (target / "matchs/NA202060.ics").read_text(encoding="utf-8")
    assert single.count("BEGIN:VEVENT") == 1
    assert "SUMMARY:Coupe : BC Fernelmont A – J.S.La Plante A" in single
    other = (target / "matchs/NA202059.ics").read_text(encoding="utf-8")
    assert "DTSTAMP:20261222T000000Z" in other
    assert not (target / "matchs/NA202058.ics").exists(), "no date yet"
    assert not (target / "matchs/NA202052.ics").exists(), "played in October"


def test_extras(matches, cup, tmp_path):
    club = Club(1477, "BC Fernelmont", "namur", matches)
    quarter = next(match for match in cup.matches if match.number == "NA202060")
    sheets = Sheets(2026)
    kit = ["maillot rouge et short rouge", ""]
    sheets.add(quarter, Sheet({"BC Fernelmont A": kit}, "Rue de la Rénovation 8, 5380 Noville"))
    row = Row(1, "RBC Erpent A", 13, 9, 4, 0, 821, 759, 31)
    ranking = Championship(6148, "NA121", "Provincial 1 Dames", 2026, "2026-12-22", "", [row])
    extras = Extras({"NA121": ranking}, sheets, {"NA202060": ["Anne Van Loo"]}, tmp_path)
    (tmp_path / "bc-fernelmont").mkdir()
    (tmp_path / "bc-fernelmont/dames-a.toml").write_text(
        'season = "2026-2027"\n[[staff]]\nrole = "Coach"\nname = "Anne Petit"\n', "utf-8"
    )
    target = tmp_path / "dist"
    build(target, [club], {}, [cup], [], THEME, "me/repo", NOW, extras)

    page = json.loads((target / "bc-fernelmont/matches.json").read_text(encoding="utf-8"))
    assert page["rankings"]["NA121"]["table"][0]["points"] == 31
    red = [{"shirt": "rouge", "shorts": "rouge"}]
    assert page["shirts"]["NA202"] == {"BC Fernelmont A": red}
    assert page["teams"][0]["squad"]["staff"][0]["name"] == "Anne Petit"
    shown = next(match for match in page["teams"][0]["matches"] if match["number"] == "NA202060")
    assert shown["referees"] == ["Anne Van Loo"]
    assert shown["address"] == "Rue de la Rénovation 8, 5380 Noville"

    tree = json.loads((target / "coupes/na202.json").read_text(encoding="utf-8"))
    assert tree["name"] == "Coupe de Namur Dames"
    assert tree["shirts"]["BC Fernelmont A"] == red
    assert tree["sheets"]["NA202060"]["address"] == shown["address"]
    calendar = (target / "bc-fernelmont/dames-a.ics").read_text(encoding="utf-8")
    assert "5380 Noville" in calendar.replace("\n ", "")
