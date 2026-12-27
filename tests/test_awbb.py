# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Drives a real Chrome on a local stand-in for the calendar page."""

import pytest

from entredeux import awbb
from entredeux.sheets import teams


@pytest.fixture(scope="module")
def website(local_page):
    with awbb.visit("https://example.org") as website:
        yield website


def test_lists_clubs(website):
    clubs = website.list_clubs(awbb.CALENDAR)
    assert clubs == ["BC Boninne", "BC Centre Gaume", "BC Centre Gaume Tintigny", "BC Fernelmont"]


def test_finds_a_club_whose_name_starts_another(website):
    assert website.find_club("BC Centre Gaume") == 1400


def test_reads_every_match(website, rows):
    matches = website.read_matches(1477)
    assert len(matches) == len(rows)

    cup = next(match for match in matches if match.number == "NA202060")
    assert cup.series == "Coupe Dames Namur"
    assert (cup.date, cup.time, cup.round) == ("2027-01-22", "19:00", "4")
    assert (cup.home, cup.away) == ("BC Fernelmont A", "J.S.La Plante A")

    forfeit = next(match for match in matches if match.number == "NA125029")
    assert (forfeit.away, forfeit.status) == ("BC Givet-Doische B", "forfait")


def test_reads_a_whole_cup(website, cup):
    assert website.find_series(awbb.CUPS["NA"], "Coupe Dames Namur") == 6450
    assert website.read_series(6450, "Coupe Dames Namur") == cup.matches


def test_reads_a_ranking(website):
    assert website.find_series(awbb.RANKINGS["NA"], "Provincial 1 Dames") == 6148
    table, matches = website.read_ranking(awbb.RANKINGS["NA"], 6148, "Provincial 1 Dames")
    assert [(row.rank, row.team, row.points) for row in table] == [
        (1, "RBC Erpent A", 31),
        (2, "BC Fernelmont A", 21),
    ]
    assert (table[1].won, table[1].lost, table[1].scored, table[1].conceded) == (5, 6, 582, 650)
    assert {match.number[:5] for match in matches} == {"NA121"}


def test_opens_matches_one_after_the_other(website, cup):
    website.read_series(6450, cup.name)
    for number, address in [
        ("NA202060", "Rue du Hall Sportif de Fernelmont, 1 , 5000 Namur"),
        ("NA202059", "Rue du CS Maillen, 1 , 5000 Namur"),
    ]:
        match = next(match for match in cup.matches if match.number == number)
        assert match.venue in address
        sheet = website.read_sheet(number)
        assert website._page.locator(".modal").filter(visible=True).count() == 0
        assert sheet.address == address
        assert sheet.kits[teams(match)[1]] == [
            "maillot rouge et noir et short noir",
            "(Jeu de réserve : maillot bleu et short jaune)",
        ]


def test_reads_the_referees(website):
    assert website.read_referees(awbb.REFEREES["NA"]) == {
        "NA121037": ["Anne Van Loo", "Jean Marc Petit"]
    }


def test_club_without_matches(website):
    assert website.read_matches(1400) == []


def test_stops_knocking_when_nobody_answers(website, monkeypatch):
    visits = []
    goto = website._page.goto

    def count(url, **options):
        visits.append(url)
        return goto(url, **options)

    monkeypatch.setattr(website._page, "goto", count)
    monkeypatch.setattr(awbb, "PAUSE", 0.3)  # Chrome needs a moment to show its own error page
    for _ in range(4):
        with pytest.raises(awbb.Unreachable):
            website.list_clubs("http://127.0.0.1:9/")
    assert len(visits) == awbb.MISSES
    assert website.list_clubs(awbb.CALENDAR), "the others are still open"
