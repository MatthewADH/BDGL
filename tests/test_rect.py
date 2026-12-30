"""Tests for Rect coordinates, dimensions, edges, and pair assignments."""

from typing import NamedTuple

import pytest

from bdgl.graphics import Rect


class Point(NamedTuple):
    x: int
    y: int


class Size(NamedTuple):
    width: int
    height: int


def assert_geometry(rect: Rect, x: int, y: int, width: int, height: int) -> None:
    """Check every public view of the same rectangle after an edit."""
    assert (rect.x, rect.y) == (x, y)
    assert (rect.width, rect.height) == (width, height)
    assert isinstance(rect.top_left, tuple)
    assert isinstance(rect.size, tuple)
    assert rect.top_left == (x, y)
    assert rect.size == (width, height)
    assert (rect.left, rect.top) == (x, y)
    assert (rect.right, rect.bottom) == (x + width, y + height)


def test_constructor_and_exclusive_edges():
    rect = Rect(2, 1, 6, 3)
    assert_geometry(rect, 2, 1, 6, 3)
    assert rect.right == 8
    assert rect.bottom == 4


def test_negative_origin_and_keyword_arguments():
    rect = Rect(x=-4, y=-1, width=36, height=4)
    assert_geometry(rect, -4, -1, 36, 4)


@pytest.mark.parametrize("width,height", [(0, 0), (0, 4), (6, 0), (1, 1)])
def test_empty_and_single_pixel_rectangles(width, height):
    rect = Rect(-2, 3, width, height)
    assert_geometry(rect, -2, 3, width, height)


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("x", -5, (-5, 1, 6, 3)),
        ("y", -3, (2, -3, 6, 3)),
        ("left", 0, (0, 1, 6, 3)),
        ("top", -2, (2, -2, 6, 3)),
        ("right", 36, (30, 1, 6, 3)),
        ("bottom", 8, (2, 5, 6, 3)),
        ("right", -1, (-7, 1, 6, 3)),
        ("bottom", -2, (2, -5, 6, 3)),
        ("width", 0, (2, 1, 0, 3)),
        ("height", 0, (2, 1, 6, 0)),
        ("width", 12, (2, 1, 12, 3)),
        ("height", 8, (2, 1, 6, 8)),
    ],
)
def test_scalar_assignment_updates_all_properties(field, value, expected):
    rect = Rect(2, 1, 6, 3)
    setattr(rect, field, value)
    assert_geometry(rect, *expected)


def test_edges_use_current_dimensions_after_resizing():
    paddle = Rect(0, 0, 6, 3)
    paddle.size = (4, 2)
    paddle.right = 36
    paddle.bottom = 4
    assert_geometry(paddle, 32, 2, 4, 2)


def test_moving_an_empty_rectangle_keeps_it_empty():
    rect = Rect(1, 2, 0, 0)
    rect.right = -3
    rect.bottom = 4
    assert_geometry(rect, -3, 4, 0, 0)


def test_tuple_properties_move_and_resize_independently():
    rect = Rect(2, 1, 6, 3)
    rect.top_left = (-4, 7)
    assert_geometry(rect, -4, 7, 6, 3)
    rect.size = (36, 4)
    assert_geometry(rect, -4, 7, 36, 4)
    rect.size = (0, 0)
    assert_geometry(rect, -4, 7, 0, 0)


def test_named_tuples_are_accepted():
    rect = Rect(0, 0, 1, 1)
    rect.top_left = Point(-5, 8)
    rect.size = Size(7, 0)
    assert_geometry(rect, -5, 8, 7, 0)


def test_tuple_reads_are_snapshots():
    rect = Rect(2, 1, 6, 3)
    position = rect.top_left
    size = rect.size
    rect.left = 9
    rect.height = 0
    assert position == (2, 1)
    assert size == (6, 3)
    assert_geometry(rect, 9, 1, 6, 0)


@pytest.mark.parametrize("field", ["x", "y", "width", "height"])
@pytest.mark.parametrize("bad", [True, False, 1.0, "2", None])
def test_constructor_requires_builtin_integers(field, bad):
    args = {"x": 2, "y": 1, "width": 6, "height": 3}
    args[field] = bad
    with pytest.raises(TypeError):
        Rect(**args)


@pytest.mark.parametrize("width,height", [(-1, 3), (6, -1), (0, -1), (-1, 0)])
def test_constructor_rejects_negative_dimensions(width, height):
    with pytest.raises(ValueError):
        Rect(0, 0, width, height)


@pytest.mark.parametrize(
    "field", ["x", "y", "left", "top", "right", "bottom", "width", "height"]
)
@pytest.mark.parametrize("bad", [True, False, 1.0, "2", None])
def test_invalid_scalar_type_leaves_rectangle_unchanged(field, bad):
    rect = Rect(2, 1, 6, 3)
    with pytest.raises(TypeError):
        setattr(rect, field, bad)
    assert_geometry(rect, 2, 1, 6, 3)


@pytest.mark.parametrize("field", ["width", "height"])
def test_negative_dimension_leaves_rectangle_unchanged(field):
    rect = Rect(2, 1, 6, 3)
    with pytest.raises(ValueError):
        setattr(rect, field, -1)
    assert_geometry(rect, 2, 1, 6, 3)


@pytest.mark.parametrize("field", ["top_left", "size"])
@pytest.mark.parametrize(
    "bad",
    [
        None,
        [5, 7],
        (),
        (5,),
        (5, 7, 9),
        (True, 7),
        (5, False),
        (1.0, 7),
        (5, 1.0),
        ("5", 7),
        (5, None),
    ],
)
def test_invalid_pair_type_leaves_both_fields_unchanged(field, bad):
    rect = Rect(2, 1, 6, 3)
    with pytest.raises(TypeError):
        setattr(rect, field, bad)
    assert_geometry(rect, 2, 1, 6, 3)


@pytest.mark.parametrize("bad", [(-1, 7), (5, -1), (0, -1), (-1, 0)])
def test_invalid_size_leaves_both_dimensions_unchanged(bad):
    rect = Rect(2, 1, 6, 3)
    with pytest.raises(ValueError):
        rect.size = bad
    assert_geometry(rect, 2, 1, 6, 3)


def test_equality_uses_position_and_size():
    first = Rect(2, 1, 6, 3)
    second = Rect(2, 1, 6, 3)
    assert first == second

    second.right = 12
    assert first != second

    second.top_left = first.top_left
    assert first == second

    second.width = 5
    assert first != second
