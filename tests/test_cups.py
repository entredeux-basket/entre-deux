# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

from dataclasses import replace
from datetime import date

import pytest

from entredeux import cups
from entredeux.cups import draw, has_tree, is_outdated, round_names, rounds
from entredeux.matches import Match


def match(number, home, away, score="", day="2026-10-04", **more) -> Match:
    return Match(f"NA202{number:03}", "Coupe Dames", home, away, date=day, score=score, **more)


def test_every_match_finds_its_place(cup):
    columns = rounds(draw(cup.matches))
    assert [len(ties) for ties in columns] == [8, 16, 8, 4, 2, 1]
    placed = {tie.match.number for ties in columns for tie in ties if tie.match}
    assert placed == {match.number for match in cup.matches}


def test_names_the_rounds(cup):
    names = round_names(cup)
    assert names["NA202002"] == "1er tour"  # eight matches, but not a real "huitième"
    assert names["NA202039"] == "seizième de finale"
    assert names["NA202060"] == "quart de finale"
    assert names["NA202062"] == "demi-finale"


def test_adds_the_final_that_is_not_published(cup):
    (final,) = draw(cup.matches)
    assert final.match is None
    assert [side.before.match.number for side in final.sides] == ["NA202061", "NA202062"]


def test_next_round_beats_the_score():
    """The head start may already be counted, or the winner may have been disqualified."""
    first = match(1, "A", "B", "50-48", day="2026-09-01")
    (last,) = draw([first, match(2, "C", "Vainqueur NA202001")])
    assert last.away.team == "A"
    assert last.away.before.winner == "A"


def test_blank_final():
    semis = [match(1, "A", "B"), match(2, "C", "D", "60-50")]
    (final,) = draw([*semis, match(3, "", "", day="2027-03-20")])
    assert [side.team for side in final.sides] == ["", "C"]


def test_both_teams_withdrew():
    lost = match(1, "A", "B", "2-1", day="2026-09-01", status="forfait")
    (last,) = draw([lost, match(2, "", "C", "0-20", status="forfait")])
    assert last.home.before.match == lost
    assert (last.home.team, last.home.before.winner) == ("", "")


def test_match_given_without_being_played():
    given = Match("NA202002", "Coupe Dames", "A", "B", score="20-0")
    first = match(1, "C", "D", "50-40", day="2026-08-22")
    (last,) = draw([match(33, "C", "A", day="2026-09-26"), given, first])
    assert [side.before.match for side in last.sides] == [first, given]


def test_going_through_without_an_opponent():
    alone = match(2, "Vainqueur NA202001", "A", day="2026-09-21")
    (last,) = draw([alone, match(3, "A", "B", "60-50")])
    assert last.home.before.match == alone
    assert last.home.before.is_over


def test_a_club_that_changes_letter():
    """BC Malonne A won its match, and the draw then calls it BC Malonne B."""
    won = match(1, "BC Malonne A", "Ramillies BC", "87-12", day="2026-09-01", round="3")
    (last,) = draw([won, match(2, "RBC Ciney B", "BC Malonne B", round="4")])
    assert last.away.before.match == won
    assert last.away.before.winner == "BC Malonne A"


def test_two_teams_of_a_club_in_the_same_round():
    ties = [match(n, f"BC Malonne {'ABC'[n]}", f"RBC {n}", "60-50", round="1") for n in range(3)]
    assert len(draw(ties)) == 3


def test_round_that_is_still_to_be_drawn():
    ties = draw([match(n, f"Home {n}", f"Away {n}", "60-50") for n in range(4)])
    assert len(ties) == 4


@pytest.mark.parametrize(
    ("series", "expected"),
    [
        ("Coupe Dames Namur", True),
        ("Coupe AWBB Hommes - Phase finale", True),
        ("Coupe AWBB Hommes - Poule L", False),
        ("Provincial 1 Dames", False),
    ],
)
def test_has_tree(series, expected):
    assert has_tree(Match("NA202001", series, "A", "B")) is expected


def test_reads_a_cup_only_when_needed(cup):
    ours = [match for match in cup.matches if "BC Fernelmont A" in (match.home, match.away)]
    assert not is_outdated(cup, ours, date(2026, 12, 23))

    # The date of our match changed, a match of the others was played, a week went by.
    assert is_outdated(cup, [replace(ours[-1], time="20:00")], date(2026, 12, 23))
    assert is_outdated(replace(cup, read="2027-01-15"), ours, date(2027, 1, 16))
    assert is_outdated(cup, ours, date(2026, 12, 29))

    played = [replace(match, score="60-50") for match in cup.matches]
    assert not is_outdated(replace(cup, matches=played), [], date(2027, 6, 1))


def test_saves_and_loads(cup, tmp_path):
    path = tmp_path / "cups" / "na202.json"
    cup.matches.append(match(63, "", "", day="2027-04-05"))  # a final before the draw
    cups.save(path, cup)
    assert cups.load(path) == cup
    assert len(path.read_text(encoding="utf-8").splitlines()) == len(cup.matches) + 2
