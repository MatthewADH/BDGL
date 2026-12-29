"""Surface transformations: check pixel positions, dimensions, and independence."""

from collections.abc import Callable

import pytest

from bdgl.graphics import Surface


def raised(surface: Surface) -> set[tuple[int, int]]:
    """Identify missing and extra pixels by coordinate in assertion failures."""
    return {
        (x, y)
        for y in range(surface.height)
        for x in range(surface.width)
        if surface[x, y]
    }


@pytest.fixture
def source() -> Surface:
    """Use unequal dimensions and a pattern that distinguishes every orientation."""
    surface = Surface(4, 3)
    for point in ((0, 0), (1, 0), (3, 1), (1, 2)):
        surface[point] = True
    return surface


def test_horizontal_flip_swaps_left_and_right(source):
    result = source.flip_horizontal()
    assert (result.width, result.height) == (4, 3)
    assert raised(result) == {(3, 0), (2, 0), (0, 1), (2, 2)}


def test_vertical_flip_swaps_top_and_bottom(source):
    result = source.flip_vertical()
    assert (result.width, result.height) == (4, 3)
    assert raised(result) == {(0, 2), (1, 2), (3, 1), (1, 0)}


def test_invert_exchanges_raised_and_lowered_pixels(source):
    result = source.invert()
    assert (result.width, result.height) == (4, 3)
    assert raised(result) == {
        (2, 0),
        (3, 0),
        (0, 1),
        (1, 1),
        (2, 1),
        (0, 2),
        (2, 2),
        (3, 2),
    }


@pytest.mark.parametrize("degrees", [0, 360, -360, 720, -1080])
def test_whole_turn_preserves_pattern(source, degrees):
    result = source.rotate(degrees)
    assert (result.width, result.height) == (4, 3)
    assert raised(result) == {(0, 0), (1, 0), (3, 1), (1, 2)}


@pytest.mark.parametrize("degrees", [90, -270, 450, -630])
def test_clockwise_quarter_turn(source, degrees):
    result = source.rotate(degrees)
    assert (result.width, result.height) == (3, 4)
    assert raised(result) == {(2, 0), (2, 1), (1, 3), (0, 1)}


@pytest.mark.parametrize("degrees", [180, -180, 540, -540])
def test_half_turn(source, degrees):
    result = source.rotate(degrees)
    assert (result.width, result.height) == (4, 3)
    assert raised(result) == {(3, 2), (2, 2), (0, 1), (2, 0)}


@pytest.mark.parametrize("degrees", [-90, 270, -450, 630])
def test_counterclockwise_quarter_turn(source, degrees):
    result = source.rotate(degrees)
    assert (result.width, result.height) == (3, 4)
    assert raised(result) == {(0, 3), (0, 2), (1, 0), (2, 2)}


def test_positive_90_turns_a_right_facing_arrow_down():
    arrow = Surface(5, 3)
    for point in ((0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (3, 0), (3, 2)):
        arrow[point] = True
    result = arrow.rotate(degrees=90)
    assert (result.width, result.height) == (3, 5)
    assert raised(result) == {(1, 0), (1, 1), (1, 2), (0, 3), (1, 3), (2, 3), (1, 4)}


@pytest.mark.parametrize(
    "transform",
    [
        pytest.param(lambda s: s.flip_horizontal(), id="horizontal"),
        pytest.param(lambda s: s.flip_vertical(), id="vertical"),
        pytest.param(lambda s: s.invert(), id="invert"),
        pytest.param(lambda s: s.rotate(0), id="zero"),
        pytest.param(lambda s: s.rotate(90), id="clockwise"),
        pytest.param(lambda s: s.rotate(180), id="half-turn"),
        pytest.param(lambda s: s.rotate(-90), id="counterclockwise"),
        pytest.param(lambda s: s.rotate(360), id="full-turn"),
    ],
)
def test_independent_surfaces(source, transform: Callable[[Surface], Surface]):
    """Edit individual pixels, since clear() could hide shared row storage."""
    before = raised(source)
    result = transform(source)
    assert isinstance(result, Surface)
    assert result is not source
    assert raised(source) == before

    for y in range(result.height):
        for x in range(result.width):
            result[x, y] = not result[x, y]
    assert raised(source) == before

    after = raised(result)
    for y in range(source.height):
        for x in range(source.width):
            source[x, y] = not source[x, y]
    assert raised(result) == after


@pytest.mark.parametrize("width,height", [(1, 1), (1, 4), (5, 1)])
def test_single_pixel_and_single_axis_surfaces(width, height):
    surface = Surface(width, height)
    surface[0, 0] = True
    assert raised(surface.flip_horizontal()) == {(width - 1, 0)}
    assert raised(surface.flip_vertical()) == {(0, height - 1)}
    clockwise = surface.rotate(90)
    assert (clockwise.width, clockwise.height) == (height, width)
    assert raised(clockwise) == {(height - 1, 0)}
    assert raised(surface.invert()) == {
        (x, y) for x in range(width) for y in range(height)
    } - {(0, 0)}


@pytest.mark.parametrize("degrees", [False, True, 0.0, 90.0, -180.0, "90", None])
def test_rotation_requires_builtin_int(source, degrees):
    before = raised(source)
    with pytest.raises(TypeError):
        source.rotate(degrees)
    assert raised(source) == before


@pytest.mark.parametrize("degrees", [1, -1, 45, 89, 91, -135, 361, -451])
def test_non_quarter_turns_are_rejected_not_rounded(source, degrees):
    before = raised(source)
    with pytest.raises(ValueError):
        source.rotate(degrees)
    assert raised(source) == before
