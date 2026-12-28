"""Tests for encoding surface pixels as Unicode braille."""

import pytest

from bdgl.graphics import Surface, encode_cell


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [
        pytest.param(0, 0, 0x2801, id="dot-1"),
        pytest.param(0, 1, 0x2802, id="dot-2"),
        pytest.param(0, 2, 0x2804, id="dot-3"),
        pytest.param(1, 0, 0x2808, id="dot-4"),
        pytest.param(1, 1, 0x2810, id="dot-5"),
        pytest.param(1, 2, 0x2820, id="dot-6"),
        pytest.param(0, 3, 0x2840, id="dot-7"),
        pytest.param(1, 3, 0x2880, id="dot-8"),
    ],
)
def test_encode_single_dot(x: int, y: int, expected: int) -> None:
    surface = Surface(2, 4)
    surface[x, y] = True

    result = encode_cell(surface)

    assert isinstance(result, str)
    assert len(result) == 1
    assert ord(result) == expected


def test_blank_cell_encodes_as_braille_blank() -> None:
    assert encode_cell(Surface(2, 4)) == "\u2800"


def test_fully_raised_cell_encodes_all_eight_dots() -> None:
    assert encode_cell(Surface(2, 4, fill=True)) == "\u28ff"


def test_encode_cell_ignores_surrounding_pixels() -> None:
    surface = Surface(5, 6, fill=True)

    for y in range(1, 5):
        for x in range(1, 3):
            surface[x, y] = False

    surface[1, 1] = True  # Dot 1
    surface[2, 4] = True  # Dot 8

    assert encode_cell(surface, 1, 1) == "\u2881"


def test_encode_last_cell_of_18_cell_frame() -> None:
    surface = Surface(36, 4)
    surface[35, 3] = True

    assert encode_cell(surface, 34, 0) == "\u2880"


def test_encode_cell_preserves_source_pixels() -> None:
    surface = Surface(5, 6)
    surface[0, 0] = True
    surface[2, 2] = True
    surface[4, 5] = True
    before = surface.copy()

    encode_cell(surface, 1, 1)

    for y in range(surface.height):
        for x in range(surface.width):
            assert surface[x, y] is before[x, y], f"Pixel ({x}, {y}) changed"


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (-1, 0),
        (0, -1),
        (4, 0),  # Origin fits, but the right column does not.
        (0, 3),  # Origin fits, but the bottom row does not.
        (5, 0),
        (0, 6),
    ],
)
def test_encode_cell_rejects_out_of_bounds_region(x: int, y: int) -> None:
    surface = Surface(5, 6)

    with pytest.raises(IndexError):
        encode_cell(surface, x, y)


@pytest.mark.parametrize(("width", "height"), [(1, 4), (2, 3), (1, 1)])
def test_encode_cell_rejects_undersized_surface(
    width: int,
    height: int,
) -> None:
    with pytest.raises(IndexError):
        encode_cell(Surface(width, height))


@pytest.mark.parametrize("value", [True, False, 0.0, 1.0, "0", None])
def test_encode_cell_rejects_invalid_coordinate_types(value: object) -> None:
    surface = Surface(5, 6)

    with pytest.raises(TypeError):
        encode_cell(surface, value, 0)

    with pytest.raises(TypeError):
        encode_cell(surface, 0, value)
