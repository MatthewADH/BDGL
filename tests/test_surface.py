"""Tests for the hardware-independent Surface."""

from typing import NamedTuple

import pytest

from bdgl.graphics import PixelValue, Surface


def assert_surface_filled(surface: Surface, expected: bool) -> None:
    """Verify that every pixel has the expected boolean value."""
    for y in range(surface.height):
        for x in range(surface.width):
            assert surface.get_pixel(x, y) is expected, (
                f"Unexpected pixel value at ({x}, {y})"
            )


@pytest.mark.parametrize(("width", "height"), [(1, 1), (5, 3), (36, 4)])
def test_surface_dimensions(width: int, height: int) -> None:
    surface = Surface(width, height)

    assert surface.width == width
    assert surface.height == height


@pytest.mark.parametrize("name", ["width", "height"])
def test_dimensions_are_read_only(name: str) -> None:
    surface = Surface(5, 3)

    with pytest.raises(AttributeError):
        setattr(surface, name, 10)


@pytest.mark.parametrize(("width", "height"), [(0, 1), (1, 0), (-1, 1), (1, -1)])
def test_nonpositive_dimensions(width: int, height: int) -> None:
    with pytest.raises(ValueError):
        Surface(width, height)


@pytest.mark.parametrize("value", [True, False, 1.0, "3", None])
def test_invalid_dimension_types(value: object) -> None:
    with pytest.raises(TypeError):
        Surface(value, 1)

    with pytest.raises(TypeError):
        Surface(1, value)


def test_invalid_fill_value() -> None:
    with pytest.raises(ValueError):
        Surface(5, 3, fill=2)


def test_invalid_fill_type() -> None:
    with pytest.raises(TypeError):
        Surface(5, 3, fill="False")


@pytest.mark.parametrize("value", [True, False, 1, 0])
def test_fill_preserves_dimensions_and_returns_none(value: bool | int) -> None:
    surface = Surface(5, 3, fill=not value)

    assert surface.fill(value) is None
    assert (surface.width, surface.height) == (5, 3)


def test_clear_preserves_dimensions_and_returns_none() -> None:
    surface = Surface(5, 3, fill=True)

    assert surface.clear() is None
    assert (surface.width, surface.height) == (5, 3)


@pytest.mark.parametrize("value", [-1, 2, 255])
def test_fill_rejects_invalid_integers(value: int) -> None:
    surface = Surface(5, 3)

    with pytest.raises(ValueError):
        surface.fill(value)


@pytest.mark.parametrize("value", [0.0, 1.0, "0", "False", None])
def test_fill_rejects_invalid_types(value: object) -> None:
    surface = Surface(5, 3)

    with pytest.raises(TypeError):
        surface.fill(value)


def test_default_surface_has_all_pixels_lowered() -> None:
    surface = Surface(5, 3)

    assert_surface_filled(surface, False)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), (False, False), (1, True), (0, False)],
)
def test_initial_fill_contents(value: PixelValue, expected: bool) -> None:
    surface = Surface(5, 3, fill=value)

    assert_surface_filled(surface, expected)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), (False, False), (1, True), (0, False)],
)
def test_fill_updates_every_pixel(value: PixelValue, expected: bool) -> None:
    surface = Surface(5, 3, fill=not expected)

    surface.fill(value)

    assert_surface_filled(surface, expected)


def test_clear_lowers_every_pixel() -> None:
    surface = Surface(5, 3, fill=True)

    surface.clear()

    assert_surface_filled(surface, False)


def test_invalid_fill_preserves_contents() -> None:
    surface = Surface(5, 3, fill=True)

    with pytest.raises(ValueError):
        surface.fill(2)

    assert_surface_filled(surface, True)


def test_invalid_fill_type_preserves_contents() -> None:
    surface = Surface(5, 3, fill=True)

    with pytest.raises(TypeError):
        surface.fill(None)

    assert_surface_filled(surface, True)


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (0, 0),
        (4, 0),
        (0, 2),
        (4, 2),
        (2, 1),
    ],
)
def test_set_and_get_pixel(x: int, y: int) -> None:
    surface = Surface(5, 3)

    surface.set_pixel(x, y, True)
    assert surface.get_pixel(x, y) is True

    surface.set_pixel(x, y, False)
    assert surface.get_pixel(x, y) is False


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), (False, False), (1, True), (0, False)],
)
def test_set_pixel_normalizes_value(value: PixelValue, expected: bool) -> None:
    surface = Surface(5, 3, fill=not expected)

    assert surface.set_pixel(2, 1, value) is None
    assert surface.get_pixel(2, 1) is expected


def test_single_pixel_surface() -> None:
    surface = Surface(1, 1)

    assert surface.get_pixel(0, 0) is False

    surface.set_pixel(0, 0, True)

    assert surface.get_pixel(0, 0) is True


def test_set_pixel_changes_only_target_pixel() -> None:
    surface = Surface(5, 3)

    surface.set_pixel(3, 1, True)

    for y in range(surface.height):
        for x in range(surface.width):
            expected = (x, y) == (3, 1)
            assert surface.get_pixel(x, y) is expected, (
                f"Unexpected pixel value at ({x}, {y})"
            )


def test_surface_rows_are_independent() -> None:
    surface = Surface(5, 3)

    surface.set_pixel(2, 0, True)

    assert surface.get_pixel(2, 0) is True
    assert surface.get_pixel(2, 1) is False
    assert surface.get_pixel(2, 2) is False


def test_surface_instances_are_independent() -> None:
    first = Surface(5, 3)
    second = Surface(5, 3)

    first.set_pixel(2, 1, True)

    assert first.get_pixel(2, 1) is True
    assert second.get_pixel(2, 1) is False


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (-1, 0),
        (0, -1),
        (-1, -1),
        (5, 0),
        (0, 3),
        (5, 3),
        (100, 1),
        (1, 100),
    ],
)
def test_out_of_bounds_coordinates(x: int, y: int) -> None:
    surface = Surface(5, 3)

    with pytest.raises(IndexError):
        surface.get_pixel(x, y)

    with pytest.raises(IndexError):
        surface.set_pixel(x, y, True)

    assert_surface_filled(surface, False)


@pytest.mark.parametrize("value", [True, False, 1.0, "1", None])
def test_invalid_coordinate_types(value: object) -> None:
    surface = Surface(5, 3)

    with pytest.raises(TypeError):
        surface.get_pixel(value, 0)

    with pytest.raises(TypeError):
        surface.get_pixel(0, value)

    with pytest.raises(TypeError):
        surface.set_pixel(value, 0, True)

    with pytest.raises(TypeError):
        surface.set_pixel(0, value, True)

    assert_surface_filled(surface, False)


@pytest.mark.parametrize("value", [-1, 2, 255])
def test_set_pixel_rejects_invalid_integers(value: int) -> None:
    surface = Surface(5, 3, fill=True)

    with pytest.raises(ValueError):
        surface.set_pixel(2, 1, value)

    assert_surface_filled(surface, True)


@pytest.mark.parametrize("value", [0.0, 1.0, "0", "False", None])
def test_set_pixel_rejects_invalid_types(value: object) -> None:
    surface = Surface(5, 3, fill=True)

    with pytest.raises(TypeError):
        surface.set_pixel(2, 1, value)

    assert_surface_filled(surface, True)


def test_coordinates_validated_before_pixel_value() -> None:
    surface = Surface(5, 3)

    with pytest.raises(IndexError):
        surface.set_pixel(-1, 0, 2)


def test_braille_display_sized_surface() -> None:
    surface = Surface(36, 4)

    surface.set_pixel(0, 0, True)
    surface.set_pixel(35, 3, True)

    for y in range(4):
        for x in range(36):
            expected = (x, y) in ((0, 0), (35, 3))
            assert surface.get_pixel(x, y) is expected


def test_fill_without_argument_raises_every_pixel() -> None:
    surface = Surface(5, 3)
    surface.set_pixel(2, 1, True)

    assert surface.fill() is None

    assert_surface_filled(surface, True)


def test_getitem_returns_pixel_value() -> None:
    surface = Surface(5, 3)

    surface.set_pixel(3, 1, True)

    assert surface[3, 1] is True
    assert surface[1, 2] is False


def test_setitem_updates_pixel_value() -> None:
    surface = Surface(5, 3)

    surface[3, 1] = True

    assert surface.get_pixel(3, 1) is True


def test_indexing_and_methods_share_pixel_storage() -> None:
    surface = Surface(5, 3)

    surface[2, 1] = True
    assert surface.get_pixel(2, 1) is True

    surface.set_pixel(2, 1, False)
    assert surface[2, 1] is False


def test_indexing_with_tuple_variable() -> None:
    surface = Surface(5, 3)
    position = (3, 1)

    surface[position] = True

    assert surface[position] is True
    assert surface.get_pixel(3, 1) is True


def test_indexing_single_pixel_surface() -> None:
    surface = Surface(1, 1)

    surface[0, 0] = True
    assert surface[0, 0] is True

    surface[0, 0] = False
    assert surface[0, 0] is False


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), (False, False), (1, True), (0, False)],
)
def test_index_assignment_normalizes_pixel(
    value: PixelValue,
    expected: bool,
) -> None:
    surface = Surface(5, 3, fill=not expected)

    surface[2, 1] = value

    assert surface[2, 1] is expected


def test_index_assignment_changes_only_target_pixel() -> None:
    surface = Surface(5, 3)

    surface[3, 1] = True

    for y in range(surface.height):
        for x in range(surface.width):
            expected = (x, y) == (3, 1)
            assert surface[x, y] is expected, f"Unexpected pixel value at ({x}, {y})"


@pytest.mark.parametrize(
    ("x", "y"),
    [(0, 0), (4, 0), (0, 2), (4, 2)],
)
def test_indexing_surface_corners(x: int, y: int) -> None:
    surface = Surface(5, 3)

    surface[x, y] = True

    assert surface[x, y] is True


@pytest.mark.parametrize(
    "key",
    [
        0,
        (1,),
        (),
        (1, 2, 3),
        [1, 2],
        "12",
        None,
        slice(0, 2),
    ],
)
def test_malformed_index_key(key: object) -> None:
    surface = Surface(5, 3)

    with pytest.raises(TypeError):
        _ = surface[key]

    with pytest.raises(TypeError):
        surface[key] = True

    assert_surface_filled(surface, False)


@pytest.mark.parametrize(
    "value",
    [True, False, 1.0, "1", None, slice(0, 2)],
)
def test_indexing_invalid_coordinate_types(value: object) -> None:
    surface = Surface(5, 3)

    with pytest.raises(TypeError):
        _ = surface[value, 0]

    with pytest.raises(TypeError):
        _ = surface[0, value]

    with pytest.raises(TypeError):
        surface[value, 0] = True

    with pytest.raises(TypeError):
        surface[0, value] = True

    assert_surface_filled(surface, False)


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (-1, 0),
        (0, -1),
        (-1, -1),
        (5, 0),
        (0, 3),
        (5, 3),
        (100, 1),
        (1, 100),
    ],
)
def test_indexing_out_of_bounds(x: int, y: int) -> None:
    surface = Surface(5, 3)

    with pytest.raises(IndexError):
        _ = surface[x, y]

    with pytest.raises(IndexError):
        surface[x, y] = True

    assert_surface_filled(surface, False)


@pytest.mark.parametrize("value", [-1, 2, 255])
def test_index_assignment_rejects_invalid_integers(value: int) -> None:
    surface = Surface(5, 3, fill=True)

    with pytest.raises(ValueError):
        surface[2, 1] = value

    assert_surface_filled(surface, True)


@pytest.mark.parametrize("value", [0.0, 1.0, "0", "False", None])
def test_index_assignment_rejects_invalid_types(value: object) -> None:
    surface = Surface(5, 3, fill=True)

    with pytest.raises(TypeError):
        surface[2, 1] = value

    assert_surface_filled(surface, True)


def test_index_assignment_validates_coordinates_before_value() -> None:
    surface = Surface(5, 3)

    with pytest.raises(IndexError):
        surface[-1, 0] = 2

    assert_surface_filled(surface, False)


@pytest.mark.parametrize(("width", "height"), [(1, 1), (5, 3), (36, 4)])
def test_copy_preserves_dimensions_and_contents(width: int, height: int) -> None:
    original = Surface(width, height)
    raised = {(0, 0), (width - 1, height - 1), (width // 2, 0)}

    for x, y in raised:
        original[x, y] = True

    duplicate = original.copy()

    assert isinstance(duplicate, Surface)
    assert duplicate is not original
    assert (duplicate.width, duplicate.height) == (width, height)

    for y in range(height):
        for x in range(width):
            expected = (x, y) in raised
            assert original[x, y] is expected
            assert duplicate[x, y] is expected


def test_editing_copy_leaves_original_unchanged() -> None:
    original = Surface(5, 3)
    duplicate = original.copy()

    for y in range(duplicate.height):
        duplicate[2, y] = True

    assert_surface_filled(original, False)


def test_editing_original_leaves_copy_unchanged() -> None:
    original = Surface(5, 3, fill=True)
    duplicate = original.copy()

    for y in range(original.height):
        original[2, y] = False

    assert_surface_filled(duplicate, True)


def test_fill_and_clear_are_independent_after_copy() -> None:
    original = Surface(5, 3)
    original[3, 1] = True
    duplicate = original.copy()

    duplicate.fill()

    assert_surface_filled(duplicate, True)
    assert original[3, 1] is True
    assert original[0, 0] is False

    original.clear()

    assert_surface_filled(original, False)
    assert_surface_filled(duplicate, True)


def test_named_tuple_supports_pixel_reads_and_writes() -> None:
    class Point(NamedTuple):
        x: int
        y: int

    surface = Surface(5, 3)
    position = Point(x=4, y=2)

    surface[position] = True
    assert surface.get_pixel(4, 2) is True

    surface.set_pixel(4, 2, False)
    assert surface[position] is False
