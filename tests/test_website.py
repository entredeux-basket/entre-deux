import json
from datetime import date

from conftest import NOW

from entredeux.website import Club, build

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
    build(target, [club], directory, [cup], [EVENT], THEME, "me/repo", NOW)

    index = json.loads((target / "index.json").read_text(encoding="utf-8"))
    assert index["followed"] == {"BC Fernelmont": "bc-fernelmont"}
    assert index["provinces"][-1] == {"name": "Namur", "clubs": ["BC Fernelmont", "RBC Ciney"]}
    assert (target / "index.html").exists()
    assert "--text: #554640;" in (target / "theme.css").read_text(encoding="utf-8")

    teams = json.loads((target / "bc-fernelmont/matches.json").read_text(encoding="utf-8"))["teams"]
    women = teams[0]
    assert (women["slug"], women["series"]) == ("dames-a", "Provincial 1 Dames")

    quarter = next(match for match in women["matches"] if match["date"] == "2027-01-22")
    assert (quarter["cup"], quarter["round"]) == ("na202", "quart de finale")
    tree = json.loads((target / "coupes/na202.json").read_text(encoding="utf-8"))
    assert tree["rounds"][-1] == "Finale"

    calendar = (target / "bc-fernelmont/dames-a.ics").read_text(encoding="utf-8")
    assert calendar.count("BEGIN:VEVENT") == len(women["matches"]) + 1
    assert "Coupe 3x3 de Namur" in calendar
    assert "3x3" not in (target / "bc-fernelmont/u10-b.ics").read_text(encoding="utf-8")
