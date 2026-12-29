"""Tests for independent, strictly bounded Surface crops."""

from typing import NamedTuple

import pytest

from bdgl.graphics import Surface


class Point(NamedTuple):
    x: int
    y: int


def raised(surface: Surface) -> set[tuple[int, int]]:
    """Report pixel coordinates rather than relying on a visual comparison."""
    return {
        (x, y)
        for y in range(surface.height)
        for x in range(surface.width)
        if surface[x, y]
    }


@pytest.fixture
def source() -> Surface:
    """Use an asymmetric pattern to expose swapped axes and mirrored pixels."""
    surface = Surface(7, 5)
    for point in ((0, 0), (2, 1), (3, 1), (4, 2), (1, 3), (6, 3), (4, 4), (6, 4)):
        surface[point] = True
    return surface


@pytest.mark.parametrize(
    ("corner", "width", "height", "expected"),
    [
        pytest.param((2, 1), 3, 2, {(0, 0), (1, 0), (2, 1)}, id="interior"),
        pytest.param((4, 3), 3, 2, {(2, 0), (0, 1), (2, 1)}, id="bottom-right"),
        pytest.param((0, 0), 2, 2, {(0, 0)}, id="top-left"),
        pytest.param((6, 4), 1, 1, {(0, 0)}, id="last-pixel"),
        pytest.param((1, 0), 1, 1, set(), id="lowered-pixel"),
        pytest.param((6, 0), 1, 5, {(0, 3), (0, 4)}, id="last-column"),
        pytest.param((0, 4), 7, 1, {(4, 0), (6, 0)}, id="last-row"),
        pytest.param((4, 0), 2, 2, set(), id="entirely-blank"),
    ],
)
def test_crop_preserves_pixels_relative_to_top_left(
    source, corner, width, height, expected
):
    before = raised(source)
    result = source.crop(corner, width, height)
    assert isinstance(result, Surface)
    assert (result.width, result.height) == (width, height)
    assert raised(result) == expected
    assert raised(source) == before


def test_named_tuple_and_keyword_arguments(source):
    result = source.crop(top_left=Point(1, 3), width=2, height=2)
    assert raised(result) == {(0, 0)}


def test_editing_crop_does_not_change_source(source):
    before = raised(source)
    result = source.crop((2, 1), 3, 2)
    result[0, 0] = False
    result[1, 1] = True
    assert raised(source) == before


def test_editing_source_does_not_change_crop(source):
    result = source.crop((2, 1), 3, 2)
    source[2, 1] = False
    source[3, 2] = True
    assert raised(result) == {(0, 0), (1, 0), (2, 1)}


def test_full_surface_crop_does_not_share_rows(source):
    result = source.crop((0, 0), source.width, source.height)
    assert result is not source
    assert raised(result) == raised(source)
    result[0, 0] = False
    assert source[0, 0] is True
    source[6, 4] = False
    assert result[6, 4] is True


def test_crop_of_crop_uses_local_coordinates(source):
    first = source.crop((1, 1), 5, 4)
    second = first.crop((1, 0), 3, 2)
    assert raised(second) == {(0, 0), (1, 0), (2, 1)}
    second[0, 0] = False
    assert first[1, 0] is True
    assert source[2, 1] is True


@pytest.mark.parametrize(
    ("corner", "width", "height"),
    [
        pytest.param((-1, 1), 3, 2, id="left"),
        pytest.param((2, -1), 3, 2, id="top"),
        pytest.param((5, 1), 3, 2, id="right"),
        pytest.param((1, 4), 3, 2, id="bottom"),
        pytest.param((0, 0), 8, 5, id="too-wide"),
        pytest.param((0, 0), 7, 6, id="too-tall"),
        pytest.param((7, 0), 1, 1, id="starts-past-last-column"),
        pytest.param((0, 5), 1, 1, id="starts-past-last-row"),
        pytest.param((-3, -2), 3, 2, id="entirely-outside"),
        pytest.param((-1, -1), 9, 7, id="surrounds-source"),
    ],
)
def test_out_of_bounds_region_is_not_clipped_or_padded(source, corner, width, height):
    before = raised(source)
    with pytest.raises(IndexError):
        source.crop(corner, width, height)
    assert raised(source) == before


@pytest.mark.parametrize(
    "corner",
    [None, [0, 0], (), (0,), (0, 0, 0), (False, 0), (0, True), (1.0, 0), (0, "1")],
)
def test_invalid_top_left(source, corner):
    with pytest.raises(TypeError):
        source.crop(corner, 1, 1)


@pytest.mark.parametrize("width,height", [(0, 0), (0, 2), (3, 0), (-1, 2), (3, -1)])
def test_crop_requires_positive_dimensions(source, width, height):
    with pytest.raises(ValueError):
        source.crop((0, 0), width, height)


@pytest.mark.parametrize("bad", [True, False, 1.0, None, "1"])
@pytest.mark.parametrize("dimension", ["width", "height"])
def test_crop_dimensions_require_builtin_integers(source, dimension, bad):
    size = {"width": 1, "height": 1}
    size[dimension] = bad
    with pytest.raises(TypeError):
        source.crop((0, 0), **size)
