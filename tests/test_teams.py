# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

import pytest

from entredeux.matches import Match
from entredeux.teams import SENIORS, Series, by_team, level, split_name

# As written by the five provinces, the region and the national federation.
SERIES = {
    "Provincial 1 Dames": ("championnat", SENIORS, True),
    "Provincial 2 Messieurs Série B": ("championnat", SENIORS, False),
    "R2 Dames B": ("championnat", SENIORS, True),
    "Top Division Women Régional": ("championnat", SENIORS, True),
    "TDW1": ("championnat", SENIORS, True),
    "P2 Dames $": ("championnat", SENIORS, True),
    "Provincial PU16 - Série A": ("championnat", 16, False),
    "Provincial PU19 Filles": ("championnat", 19, True),
    "Provincial U12 Garçons et Mixtes Série A": ("championnat", 12, False),
    "U18H Silver 2 C": ("championnat", 18, False),
    "Final Four U19D": ("championnat", 19, True),
    "U12MXA": ("championnat", 12, False),
    "U12 Hommes D": ("championnat", 12, False),
    "U8M H": ("championnat", 8, False),
    "Coupe Dames Namur": ("coupe", SENIORS, True),
    "Coupe AWBB Dames - Poule F": ("coupe", SENIORS, True),
    "Coupe de Belgique DD": ("coupe", SENIORS, True),
    "Coupe U16D": ("coupe", 16, True),
    "CSH": ("coupe", SENIORS, False),
    "CSD": ("coupe", SENIORS, True),
    "CU18": ("coupe", 18, False),
    "BBWCU14H": ("coupe", 14, False),
    "CProv Hommes - phase finale": ("coupe", SENIORS, False),
    "Poule J": ("coupe", SENIORS, None),
    "Amicaux Seniors": ("amical", SENIORS, None),
    "Amicaux Dames": ("amical", SENIORS, True),
    "Basket Belgium OEFENW. Women": ("amical", SENIORS, True),
}


@pytest.mark.parametrize("name", SERIES)
def test_series(name):
    series = Series.parse(name)
    assert (series.kind, series.ages[0], series.women) == SERIES[name]


def test_team_names():
    assert split_name("BC Fernelmont A") == ("BC Fernelmont", "A")
    assert split_name("BC Boninne D (+8)") == ("BC Boninne", "D")
    assert split_name("Union Huy Basket (+10)") == ("Union Huy Basket", "")
    assert split_name("Junior Arlonais 1") == ("Junior Arlonais", "1")
    assert split_name("New Conti 21") == ("New Conti 21", "")
    assert split_name("BC Miavoye GH") == ("BC Miavoye GH", "")


def test_fernelmont(matches):
    teams = {team.label: fixtures for team, fixtures in by_team(matches, "BC Fernelmont").items()}
    assert list(teams) == [
        "Dames A", "Dames B", "Messieurs A", "Messieurs B", "Messieurs C",
        "U19 filles A", "U16 garçons A", "U10 B",
    ]  # fmt: skip

    women = teams["Dames A"]
    assert sum(fixture.kind == "championnat" for fixture in women) == 22
    assert [f.match.number for f in women if f.kind == "coupe"] == [
        "NA202039", "NA202052", "NA202060",
    ]  # fmt: skip
    # Nothing says whether these are for the women or the men, so both get them.
    assert all(not fixture.certain for fixture in women if fixture.kind == "amical")
    # There is only one team C, so there is no doubt.
    assert all(fixture.certain for fixture in teams["Messieurs C"])


def game(number, series, home, away="Another Club"):
    return Match(number, series, home, away, date="2026-10-11")


def test_young_teams_with_the_same_letter():
    """Basket Namur Capitale has an U16 "A" in the province and another one in the region."""
    matches = [
        game("NA156001", "Provincial PU16 Filles", "Club A"),
        game("AW153001", "U16 Dames Electrum A", "Club A"),
        game("NA206001", "Coupe U16 Dames", "Club A"),
        game("AW247001", "Coupe AWBB U16 Dames", "Club A"),
    ]
    teams = {
        team.label: [fixture.match.number for fixture in fixtures]
        for team, fixtures in by_team(matches, "Club").items()
    }
    assert teams == {
        "U16 filles A": ["NA156001", "NA206001"],
        "U16 filles A (régional)": ["AW153001", "AW247001"],
    }


def test_cup_pool_without_a_name():
    """Liège calls them "Poule J", so the letter of the team has to do."""
    matches = [
        game("LG408023", "P4 Hommes B", "Club"),
        game("LG416303", "P3 Dames A", "Club C"),
        game("LG910002", "Poule J", "Club C (+5)"),
    ]
    teams = {team.label: fixtures for team, fixtures in by_team(matches, "Club").items()}
    assert [fixture.match.number for fixture in teams["Dames C"]] == ["LG416303", "LG910002"]
    assert teams["Dames C"][1].certain


def test_two_teams_of_the_same_club():
    matches = [game("NA1", "Provincial 3 Messieurs", "Club B", "Club C")]
    assert [team.label for team in by_team(matches, "Club")] == ["Messieurs B", "Messieurs C"]


@pytest.mark.parametrize(
    ("number", "series", "name"),
    [
        ("NA121001", "Provincial 1 Dames", "Championnat P1"),
        ("NA113001", "Provincial 2 Messieurs Série B", "Championnat P2, série B"),
        ("NA151001", "Provincial PU16 - Série A", "Championnat U16, série A"),
        ("NA654001", "Provincial 2ème tour U16 - Série 4", "Championnat 2e tour U16, série 4"),
        ("NA171001", "Provincial U12 Garçons et Mixtes Série A", "Championnat U12, série A"),
        ("LU111001", "P2 Dames $", "Championnat P2"),
        ("BW194001", "U12MXD", "Championnat U12 D"),
        ("AW123001", "U18H Silver 2 C", "Championnat U18 Silver 2 C"),
        ("NA202001", "Coupe Dames Namur", "Coupe de Namur Dames"),
        ("LU240001", "Coupe U16D", "Coupe du Luxembourg U16 filles"),
        ("AW217001", "Coupe AWBB Hommes - Phase finale", "Coupe AWBB Messieurs, phase finale"),
        ("NA300001", "Amicaux Seniors", "Amical"),
    ],
)
def test_level(number, series, name):
    assert level(Match(number, series)) == name
