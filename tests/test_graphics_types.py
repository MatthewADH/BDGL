"""Tests for pixel value validation and normalization."""

import pytest

from bdgl.graphics import PixelValue
from bdgl.graphics.types import _normalize_pixel


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), (False, False), (1, True), (0, False)],
)
def test_valid_pixel_returns_bool(value: PixelValue, expected: bool) -> None:
    assert _normalize_pixel(value) is expected


@pytest.mark.parametrize("value", [-1, 2, 255])
def test_invalid_integer_raises_value_error(value: int) -> None:
    with pytest.raises(ValueError):
        _normalize_pixel(value)


@pytest.mark.parametrize("value", [0.0, 1.0, "0", "False", None])
def test_invalid_type_raises_type_error(value: object) -> None:
    with pytest.raises(TypeError):
        _normalize_pixel(value)
