"""Tests for the positional Rect form of Surface.draw_rectangle()."""

import pytest

from bdgl.graphics import Rect, Surface


def raised(surface: Surface) -> set[tuple[int, int]]:
    """Show exactly which pixel coordinates differ in a failed assertion."""
    return {
        (x, y)
        for y in range(surface.height)
        for x in range(surface.width)
        if surface[x, y]
    }


@pytest.fixture
def frame() -> Surface:
    """Keep both raised and lowered pixels in the drawing area."""
    surface = Surface(6, 4)
    for point in ((0, 0), (1, 1), (2, 2), (5, 3)):
        surface[point] = True
    return surface


def test_rect_defaults_to_raised_outline(frame):
    result = frame.draw_rectangle(Rect(1, 0, 4, 4))
    assert result is None
    # Preserve (0, 0) and (5, 3) outside, and (2, 2) in the interior.
    assert raised(frame) == {
        (0, 0),
        (5, 3),
        (2, 2),
        (1, 0),
        (2, 0),
        (3, 0),
        (4, 0),
        (1, 1),
        (4, 1),
        (1, 2),
        (4, 2),
        (1, 3),
        (2, 3),
        (3, 3),
        (4, 3),
    }


@pytest.mark.parametrize("value", [False, True, 0, 1])
@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
@pytest.mark.parametrize(
    "bounds",
    [
        pytest.param((1, 0, 4, 4), id="inside"),
        pytest.param((-2, -1, 6, 4), id="clipped"),
        pytest.param((5, 3, 1, 1), id="last-pixel"),
        pytest.param((2, 0, 2, 4), id="one-cell"),
    ],
)
def test_rect_matches_coordinate_form(frame, bounds, value, filled):
    reference = frame.copy()
    region = Rect(*bounds)
    reference.draw_rectangle(
        region.top_left, region.width, region.height, value, filled=filled
    )
    result = frame.draw_rectangle(region, value=value, filled=filled)
    assert result is None
    assert raised(frame) == raised(reference)
    assert (*region.top_left, *region.size) == bounds


def test_clipping_an_outline_does_not_add_a_left_edge():
    surface = Surface(4, 4)
    region = Rect(-1, 0, 4, 3)
    surface.draw_rectangle(region)
    assert raised(surface) == {(0, 0), (1, 0), (2, 0), (2, 1), (0, 2), (1, 2), (2, 2)}
    assert region.top_left == (-1, 0)
    assert region.size == (4, 3)


def test_outline_surrounding_frame_keeps_only_its_visible_left_edge():
    surface = Surface(4, 4)
    surface.draw_rectangle(Rect(0, -1, 5, 6))
    assert raised(surface) == {(0, 0), (0, 1), (0, 2), (0, 3)}


def test_outline_surrounding_frame_has_no_visible_edges(frame):
    before = raised(frame)
    frame.draw_rectangle(Rect(-1, -1, 8, 6))
    assert raised(frame) == before


def test_moving_a_rect_between_calls_uses_its_current_position():
    surface = Surface(6, 4)
    region = Rect(0, 0, 2, 1)
    surface.draw_rectangle(region)
    region.top_left = (4, 3)
    surface.draw_rectangle(region)
    assert raised(surface) == {(0, 0), (1, 0), (4, 3), (5, 3)}


@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
@pytest.mark.parametrize("size", [(0, 3), (4, 0), (0, 0)])
def test_empty_rect_is_valid_and_does_nothing(frame, size, filled):
    before = raised(frame)
    assert frame.draw_rectangle(Rect(1, 0, *size), filled=filled) is None
    assert raised(frame) == before


@pytest.mark.parametrize("filled", [False, True], ids=["outline", "solid"])
def test_fully_offscreen_rect_is_a_no_op(frame, filled):
    before = raised(frame)
    frame.draw_rectangle(Rect(-3, 0, 3, 4), filled=filled)
    assert raised(frame) == before


def test_original_argument_forms_remain_valid():
    surface = Surface(6, 4)
    surface.draw_rectangle((1, 0), 4, 3, True)
    surface.draw_rectangle((1, 0), 4, height=3, value=False)
    assert raised(surface) == set()
    surface.draw_rectangle((1, 0), width=4, height=3, filled=True)
    surface.draw_rectangle(top_left=(1, 0), width=4, height=3, value=False)
    assert raised(surface) == {(2, 1), (3, 1)}


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        pytest.param((False,), {}, id="positional-value"),
        pytest.param((True, False), {}, id="two-booleans"),
        pytest.param((4, 3), {}, id="positional-dimensions"),
        pytest.param((), {"width": 4}, id="width"),
        pytest.param((), {"height": 3}, id="height"),
        pytest.param((), {"top_left": (1, 0)}, id="extra-origin"),
        pytest.param((), {"width": 4, "height": 3}, id="keyword-dimensions"),
        pytest.param((), {"colour": True}, id="unknown-keyword"),
    ],
)
def test_rect_rejects_extra_arguments_without_drawing(frame, args, kwargs):
    before = raised(frame)
    with pytest.raises(TypeError):
        frame.draw_rectangle(Rect(1, 0, 4, 3), *args, **kwargs)
    assert raised(frame) == before


@pytest.mark.parametrize("keyword", ["rect", "region", "top_left"])
def test_rect_is_positional_only(frame, keyword):
    before = raised(frame)
    with pytest.raises(TypeError):
        frame.draw_rectangle(**{keyword: Rect(1, 0, 4, 3)})
    assert raised(frame) == before


@pytest.mark.parametrize(
    "bounds",
    [(1, 0, 4, 3), (1, 0, 0, 3), (-8, 0, 4, 3)],
    ids=["visible", "empty", "offscreen"],
)
@pytest.mark.parametrize(
    ("options", "error"),
    [
        pytest.param({"filled": 0}, TypeError, id="zero-is-not-bool"),
        pytest.param({"filled": 1}, TypeError, id="one-is-not-bool"),
        pytest.param({"filled": "False"}, TypeError, id="string-flag"),
        pytest.param({"value": None}, TypeError, id="none-pixel"),
        pytest.param({"value": 1.0}, TypeError, id="float-pixel"),
        pytest.param({"value": 2}, ValueError, id="invalid-pixel"),
    ],
)
def test_rect_validates_options_before_drawing_or_returning(
    frame, bounds, options, error
):
    before = raised(frame)
    with pytest.raises(error):
        frame.draw_rectangle(Rect(*bounds), **options)
    assert raised(frame) == before
