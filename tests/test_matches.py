# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

from dataclasses import replace
from datetime import timedelta

import pytest
from conftest import NOW

from entredeux.matches import Match, SuspiciousRead, load, merge, save


def pick(matches, number):
    return next(match for match in matches if match.number == number)


def test_a_match_given_without_being_played(rows):
    match = Match.from_row({**rows[0], "date": "-", "time": "-", "score": "20 - 0"})
    assert (match.date, match.time, match.score) == ("", "", "20-0")


def test_scores_and_statuses(matches):
    assert pick(matches, "NA121037").score == "57-56"
    assert pick(matches, "NA121073").score == ""
    assert pick(matches, "NA146035").status == "arrêté"
    assert pick(matches, "NA125029").status == "forfait"
    assert pick(matches, "LG302144").score == "", "0-0 means that nobody entered the score"


def test_nothing_changes_when_the_page_did_not(matches):
    assert merge(matches, matches, NOW + timedelta(hours=6)) == matches


def test_a_moved_match_keeps_its_identity(matches):
    old = pick(matches, "NA121073")
    moved = replace(old, date="2027-01-10", time="15:00")
    later = NOW + timedelta(days=1)
    new = pick(merge(matches, [moved if m == old else m for m in matches], later), "NA121073")

    assert new.key == old.key
    assert new.revision == 1
    assert new.moved_from == "2027-01-08 19:00"
    assert new.changed > old.changed


def test_a_score_is_not_a_move(matches):
    played = [replace(m, score="70-61") if m.number == "NA121073" else m for m in matches]
    new = pick(merge(matches, played, NOW), "NA121073")
    assert (new.revision, new.moved_from) == (1, "")


def test_a_first_schedule_is_not_a_move():
    planned = Match("NA1", "P1", "A", "B", date="2027-01-08")
    new = merge([planned], [replace(planned, time="19:00")], NOW)[0]
    assert (new.revision, new.moved_from) == (1, "")


def test_numbers_are_reused_every_season():
    first = Match("NA121073", "P1", "A", "B", date="2027-01-08")
    second = Match("NA121073", "P1", "A", "C", date="2027-09-10")
    assert (first.key, second.key) == ("NA121073-2026", "NA121073-2027")
    assert merge([first], [second], NOW)[0].moved_from == ""


def test_refuses_a_page_that_lost_its_matches(matches):
    with pytest.raises(SuspiciousRead):
        merge(matches, matches[:5], NOW)


def test_keeps_last_season_until_the_next_one_is_out(matches):
    summer = NOW.replace(year=2027, month=7)
    assert merge(matches, [], summer) == matches


def test_saves_one_match_per_line(matches, tmp_path):
    path = tmp_path / "club.json"
    save(path, matches)
    assert len(path.read_text(encoding="utf-8").splitlines()) == len(matches) + 2
    assert load(path) == matches
