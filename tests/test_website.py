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


def test_build(matches, tmp_path):
    club = Club(1477, "BC Fernelmont", "namur", matches)
    target = tmp_path / "dist"
    build(target, [club], {"namur": ["BC Fernelmont", "RBC Ciney"]}, [EVENT], "me/repo", NOW)

    index = json.loads((target / "index.json").read_text(encoding="utf-8"))
    assert index["followed"] == {"BC Fernelmont": "bc-fernelmont"}
    assert index["provinces"][-1] == {"name": "Namur", "clubs": ["BC Fernelmont", "RBC Ciney"]}
    assert (target / "index.html").exists()

    teams = json.loads((target / "bc-fernelmont/matches.json").read_text(encoding="utf-8"))["teams"]
    women = teams[0]
    assert (women["slug"], women["series"]) == ("dames-a", "Provincial 1 Dames")

    calendar = (target / "bc-fernelmont/dames-a.ics").read_text(encoding="utf-8")
    assert calendar.count("BEGIN:VEVENT") == len(women["matches"]) + 1
    assert "Coupe 3x3 de Namur" in calendar
    assert "3x3" not in (target / "bc-fernelmont/u10-b.ics").read_text(encoding="utf-8")
