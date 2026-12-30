"""Test the positional Rect overload and preserve the original crop call forms."""

import pytest

from bdgl.graphics import Rect, Surface


def raised(surface: Surface) -> set[tuple[int, int]]:
    """Compare pixel coordinates directly, without relying on Surface equality."""
    return {
        (x, y)
        for y in range(surface.height)
        for x in range(surface.width)
        if surface[x, y]
    }


@pytest.fixture
def source() -> Surface:
    surface = Surface(7, 5)
    for point in ((0, 0), (2, 1), (3, 1), (4, 2), (1, 3), (6, 3), (4, 4), (6, 4)):
        surface[point] = True
    return surface


@pytest.mark.parametrize(
    ("bounds", "expected"),
    [
        pytest.param((2, 1, 3, 2), {(0, 0), (1, 0), (2, 1)}, id="interior"),
        pytest.param((4, 3, 3, 2), {(2, 0), (0, 1), (2, 1)}, id="bottom-right"),
        pytest.param((6, 4, 1, 1), {(0, 0)}, id="last-pixel"),
        pytest.param((0, 4, 7, 1), {(4, 0), (6, 0)}, id="last-row"),
        pytest.param((6, 0, 1, 5), {(0, 3), (0, 4)}, id="last-column"),
        pytest.param((4, 0, 2, 2), set(), id="blank"),
    ],
)
def test_rect_crop_uses_local_coordinates(source, bounds, expected):
    region = Rect(*bounds)
    before = raised(source)
    result = source.crop(region)
    assert isinstance(result, Surface)
    assert (result.width, result.height) == bounds[2:]
    assert raised(result) == expected
    assert raised(source) == before
    assert (*region.top_left, *region.size) == bounds


def test_original_positional_keyword_and_mixed_calls_still_work(source):
    expected = {(0, 0), (1, 0), (2, 1)}
    results = (
        source.crop((2, 1), 3, 2),
        source.crop((2, 1), 3, height=2),
        source.crop((2, 1), width=3, height=2),
        source.crop(top_left=(2, 1), width=3, height=2),
        source.crop(Rect(2, 1, 3, 2)),
    )
    for result in results:
        assert (result.width, result.height) == (3, 2)
        assert raised(result) == expected


def test_full_rect_crop_is_independent_in_both_directions(source):
    result = source.crop(Rect(0, 0, source.width, source.height))
    assert result is not source
    assert raised(result) == raised(source)
    result[0, 0] = False
    assert source[0, 0] is True
    source[6, 4] = False
    assert result[6, 4] is True


def test_reusing_a_moving_rect_does_not_change_an_earlier_crop(source):
    region = Rect(2, 1, 3, 2)
    first = source.crop(region)
    region.top_left = (4, 3)
    second = source.crop(region)
    assert raised(first) == {(0, 0), (1, 0), (2, 1)}
    assert raised(second) == {(2, 0), (0, 1), (2, 1)}
    assert region.top_left == (4, 3)


@pytest.mark.parametrize("size", [(0, 0), (0, 2), (3, 0)])
def test_empty_rect_cannot_produce_a_surface(source, size):
    region = Rect(0, 0, *size)
    with pytest.raises(ValueError):
        source.crop(region)


@pytest.mark.parametrize(
    "bounds",
    [
        pytest.param((-1, 1, 3, 2), id="left"),
        pytest.param((2, -1, 3, 2), id="top"),
        pytest.param((5, 1, 3, 2), id="right"),
        pytest.param((1, 4, 3, 2), id="bottom"),
        pytest.param((7, 0, 1, 1), id="entirely-outside"),
        pytest.param((-1, -1, 9, 7), id="surrounds-source"),
    ],
)
def test_crop_rejects_out_of_bounds_without_clipping_the_rect(source, bounds):
    region = Rect(*bounds)
    before = raised(source)
    with pytest.raises(IndexError):
        source.crop(region)
    assert (*region.top_left, *region.size) == bounds
    assert raised(source) == before


@pytest.mark.parametrize("keyword", ["rect", "region", "top_left"])
def test_rect_is_positional_only(source, keyword):
    with pytest.raises(TypeError):
        source.crop(**{keyword: Rect(2, 1, 3, 2)})


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        pytest.param((3,), {}, id="positional-width"),
        pytest.param((3, 2), {}, id="positional-dimensions"),
        pytest.param((), {"width": 3}, id="width"),
        pytest.param((), {"height": 2}, id="height"),
        pytest.param((), {"width": 3, "height": 2}, id="both-dimensions"),
        pytest.param((), {"top_left": (2, 1)}, id="second-origin"),
        pytest.param((), {"width": None}, id="explicit-none"),
    ],
)
def test_rect_rejects_extra_arguments(source, args, kwargs):
    with pytest.raises(TypeError):
        source.crop(Rect(2, 1, 3, 2), *args, **kwargs)


def test_four_element_tuple_is_not_a_rect(source):
    with pytest.raises(TypeError):
        source.crop((2, 1, 3, 2))


def test_tuple_form_still_requires_both_dimensions(source):
    with pytest.raises(TypeError):
        source.crop((2, 1))
    with pytest.raises(TypeError):
        source.crop((2, 1), 3)
    with pytest.raises(TypeError):
        source.crop((2, 1), height=2)
