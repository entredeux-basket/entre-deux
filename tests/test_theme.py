# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

import pytest

from entredeux.theme import read_palette, stylesheet


@pytest.mark.parametrize(
    "source",
    [
        "https://coolors.co/8da7be-554640",
        "https://coolors.co/palette/8da7be-554640",
        "#8DA7BE, #554640",
        "8da7be 554640",
    ],
)
def test_reads_a_palette(source):
    assert read_palette(source) == ["#8da7be", "#554640"]


def test_refuses_an_address_without_colours():
    with pytest.raises(ValueError, match="coolors"):
        read_palette("https://coolors.co/generate")


def test_gives_each_colour_a_place():
    colours = {"wall": 1, "light": 3, "ball": "e08a3c"}
    css = stylesheet({"palette": "8da7be 554640", "colours": colours})
    assert "--wall: #8da7be;" in css
    assert "--light: #8da7be;" in css  # the third of two colours is the first one again
    assert "--ball: #e08a3c;" in css


def test_gradient():
    theme = {"palette": "8da7be", "colours": {}}
    assert "--gradient: 1;" in stylesheet(theme)
    assert "--gradient: 0;" in stylesheet({**theme, "gradient": False})
