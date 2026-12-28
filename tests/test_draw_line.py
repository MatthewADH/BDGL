"""Behavior tests for Surface.draw_line(). No display or Windows backend required."""

from typing import NamedTuple

import pytest

from bdgl.graphics import Surface


class Point(NamedTuple):
    x: int
    y: int


def raised(surface: Surface) -> set[tuple[int, int]]:
    """Report coordinates so failures identify missing and extra pixels."""
    return {
        (x, y)
        for y in range(surface.height)
        for x in range(surface.width)
        if surface[x, y]
    }


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ((2, 1), (2, 1), {(2, 1)}),
        ((0, 1), (4, 1), {(0, 1), (1, 1), (2, 1), (3, 1), (4, 1)}),
        ((3, 0), (3, 4), {(3, 0), (3, 1), (3, 2), (3, 3), (3, 4)}),
        ((0, 0), (4, 4), {(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)}),
        ((0, 4), (4, 0), {(0, 4), (1, 3), (2, 2), (3, 1), (4, 0)}),
        ((0, 0), (3, 1), {(0, 0), (1, 0), (2, 1), (3, 1)}),
        ((0, 0), (1, 3), {(0, 0), (0, 1), (1, 2), (1, 3)}),
        ((0, 0), (4, 2), {(0, 0), (1, 1), (2, 1), (3, 2), (4, 2)}),
        ((0, 2), (4, 0), {(0, 2), (1, 2), (2, 1), (3, 1), (4, 0)}),
        ((0, 0), (2, 4), {(0, 0), (1, 1), (1, 2), (2, 3), (2, 4)}),
        ((2, 0), (0, 4), {(2, 0), (2, 1), (1, 2), (1, 3), (0, 4)}),
    ],
    ids=[
        "single-pixel",
        "horizontal",
        "vertical",
        "diagonal",
        "reverse-diagonal",
        "shallow",
        "steep",
        "tie-down-rising-y",
        "tie-down-falling-y",
        "tie-right-rising-x",
        "tie-right-falling-x",
    ],
)
def test_line_pixels_in_both_directions(start, end, expected):
    for first, last in ((start, end), (end, start)):
        surface = Surface(5, 5)
        surface.draw_line(first, last)
        assert raised(surface) == expected, (first, last)


def test_named_tuples_and_keyword_arguments():
    surface = Surface(3, 1)
    surface.draw_line(start=Point(0, 0), end=Point(2, 0), value=True)
    assert raised(surface) == {(0, 0), (1, 0), (2, 0)}


@pytest.mark.parametrize("value", [True, 1, False, 0])
def test_only_line_pixels_are_overwritten(value):
    surface = Surface(4, 3, fill=not value)
    surface.draw_line((0, 0), (3, 2), value)
    line = {(0, 0), (1, 1), (2, 1), (3, 2)}
    all_pixels = {(x, y) for y in range(3) for x in range(4)}
    assert raised(surface) == (line if value else all_pixels - line)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ((-1, 0), (3, 1), {(0, 0), (1, 1), (2, 1), (3, 1)}),
        ((0, -1), (1, 3), {(0, 0), (1, 1), (1, 2), (1, 3)}),
        ((0, 0), (4, 1), {(0, 0), (1, 0), (2, 1), (3, 1)}),
        ((0, 0), (1, 4), {(0, 0), (0, 1), (1, 2), (1, 3)}),
        ((-2, 2), (6, 2), {(0, 2), (1, 2), (2, 2), (3, 2)}),
        ((2, -2), (2, 6), {(2, 0), (2, 1), (2, 2), (2, 3)}),
        ((-2, -2), (5, 5), {(0, 0), (1, 1), (2, 2), (3, 3)}),
        ((-3, 3), (3, -3), {(0, 0)}),
        ((-2, 1), (-1, 3), set()),
        ((4, 0), (5, 3), set()),
        ((0, -1), (3, -1), set()),
        ((0, 4), (3, 4), set()),
        ((-1, -1), (-1, -1), set()),
        ((-2, 0), (0, -2), set()),
    ],
    ids=[
        "left",
        "top",
        "right",
        "bottom",
        "across-width",
        "across-height",
        "opposite-corners",
        "one-corner",
        "outside-left",
        "outside-right",
        "outside-top",
        "outside-bottom",
        "outside-point",
        "misses-corner",
    ],
)
def test_clipping_in_both_directions(start, end, expected):
    for first, last in ((start, end), (end, start)):
        surface = Surface(4, 4)
        surface.draw_line(first, last)
        assert raised(surface) == expected, (first, last)


@pytest.mark.parametrize(
    ("start", "end"),
    [((0, 0), (12, 5)), ((12, 1), (0, 7)), ((3, 8), (7, 0)), ((9, 8), (5, 0))],
)
@pytest.mark.parametrize("value", [True, False], ids=["raise", "lower"])
def test_moving_viewport_matches_crop_of_full_line(start, end, value):
    """Move a four-cell viewport by one pixel at a time in both axes."""
    world = Surface(13, 9, fill=not value)
    world.draw_line(start, end, value)
    for left in range(6):
        for top in range(6):
            frame = Surface(8, 4, fill=not value)
            local_start = (start[0] - left, start[1] - top)
            local_end = (end[0] - left, end[1] - top)
            frame.draw_line(local_start, local_end, value)
            expected = {
                (x, y)
                for y in range(frame.height)
                for x in range(frame.width)
                if world[left + x, top + y]
            }
            assert raised(frame) == expected, f"Viewport origin: {(left, top)}"


def test_one_pixel_surface():
    surface = Surface(1, 1)
    surface.draw_line((-2, 2), (2, -2))
    assert surface[0, 0] is True
    surface.draw_line((0, 0), (0, 0), False)
    assert surface[0, 0] is False


@pytest.mark.parametrize(
    "bad", [None, [1, 2], (), (1,), (1, 2, 3), (True, 0), (0, 1.0)]
)
@pytest.mark.parametrize("which", ["start", "end"])
def test_invalid_endpoint_does_not_change_surface(bad, which):
    surface = Surface(4, 4)
    surface[1, 3] = True
    start = bad if which == "start" else (0, 0)
    end = bad if which == "end" else (3, 3)
    with pytest.raises(TypeError):
        surface.draw_line(start, end)
    assert raised(surface) == {(1, 3)}


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (None, TypeError),
        (1.0, TypeError),
        ("0", TypeError),
        (-1, ValueError),
        (2, ValueError),
    ],
)
@pytest.mark.parametrize("start", [(0, 0), (-5, -5)], ids=["visible", "offscreen"])
def test_invalid_value_is_rejected_even_when_clipped(value, error, start):
    surface = Surface(4, 4)
    surface[1, 3] = True
    end = (3, 3) if start == (0, 0) else (-1, -1)
    with pytest.raises(error):
        surface.draw_line(start, end, value)
    assert raised(surface) == {(1, 3)}


def test_clipped_line_rounds_exact_midpoint_down_in_both_directions():
    forward = Surface(23, 4)
    reverse = Surface(23, 4)

    forward.draw_line((0, -7), (22, 8))
    reverse.draw_line((22, 8), (0, -7))

    assert forward[11, 1] is True
    assert forward[11, 0] is False
    assert raised(forward) == raised(reverse)
