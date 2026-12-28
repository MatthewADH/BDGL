"""Tests for decoding Unicode braille into surface pixels."""

import pytest

from bdgl.graphics import Surface, decode_cell, encode_cell
from bdgl.graphics.braille import _decode_cell_into


@pytest.mark.parametrize(
    ("character", "x", "y"),
    [
        pytest.param("\u2801", 0, 0, id="dot-1"),
        pytest.param("\u2802", 0, 1, id="dot-2"),
        pytest.param("\u2804", 0, 2, id="dot-3"),
        pytest.param("\u2808", 1, 0, id="dot-4"),
        pytest.param("\u2810", 1, 1, id="dot-5"),
        pytest.param("\u2820", 1, 2, id="dot-6"),
        pytest.param("\u2840", 0, 3, id="dot-7"),
        pytest.param("\u2880", 1, 3, id="dot-8"),
    ],
)
def test_decode_single_dot(character: str, x: int, y: int) -> None:
    surface = decode_cell(character)

    assert isinstance(surface, Surface)
    assert (surface.width, surface.height) == (2, 4)

    for row in range(4):
        for column in range(2):
            expected = (column, row) == (x, y)
            assert surface[column, row] is expected, (
                f"Unexpected pixel at ({column}, {row})"
            )


@pytest.mark.parametrize(
    "code_point",
    range(0x2800, 0x2900),
    ids=lambda code_point: f"U+{code_point:04X}",
)
def test_all_braille_patterns_round_trip(code_point: int) -> None:
    character = chr(code_point)

    assert encode_cell(decode_cell(character)) == character


def test_decoded_surfaces_are_independent() -> None:
    first = decode_cell("\u2801")
    second = decode_cell("\u2801")

    assert first is not second
    first[0, 0] = False

    assert second[0, 0] is True


def test_decode_into_overwrites_only_the_selected_region() -> None:
    surface = Surface(5, 6, fill=True)

    _decode_cell_into("\u2881", surface, 1, 1)  # Dots 1 and 8

    for y in range(surface.height):
        for x in range(surface.width):
            inside = 1 <= x < 3 and 1 <= y < 5
            expected = not inside or (x, y) in ((1, 1), (2, 4))
            assert surface[x, y] is expected, f"Unexpected pixel at ({x}, {y})"


@pytest.mark.parametrize(
    "character",
    ["", " ", "A", "\n", "\u27ff", "\u2900", "\u2800\u2801"],
)
def test_decode_cell_rejects_invalid_strings(character: str) -> None:
    with pytest.raises(ValueError):
        decode_cell(character)


@pytest.mark.parametrize("value", [None, True, 0x2801, 1.0, b"0"])
def test_decode_cell_rejects_non_strings(value: object) -> None:
    with pytest.raises(TypeError):
        decode_cell(value)
