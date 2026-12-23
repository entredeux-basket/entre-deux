"""Drives a real Chrome on a local stand-in for the calendar page."""

import pytest

from entredeux import awbb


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


def test_club_without_matches(website):
    assert website.read_matches(1400) == []
