"""Shared graphics types and value validation."""

from typing import Literal

type PixelValue = bool | Literal[0, 1]


def _normalize_pixel(value: PixelValue) -> bool:
    """Validate a pixel value and return its boolean representation.

    Args:
        value: A boolean or integer 0 or 1.

    Returns:
        True for a raised pixel or False for a lowered pixel.

    Raises:
        TypeError: If the value is not a boolean or integer.
        ValueError: If the integer is not 0 or 1.
    """
    if type(value) not in (bool, int):
        raise TypeError("Pixel value must be a boolean or integer")

    if value not in (0, 1):
        raise ValueError("Pixel value must be 0 or 1")

    return bool(value)
