"""Store tactile graphics as pixels independently of any braille display."""

from .types import PixelValue, _normalize_pixel


def _validate_dimension(name: str, value: int) -> None:
    """Require a positive integer dimension, excluding booleans."""
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < 1:
        raise ValueError(f"{name} must be at least 1")


def _validate_key(key: tuple[int, int]) -> None:
    """Require a two-element tuple, including named tuples. Pixel access validates the coordinates."""
    if not isinstance(key, tuple):
        raise TypeError(f"{type(key)} is not a tuple")
    if len(key) != 2:
        raise TypeError(f"key must be a tuple of length 2, not {len(key)}")


class Surface:
    """A mutable grid of raised and lowered pixels with fixed dimensions.

    Use zero-based (x, y) coordinates. The origin is the top-left pixel.
    The x coordinate increases to the right and y increases downward.
    The last pixel is at (width - 1, height - 1). Coordinates do not wrap
    or clip at the edges.

    Use True or 1 to raise a pixel and False or 0 to lower it.
    Reading a pixel always returns a bool. Editing a surface does not
    refresh a physical display.

    Examples:
        >>> surface = Surface(5, 3)
        >>> surface[4, 2] = 1
        >>> surface.get_pixel(4, 2)
        True
        >>> frame = surface.copy()
        >>> frame.clear()
        >>> frame[4, 2], surface[4, 2]
        (False, True)
    """

    def __init__(
        self,
        width: int,
        height: int,
        fill: PixelValue = False,
    ) -> None:
        """Create a surface with every pixel set to the same value.

        Args:
            width: Number of pixel columns, at least 1.
            height: Number of pixel rows, at least 1.
            fill: Initial pixel value. All pixels start lowered by default.

        Raises:
            TypeError: A dimension is not a built-in int (booleans are
                invalid), or fill is neither a bool nor a built-in int.
            ValueError: A dimension is less than 1 or the fill integer
                is neither 0 nor 1.
        """
        _validate_dimension("width", width)
        _validate_dimension("height", height)

        self._width = width
        self._height = height
        self._pixels = self._filled_rows(fill)

    @property
    def width(self) -> int:
        """Return the number of pixel columns."""
        return self._width

    @property
    def height(self) -> int:
        """Return the number of pixel rows."""
        return self._height

    def _filled_rows(self, value: PixelValue) -> list[list[bool]]:
        """Create independent rows filled with the same pixel value."""
        pixel = _normalize_pixel(value)
        return [[pixel] * self._width for _ in range(self._height)]

    def fill(self, value: PixelValue = True) -> None:
        """Set every pixel to value. With no argument, raise every pixel.

        Pass False or 0 to lower every pixel, just as clear() does.
        An invalid value leaves the surface unchanged.

        Raises:
            TypeError: The value is neither a bool nor a built-in int.
            ValueError: The integer is neither 0 nor 1.
        """
        self._pixels = self._filled_rows(value)

    def clear(self) -> None:
        """Lower every pixel, regardless of the initial fill value."""
        self._pixels = self._filled_rows(False)

    def _validate_coordinates(self, x: int, y: int) -> None:
        """Require built-in integer coordinates within the surface bounds."""
        if type(x) is not int:
            raise TypeError("x must be an integer")
        if type(y) is not int:
            raise TypeError("y must be an integer")
        if not 0 <= x < self._width:
            raise IndexError(f"x must be between 0 and {self._width - 1}, not {x}")
        if not 0 <= y < self._height:
            raise IndexError(f"y must be between 0 and {self._height - 1}, not {y}")

    def get_pixel(self, x: int, y: int) -> bool:
        """Return True if the pixel at (x, y) is raised, otherwise False.

        Equivalent to reading surface[x, y].

        Raises:
            TypeError: A coordinate is not a built-in int. Booleans are invalid.
            IndexError: A coordinate is negative or outside the surface.
        """
        self._validate_coordinates(x, y)
        return self._pixels[y][x]

    def set_pixel(self, x: int, y: int, value: PixelValue) -> None:
        """Raise or lower the single pixel at (x, y).

        Equivalent to assigning surface[x, y] = value. Coordinates are
        checked before the pixel value. An invalid write changes no pixels.

        Args:
            x: Zero-based column, counting from the left.
            y: Zero-based row, counting from the top.
            value: True or 1 to raise the pixel, False or 0 to lower it.

        Raises:
            TypeError: A coordinate is not a built-in int, or the pixel
                value is neither a bool nor a built-in int.
            IndexError: A coordinate is negative or outside the surface.
            ValueError: The pixel value is an integer other than 0 or 1.
        """
        self._validate_coordinates(x, y)
        self._pixels[y][x] = _normalize_pixel(value)

    def __getitem__(self, key: tuple[int, int]) -> bool:
        """Read a pixel using surface[x, y], with the same bounds as get_pixel().

        Use a built-in tuple of length two. Single indices, slices, tuple
        subclasses and tuples of other lengths raise TypeError.
        """
        _validate_key(key)
        return self.get_pixel(key[0], key[1])

    def __setitem__(
        self,
        key: tuple[int, int],
        value: PixelValue,
    ) -> None:
        """Write a pixel using surface[x, y] = value.

        Use a built-in tuple of length two, as for reading a pixel. Invalid
        keys raise TypeError. See set_pixel() for coordinate and value errors.
        """
        _validate_key(key)
        self.set_pixel(key[0], key[1], value)

    def copy(self) -> Surface:
        """Return an independent surface with the same dimensions and pixels.

        Editing, filling, or clearing either surface leaves the other unchanged.
        """
        new_surface = Surface(self._width, self._height)
        for i, row in enumerate(self._pixels):
            new_surface._pixels[i] = row.copy()
        return new_surface
