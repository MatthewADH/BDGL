"""Public behavior of Surface.draw_rectangle(), independent of any display."""

from typing import NamedTuple

import pytest

from bdgl.graphics import Surface


class Point(NamedTuple):
    x: int
    y: int


def raised(surface: Surface) -> set[tuple[int, int]]:
    """Show missing and extra coordinates in pytest failures."""
    return {
        (x, y)
        for y in range(surface.height)
        for x in range(surface.width)
        if surface[x, y]
    }


def patterned_surface() -> Surface:
    """Use mixed starting states so an unintended fill or clear is detectable."""
    surface = Surface(5, 4)
    for point in ((0, 0), (1, 1), (2, 1), (4, 3)):
        surface[point] = True
    return surface


def test_defaults_raise_only_the_one_pixel_border():
    surface = Surface(6, 5)
    surface[0, 0] = True
    surface[2, 2] = True
    result = surface.draw_rectangle((1, 1), 4, 3)
    assert result is None
    # The interior pixels (2, 2) and (3, 2) retain different initial values.
    assert raised(surface) == {
        (0, 0),
        (1, 1),
        (2, 1),
        (3, 1),
        (4, 1),
        (1, 2),
        (2, 2),
        (4, 2),
        (1, 3),
        (2, 3),
        (3, 3),
        (4, 3),
    }


def test_lowered_outline_preserves_mixed_interior():
    surface = Surface(6, 5, fill=True)
    surface[3, 2] = False
    surface.draw_rectangle((1, 1), 4, 3, False)
    assert surface[2, 2] is True
    assert surface[3, 2] is False
    assert surface[0, 0] is True
    assert surface[5, 4] is True
    assert raised(surface) == {(2, 2)} | {
        (x, y) for x in range(6) for y in range(5) if x in (0, 5) or y in (0, 4)
    }


@pytest.mark.parametrize("value", [True, False, 1, 0])
@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
def test_pixel_value_and_filled_are_independent(value, filled):
    surface = Surface(6, 5, fill=not value)
    surface.draw_rectangle((1, 1), 4, 3, value, filled=filled)
    expected = {(x, y) for x in range(1, 5) for y in range(1, 4)}
    if not filled:
        expected -= {(2, 2), (3, 2)}
    changed = {
        (x, y) for y in range(5) for x in range(6) if surface[x, y] is bool(value)
    }
    assert changed == expected


def test_named_tuple_and_keyword_arguments():
    surface = Surface(5, 4)
    surface.draw_rectangle(
        top_left=Point(1, 0), width=3, height=4, value=1, filled=True
    )
    assert raised(surface) == {(x, y) for x in (1, 2, 3) for y in range(4)}


def test_filled_is_keyword_only():
    surface = patterned_surface()
    before = raised(surface)
    with pytest.raises(TypeError):
        surface.draw_rectangle((0, 0), 4, 3, False, True)
    assert raised(surface) == before


@pytest.mark.parametrize("width,height", [(1, 1), (1, 4), (5, 1), (2, 4), (5, 2)])
@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
def test_narrow_rectangles_have_no_interior(width, height, filled):
    surface = Surface(7, 6)
    surface.draw_rectangle((1, 1), width, height, filled=filled)
    assert raised(surface) == {
        (x, y) for x in range(1, width + 1) for y in range(1, height + 1)
    }


def test_smallest_outline_with_an_interior():
    surface = Surface(3, 3)
    surface.draw_rectangle((0, 0), 3, 3)
    assert raised(surface) == {(x, y) for x in range(3) for y in range(3)} - {(1, 1)}


@pytest.mark.parametrize("width,height", [(0, 0), (0, 3), (4, 0)])
@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
def test_empty_rectangle_is_a_no_op(width, height, filled):
    surface = patterned_surface()
    before = raised(surface)
    assert surface.draw_rectangle((0, 0), width, height, filled=filled) is None
    assert raised(surface) == before


@pytest.mark.parametrize(
    ("corner", "width", "height", "expected"),
    [
        pytest.param(
            (-1, 0),
            4,
            3,
            {(0, 0), (1, 0), (2, 0), (2, 1), (0, 2), (1, 2), (2, 2)},
            id="left",
        ),
        pytest.param(
            (1, 0),
            4,
            3,
            {(1, 0), (2, 0), (3, 0), (1, 1), (1, 2), (2, 2), (3, 2)},
            id="right",
        ),
        pytest.param(
            (0, -1),
            3,
            4,
            {(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)},
            id="top",
        ),
        pytest.param(
            (0, 1),
            3,
            4,
            {(0, 1), (1, 1), (2, 1), (0, 2), (2, 2), (0, 3), (2, 3)},
            id="bottom",
        ),
        pytest.param(
            (-2, -2), 5, 5, {(2, 0), (2, 1), (2, 2), (0, 2), (1, 2)}, id="two-edges"
        ),
        pytest.param((-2, -2), 3, 3, {(0, 0)}, id="only-one-corner"),
        pytest.param((-1, -1), 6, 6, set(), id="all-edges-invisible"),
    ],
)
@pytest.mark.parametrize("value", [True, False], ids=["raise", "lower"])
def test_clipping_never_creates_an_outline_at_a_surface_edge(
    corner, width, height, expected, value
):
    surface = Surface(4, 4, fill=not value)
    before = raised(surface)
    surface.draw_rectangle(corner, width, height, value, filled=False)
    assert raised(surface) == before ^ expected


@pytest.mark.parametrize("value", [True, False], ids=["raise", "lower"])
@pytest.mark.parametrize(
    ("corner", "width", "height", "expected"),
    [
        pytest.param(
            (-2, -1), 5, 3, {(x, y) for x in range(3) for y in (0, 1)}, id="top-left"
        ),
        pytest.param((2, 2), 6, 3, {(2, 2), (3, 2), (2, 3), (3, 3)}, id="bottom-right"),
        pytest.param(
            (-1, -1),
            6,
            6,
            {(x, y) for x in range(4) for y in range(4)},
            id="covers-surface",
        ),
        pytest.param((3, 3), 2, 2, {(3, 3)}, id="one-visible-pixel"),
    ],
)
def test_solid_rectangle_changes_only_visible_pixels(
    corner, width, height, expected, value
):
    surface = Surface(4, 4, fill=not value)
    before = raised(surface)
    surface.draw_rectangle(corner, width, height, value, filled=True)
    assert raised(surface) == before ^ expected


@pytest.mark.parametrize("corner", [(-3, 0), (5, 0), (1, -3), (1, 4)])
@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
def test_rectangle_just_outside_each_edge_is_a_no_op(corner, filled):
    surface = patterned_surface()
    before = raised(surface)
    surface.draw_rectangle(corner, 3, 3, filled=filled)
    assert raised(surface) == before


@pytest.mark.parametrize("bad", [0, 1, "False", None, 0.0, 1.0, [], 2])
@pytest.mark.parametrize(
    ("corner", "width", "height"),
    [((0, 0), 4, 3), ((-8, -8), 4, 3), ((0, 0), 0, 3)],
    ids=["visible", "offscreen", "empty"],
)
def test_filled_requires_a_builtin_bool(bad, corner, width, height):
    surface = patterned_surface()
    before = raised(surface)
    with pytest.raises(TypeError):
        surface.draw_rectangle(corner, width, height, filled=bad)
    assert raised(surface) == before


@pytest.mark.parametrize(
    "bad",
    [None, [1, 2], (), (1,), (1, 2, 3), (False, 0), (0, True), (0.0, 1), (1, "2")],
)
def test_invalid_corner_changes_nothing(bad):
    surface = patterned_surface()
    before = raised(surface)
    with pytest.raises(TypeError):
        surface.draw_rectangle(bad, 3, 3)
    assert raised(surface) == before


@pytest.mark.parametrize("bad", [True, False, 1.0, "3", None])
@pytest.mark.parametrize("dimension", ["width", "height"])
def test_dimensions_require_builtin_integers(dimension, bad):
    surface = patterned_surface()
    before = raised(surface)
    size = {"width": 3, "height": 3}
    size[dimension] = bad
    with pytest.raises(TypeError):
        surface.draw_rectangle((0, 0), **size)
    assert raised(surface) == before


@pytest.mark.parametrize("width,height", [(-1, 3), (3, -1), (-1, 0), (0, -1)])
@pytest.mark.parametrize("corner", [(0, 0), (-9, -9)], ids=["visible", "offscreen"])
def test_negative_dimension_is_rejected_even_if_other_dimension_is_zero(
    corner, width, height
):
    surface = patterned_surface()
    before = raised(surface)
    with pytest.raises(ValueError):
        surface.draw_rectangle(corner, width, height)
    assert raised(surface) == before


@pytest.mark.parametrize(
    ("bad", "error"),
    [
        (None, TypeError),
        ("0", TypeError),
        (1.0, TypeError),
        (-1, ValueError),
        (2, ValueError),
    ],
)
@pytest.mark.parametrize(
    ("corner", "width", "height"),
    [((0, 0), 4, 3), ((-8, -8), 4, 3), ((0, 0), 4, 0)],
    ids=["visible", "offscreen", "empty"],
)
def test_invalid_pixel_value_changes_nothing(bad, error, corner, width, height):
    surface = patterned_surface()
    before = raised(surface)
    with pytest.raises(error):
        surface.draw_rectangle(corner, width, height, bad)
    assert raised(surface) == before


def test_outline_surrounding_surface_keeps_one_coincident_edge():
    surface = Surface(4, 4)
    surface.draw_rectangle((0, -1), 5, 6)
    assert raised(surface) == {(0, 0), (0, 1), (0, 2), (0, 3)}
