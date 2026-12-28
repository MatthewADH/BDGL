"""Hardware-independent graphics for braille displays."""

from .braille import (
    decode_cell,
    decode_surface,
    describe_frame,
    encode_cell,
    encode_frame,
)
from .surface import Surface
from .types import PixelValue

__all__ = [
    "PixelValue",
    "Surface",
    "decode_cell",
    "decode_surface",
    "describe_frame",
    "encode_cell",
    "encode_frame",
]
