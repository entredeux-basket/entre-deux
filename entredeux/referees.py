# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Who referees the matches of the week.

The committees publish these names for a few weeks and then replace them. We do the same: they go
to the website, and never into the history of this repository.
"""

from __future__ import annotations

import io
import re
from itertools import takewhile

import pdfplumber

NUMBER = re.compile(r"[A-Z]{2}\w*\d{3}")


def from_rows(rows: list[dict[str, str]]) -> dict[str, list[str]]:
    """Referees by match number."""
    found = {}
    for row in rows:
        number = next((cell for cell in row.values() if NUMBER.fullmatch(cell)), None)
        names = [full_name(cell) for column, cell in row.items() if column.startswith("Arbitre")]
        if number and any(names):
            found[number] = [name for name in names if name]
    return found


def read_pdf(content: bytes) -> list[dict[str, str]]:
    """The regional appointments are a spreadsheet, printed to a file of a few pages."""
    rows: list[list[str]] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                rows += [[" ".join((cell or "").split()) for cell in row] for row in table]
    # Only the first page has the names of the columns.
    columns = next((row for row in rows if "Arbitre 1" in row), [])
    return [dict(zip(columns, row, strict=False)) for row in rows if row != columns]


def full_name(cell: str) -> str:
    """Turn "VAN LOO Arnaud" into "Arnaud Van Loo", and "<club>" or "Forfait A" into nothing."""
    words = re.sub(r"\(.*?\)", "", cell).split()
    last = list(takewhile(str.isupper, words))
    first = words[len(last) :]
    return " ".join([*first, *(word.title() for word in last)]) if last and first else ""
