# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

from entredeux import sheets
from entredeux.matches import Match
from entredeux.sheets import Sheet, Sheets

KIT = ["maillot rouge et noir et short noir", "(Jeu de réserve : maillot bleu et short bleu)"]


def match(home, away, number="NA121001", venue="Hall Sportif Communal"):
    return Match(number, "Provincial 1 Dames", home, away, venue=venue)


def test_opens_a_match_only_for_something_new():
    known = Sheets(2026)
    first = match("BC Boninne C", "BC Malonne A (+8)")
    assert known.is_missing(first)
    known.add(first, Sheet({"BC Boninne C": KIT}, "Rue Haute, 1 , 5000 Namur"))

    assert not known.is_missing(first)
    assert not known.is_missing(match("BC Boninne C", "Vainqueur NA202057"))
    assert known.is_missing(match("BC Malonne A", "BC Boninne C"))  # another club, another hall
    assert known.is_missing(match("BC Boninne C", "RBC Ciney C"))
    assert known.is_missing(match("BC Boninne C", "BC Malonne A", number="NA125001"))
    assert not known.is_missing(match("RBC Ciney C", "BC Boninne C", venue=""))
    assert known.address(first) == "Rue Haute, 1, 5000 Namur"


def test_shirts():
    known = Sheets(2026)
    known.add(match("BC Boninne C", "BC Malonne A"), Sheet({"BC Boninne C": KIT}, ""))
    assert known.shirts("NA121") == {
        "BC Boninne C": [
            {"shirt": "rouge et noir", "shorts": "noir"},
            {"shirt": "bleu", "shorts": "bleu"},
        ]
    }
    wordy = "(Jeu de réserve : maillot r2 hommes - noir (à domicile) et short noir (à domicile))"
    known.kits["NA121"]["BC Boninne C"] = ["", wordy]
    assert known.shirts("NA121")["BC Boninne C"] == [{"shirt": "noir", "shorts": "noir"}]


def test_a_new_season_forgets_the_shirts(tmp_path):
    known = Sheets(2026)
    known.add(match("BC Boninne C", "BC Malonne A"), Sheet({"BC Boninne C": KIT}, "Rue Haute"))
    path = tmp_path / "sheets.json"
    sheets.save(path, known)
    loaded = sheets.load(path)
    assert loaded == known
    assert f'"BC Boninne C": ["{KIT[0]}", "{KIT[1]}"]' in path.read_text(encoding="utf-8")

    loaded.start(2027)
    assert loaded.kits == {}
    assert loaded.addresses == known.addresses
