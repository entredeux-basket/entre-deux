# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Write calendars that Google, Apple and Outlook can subscribe to (RFC 5545)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from .teams import Fixture, is_provisional, slug

BRUSSELS = ZoneInfo("Europe/Brussels")
MATCH_LENGTH = timedelta(minutes=105)

DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MONTHS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]  # fmt: skip

# Venues are abbreviated on the website, which map apps do not always understand.
ABBREVIATIONS = {
    "CS ": "Centre sportif ",
    "HO ": "Hall omnisports ",
    "HS ": "Hall sportif ",
    "AR ": "Athénée royal ",
}


def calendar(name: str, events: list[list[str]]) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//entre-deux//FR",
        "METHOD:PUBLISH",
        f"NAME:{_escape(name)}",
        f"X-WR-CALNAME:{_escape(name)}",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
        *(line for event in events for line in event),
        "END:VCALENDAR",
    ]
    return "".join(f"{_fold(line)}\r\n" for line in lines)


def match_event(fixture: Fixture, source: str, place: str) -> list[str]:
    match = fixture.match
    details = [match.series, f"Match {match.number}"]
    if fixture.kind == "coupe" and match.round:
        details[0] += f", tour {match.round}"
    if match.moved_from:
        details.append(f"Déplacé, prévu d'abord {spell_out(match.moved_from)}")
    if waiting := is_provisional(match):
        details.append(
            "Pas encore fixé. En attendant, l'AWBB indique "
            f"{spell_out(f'{match.date} {match.time}'.strip())}."
        )
    if not fixture.certain:
        details.append("L'AWBB ne précise pas quelle équipe du club joue ce match.")
    description = "\n".join([*details, source])

    return [
        "BEGIN:VEVENT",
        # The number stays the same when a match moves, so calendars update it in place.
        f"UID:{match.key}@entre-deux",
        f"SEQUENCE:{match.revision}",
        f"DTSTAMP:{_compact(match.changed)}",
        f"LAST-MODIFIED:{_compact(match.changed)}",
        *(_week(match.date) if waiting else _when(match.date, match.time)),
        f"SUMMARY:{_escape(title(fixture))}",
        f"LOCATION:{_escape(place)}",
        f"DESCRIPTION:{_escape(description)}",
        "END:VEVENT",
    ]


def day_event(day: date, name: str, note: str, source: str) -> list[str]:
    """A date without a schedule, such as a 3x3 tournament."""
    return [
        "BEGIN:VEVENT",
        f"UID:{slug(name)}-{day.year}@entre-deux",
        f"DTSTAMP:{day.year}0101T000000Z",
        *_when(day.isoformat(), ""),
        f"SUMMARY:{_escape(name)}",
        f"DESCRIPTION:{_escape(note)}\\n{_escape(source)}",
        "TRANSP:TRANSPARENT",
        "END:VEVENT",
    ]


def title(fixture: Fixture) -> str:
    match = fixture.match
    if match.status in ("remis", "non joué"):
        return f"{match.status.capitalize()} : {match.home} – {match.away}"

    kind = "" if fixture.kind == "championnat" else fixture.kind.capitalize()
    if kind and not fixture.certain:
        kind += " à vérifier"
    text = f"{match.home} {match.score.replace('-', '–') or '–'} {match.away}"
    if match.status:
        text += f" ({match.status})"
    elif is_provisional(match):
        text += " (date à fixer)"
    return f"{kind} : {text}" if kind else text


def full_venue(venue: str) -> str:
    for short, full in ABBREVIATIONS.items():
        if venue.startswith(short):
            return full + venue.removeprefix(short)
    return venue


def spell_out(moment: str) -> str:
    """Turn "2027-01-08 19:00" into "le vendredi 8 janvier à 19:00"."""
    day, _, time = moment.partition(" ")
    if not day:
        return "à une date inconnue"
    parsed = date.fromisoformat(day)
    text = f"le {DAYS[parsed.weekday()]} {parsed.day} {MONTHS[parsed.month - 1]}"
    return f"{text} à {time}" if time else text


def _week(monday: str) -> list[str]:
    return [*_days(monday, 7), "TRANSP:TRANSPARENT"]


def _days(day: str, count: int) -> list[str]:
    first = date.fromisoformat(day)
    return [
        f"DTSTART;VALUE=DATE:{first:%Y%m%d}",
        f"DTEND;VALUE=DATE:{first + timedelta(days=count):%Y%m%d}",
    ]


def _when(day: str, time: str) -> list[str]:
    if not time:
        return _days(day, 1)
    start = datetime.fromisoformat(f"{day} {time}").replace(tzinfo=BRUSSELS).astimezone(UTC)
    return [f"DTSTART:{start:%Y%m%dT%H%M%SZ}", f"DTEND:{start + MATCH_LENGTH:%Y%m%dT%H%M%SZ}"]


def _compact(stamp: str) -> str:
    return stamp.replace("-", "").replace(":", "")


def _escape(text: str) -> str:
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\n", "\\n")


def _fold(line: str) -> str:
    """Lines hold 75 bytes at most, and go on after a line break and a space."""
    folded, width = "", 0
    for character in line:
        size = len(character.encode())
        if width + size > 73:
            folded += "\r\n "
            width = 0
        folded += character
        width += size
    return folded
