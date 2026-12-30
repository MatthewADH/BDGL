"""Hardware-independent graphics for braille displays."""

from .braille import (
    decode_cell,
    decode_surface,
    describe_frame,
    encode_cell,
    encode_frame,
)
from .rect import Rect
from .surface import Surface
from .types import PixelValue

__all__ = [
    "PixelValue",
    "Rect",
    "Surface",
    "decode_cell",
    "decode_surface",
    "describe_frame",
    "encode_cell",
    "encode_frame",
]
