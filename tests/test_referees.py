# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

from pathlib import Path

import pytest

from entredeux.referees import from_rows, full_name, read_pdf


@pytest.mark.parametrize(
    ("cell", "name"),
    [
        ("VAN LOO Anne", "Anne Van Loo"),
        ("PETIT Jean Marc ( JM )", "Jean Marc Petit"),
        ("N'DIAYE Awa", "Awa N'Diaye"),
        ("<club>", ""),
        ("Forfait A", ""),
        ("Remis", ""),
        ("---", ""),
        ("", ""),
    ],
)
def test_full_name(cell, name):
    assert full_name(cell) == name


def test_reads_every_page_of_a_file():
    """The file has invented names, on the same kind of spreadsheet as the one of the AWBB."""
    content = (Path(__file__).parent / "designations.pdf").read_bytes()
    found = from_rows(read_pdf(content))
    assert found["AW100001"] == ["Anne Van Loo", "Jean Marc Petit"]
    assert found["AW100060"] == ["Jean Marc Petit"]
    assert "AW100004" not in found  # postponed
