from dataclasses import replace
from datetime import date

import pytest

from entredeux import rankings
from entredeux.rankings import Championship, Row

TODAY = date(2026, 12, 23)
ROW = Row(1, "RBC Éghezée A", 13, 9, 4, 0, 821, 759, 31)
KNOWN = Championship(6148, "NA121", "Provincial 1 Dames", 2026, "2026-12-21", "2027-01-03", [ROW])


@pytest.mark.parametrize(
    ("changes", "today", "outdated"),
    [
        ({}, date(2027, 1, 3), False),  # they are playing today
        ({}, date(2027, 1, 4), True),
        ({"read": "2027-01-04"}, date(2027, 1, 4), False),
        ({"due": ""}, date(2026, 12, 23), False),  # nothing left to play
        ({"due": ""}, date(2026, 12, 28), True),
        ({"due": "", "table": []}, date(2026, 12, 22), True),  # not found yesterday
    ],
)
def test_is_outdated(changes, today, outdated):
    assert rankings.is_outdated(replace(KNOWN, **changes), today) is outdated


def test_first_due(matches):
    women = [match for match in matches if match.number.startswith("NA121")]
    assert rankings.first_due(women, TODAY) == "2027-01-08"
    forgotten = replace(women[0], date="2026-10-03", score="", status="")
    assert rankings.first_due([forgotten], TODAY) == ""


def test_only_ranks_series_with_scores(matches):
    def series(code):
        return [match for match in matches if match.number.startswith(code)]

    assert rankings.is_ranked(series("NA121"))
    assert not rankings.is_ranked(series("NA202"))  # a cup
    assert not rankings.is_ranked(series("NA183"))  # under 10


def test_saves_and_loads(tmp_path):
    path = tmp_path / "rankings/na121.json"
    for championship in (KNOWN, replace(KNOWN, id=0, table=[])):
        rankings.save(path, championship)
        assert rankings.load(path) == championship
