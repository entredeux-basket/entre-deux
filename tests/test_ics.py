# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

from dataclasses import replace

from entredeux.ics import calendar, full_venue, match_event, title
from entredeux.matches import Match
from entredeux.teams import Fixture

MATCH = Match(
    "NA121073", "Provincial 1 Dames", "BC Fernelmont A", "RBC Ciney C",
    round="13", date="2027-01-08", time="19:00", venue="Hall Sportif de Fernelmont",
    changed="2026-12-22T21:17:00Z",
)  # fmt: skip


def fixture(kind="championnat", certain=True, **changes):
    return Fixture(replace(MATCH, **changes), kind, at_home=True, certain=certain)


def test_event():
    event = match_event(
        fixture(), "https://example.org", "Hall Sportif de Fernelmont, 5380 Noville"
    )
    assert "UID:NA121073-2026@entre-deux" in event
    assert "DTSTART:20270108T180000Z" in event, "seven o'clock in Belgium, in winter"
    assert "DTEND:20270108T194500Z" in event
    assert "SUMMARY:BC Fernelmont A – RBC Ciney C" in event
    assert "LOCATION:Hall Sportif de Fernelmont\\, 5380 Noville" in event


def test_summer_time():
    assert "DTSTART:20270417T170000Z" in match_event(fixture(date="2027-04-17"), "", "")


def test_match_without_a_time_takes_the_whole_day():
    event = match_event(fixture(time=""), "", "")
    assert "DTSTART;VALUE=DATE:20270108" in event
    assert "DTEND;VALUE=DATE:20270109" in event


def test_titles():
    assert title(fixture(score="57-56")) == "BC Fernelmont A 57–56 RBC Ciney C"
    assert title(fixture("coupe")) == "Coupe : BC Fernelmont A – RBC Ciney C"
    assert title(fixture("amical", certain=False)).startswith("Amical à vérifier : ")
    assert title(fixture(status="remis")) == "Remis : BC Fernelmont A – RBC Ciney C"
    assert title(fixture(status="forfait", score="20-0")).endswith(" (forfait)")


def test_a_moved_match_says_so():
    event = match_event(fixture(moved_from="2027-01-15 21:00", revision=2), "", "")
    assert "SEQUENCE:2" in event
    assert "prévu d'abord le vendredi 15 janvier à 21:00" in "".join(event)


def test_a_cup_match_without_a_real_date_takes_the_week():
    waiting = fixture("coupe", series="Coupe Dames", date="2027-02-08", time="18:00")
    event = match_event(waiting, "", "")
    assert "DTSTART;VALUE=DATE:20270208" in event
    assert "DTEND;VALUE=DATE:20270215" in event
    assert title(waiting).endswith(" (date à fixer)")

    planned = match_event(fixture("coupe", series="Coupe Dames", date="2027-02-12"), "", "")
    assert "DTSTART;VALUE=DATE:20270212" not in planned


def test_file_format():
    event = match_event(fixture(), "https://example.org/" + "é" * 80, "Hall; de, Fernelmont")
    text = calendar("BC Fernelmont Dames A", [event])
    assert "LOCATION:Hall\\; de\\, Fernelmont\r\n" in text
    assert text.endswith("END:VCALENDAR\r\n")
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n"))
    assert "é" * 80 in text.replace("\r\n ", "")


def test_venues():
    assert full_venue("CS de la Hulle") == "Centre sportif de la Hulle"
    assert full_venue("Hall Octave Henry") == "Hall Octave Henry"
