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


def _validate_integer_pair(x: int, y: int) -> None:
    """Require built-in integer for both coordinate values."""
    if type(x) is not int:
        raise TypeError(f"Expected x to be int, got {type(x).__name__}")
    if type(y) is not int:
        raise TypeError(f"Expected y to be int, got {type(y).__name__}")


class Surface:
    """A mutable grid of raised and lowered pixels with fixed dimensions.

    Use zero-based (x, y) coordinates. The origin is the top-left pixel.
    The x coordinate increases to the right and y increases downward.
    The last pixel is at (width - 1, height - 1). Direct pixel access
    raises IndexError outside the surface. Drawing operations clip to
    the surface without wrapping coordinates.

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
        """Require coordinates within the surface bounds."""
        _validate_integer_pair(x, y)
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

        Use a built-in or named tuple of length two. Single indices, slices,
        and tuples of other lengths raise TypeError.
        """
        _validate_key(key)
        return self.get_pixel(key[0], key[1])

    def __setitem__(
        self,
        key: tuple[int, int],
        value: PixelValue,
    ) -> None:
        """Write a pixel using surface[x, y] = value.

        Use a built-in or named tuple of length two, as for reading a pixel. Invalid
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

    def draw_line(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        value: PixelValue = True,
    ) -> None:
        """Draw a thin line between two inclusive pixel coordinates.

        Reversing the endpoints produces the same pixels. Identical
        endpoints draw one pixel if it lies on the surface. Halfway ties go down for mostly
        horizontal lines and right for mostly vertical lines.

        Clip the line to the surface without changing its pixel pattern.
        A line entirely outside the surface leaves it unchanged.

        Endpoints may lie outside the surface. Both endpoints and the
        pixel value are validated before drawing, even if no pixels
        are visible. Invalid input leaves the surface unchanged.

        Args:
            start: First (x, y) pixel coordinate.
            end: Last (x, y) pixel coordinate.
            value: True or 1 to raise pixels, False or 0 to lower them.

        Raises:
            TypeError: An endpoint is not a two-element tuple, a coordinate
                is not a built-in int (booleans are invalid), or value is
                neither a bool nor a built-in int.
            ValueError: The pixel value is an integer other than 0 or 1.

        """
        _validate_key(start)
        _validate_key(end)
        _validate_integer_pair(start[0], start[1])
        _validate_integer_pair(end[0], end[1])
        normalized_value = _normalize_pixel(value)
        if (
            max(start[0], end[0]) < 0
            or min(start[0], end[0]) >= self.width
            or max(start[1], end[1]) < 0
            or min(start[1], end[1]) >= self.height
        ):
            return

        # Measure the visible step range from the unclipped starting point so clipping preserves the line’s pixel pattern.
        if abs(end[0] - start[0]) >= abs(end[1] - start[1]):
            if start[0] > end[0]:
                start, end = end, start
            i_start = max(0, start[0]) - start[0]
            i_end = min(self.width, end[0] + 1) - start[0]
        else:
            if start[1] > end[1]:
                start, end = end, start
            i_start = max(0, start[1]) - start[1]
            i_end = min(self.height, end[1] + 1) - start[1]

        dx = end[0] - start[0]
        dy = end[1] - start[1]

        steps = max(abs(dx), abs(dy))
        if steps == 0:
            self.set_pixel(start[0], start[1], normalized_value)
            return

        for i in range(i_start, i_end):
            x = start[0] + (i * dx + steps // 2) // steps
            if not 0 <= x < self.width:
                continue
            y = start[1] + (i * dy + steps // 2) // steps
            if not 0 <= y < self.height:
                continue
            self.set_pixel(x, y, normalized_value)

    def draw_rectangle(
        self,
        top_left: tuple[int, int],
        width: int,
        height: int,
        value: PixelValue = True,
        *,
        filled: bool = False,
    ) -> None:
        """Draw a one-pixel outline or a solid rectangle.

        The outline lies entirely inside the specified dimensions and
        leaves the interior untouched. If either dimension is 1 or 2,
        every pixel belongs to the outline. If either dimension is zero,
        no pixels change.

        Clip the original rectangle to the surface without adding edges
        along the surface boundary. Validate all arguments before drawing,
        even when the rectangle is empty or entirely off-screen. Invalid
        input leaves the surface unchanged.

        Args:
            top_left: Top-left (x, y) pixel coordinate. May be off-screen.
            width: Number of pixel columns, at least zero.
            height: Number of pixel rows, at least zero.
            value: True or 1 to raise pixels, False or 0 to lower them.
            filled: If True, set every pixel in the rectangle to value.
                If False, set only the outline. Must be passed by keyword.

        Raises:
            TypeError: top_left is not a two-element tuple, a coordinate
                or dimension is not a built-in int (booleans are invalid),
                value is neither a bool nor a built-in int, or filled is
                not a bool.
            ValueError: A dimension is negative or the pixel value is an
                integer other than 0 or 1.
        """
        _validate_key(top_left)
        _validate_integer_pair(top_left[0], top_left[1])
        if type(width) != int:
            raise TypeError(f"Expected width to be a int, got {type(width).__name__}")
        if type(height) != int:
            raise TypeError(f"Expected height to be a int, got {type(height).__name__}")
        if width < 0:
            raise ValueError(f"Expected non-negative width, got {width}")
        if height < 0:
            raise ValueError(f"Expected non-negative height, got {height}")
        normalized_value = _normalize_pixel(value)
        if type(filled) != bool:
            raise TypeError(
                f"Expected filled to be a bool, got {type(filled).__name__}"
            )

        x, y = top_left

        # Do nothing if rectangle has no overlap with surface
        if x + width <= 0 or x >= self.width or y + height <= 0 or y >= self.height:
            return

        # Do nothing for rectangles with a dimention of 0
        if width == 0 or height == 0:
            return
        # No interior to be preserved, can be treated as filled
        elif width <= 2 or height <= 2:
            filled = True

        # All four rectangle edges lie outside the surface.
        if x < 0 and x + width > self.width and y < 0 and y + height > self.height:
            if filled:
                self.fill(normalized_value)
            return

        # Inclusive lower bounds
        start_x = max(0, x)
        start_y = max(0, y)

        # Exclusive upper  bounds
        end_x = min(self.width, x + width)
        end_y = min(self.height, y + height)

        if filled:
            for i in range(start_x, end_x):
                for j in range(start_y, end_y):
                    self.set_pixel(i, j, normalized_value)
        else:
            if x >= 0:
                for i in range(start_y, end_y):
                    self.set_pixel(x, i, normalized_value)
            if x + width <= self.width:
                for i in range(start_y, end_y):
                    self.set_pixel(end_x - 1, i, normalized_value)
            if y >= 0:
                for i in range(start_x, end_x):
                    self.set_pixel(i, y, normalized_value)
            if y + height <= self.height:
                for i in range(start_x, end_x):
                    self.set_pixel(i, end_y - 1, normalized_value)

    def crop(
        self,
        top_left: tuple[int, int],
        width: int,
        height: int,
    ) -> Surface:
        """Return an independent copy of a rectangular region.

        The entire region must fit within the source. The pixel at
        top_left becomes (0, 0) on the new surface. Editing either
        surface leaves the other unchanged.

        Args:
            top_left: Zero-based (x, y) coordinates of the first pixel.
            width: Number of pixel columns to copy, at least 1.
            height: Number of pixel rows to copy, at least 1.

        Raises:
            TypeError: top_left is not a two-element tuple, or a coordinate
                or dimension is not a built-in int. Booleans are invalid.
            ValueError: Width or height is less than 1.
            IndexError: Any part of the region lies outside the source.
        """
        _validate_key(top_left)
        _validate_dimension("width", width)
        _validate_dimension("height", height)

        x, y = top_left
        self._validate_coordinates(x, y)
        self._validate_coordinates(x + width - 1, y + height - 1)

        surface = Surface(width, height)
        for row in range(height):
            surface._pixels[row] = self._pixels[y + row][x : x + width]

        return surface

    def flip_horizontal(self) -> Surface:
        """Return an independent copy with each row reversed left to right.

        The top-left pixel moves to the top-right. Dimensions stay the same.
        """
        surface = Surface(self.width, self.height)
        for i, row in enumerate(self._pixels):
            surface._pixels[i] = row.copy()
            surface._pixels[i].reverse()
        return surface

    def flip_vertical(self) -> Surface:
        """Return an independent copy with the rows reversed top to bottom.

        The top-left pixel moves to the bottom-left. Dimensions stay the same.
        """
        surface = self.copy()
        surface._pixels.reverse()
        return surface

    def rotate(self, degrees: int) -> Surface:
        """Return an independent copy rotated clockwise by the given degrees.

        Negative angles turn counterclockwise. Angles beyond a full turn
        are allowed. A right-facing sprite points down after rotate(90)
        and up after rotate(-90).

        Quarter-turns of 90 or 270 degrees exchange width and height.
        Zero and whole turns still return an independent copy.

        Raises:
            TypeError: degrees is not a built-in int. Booleans are invalid.
            ValueError: degrees is not a multiple of 90.
        """
        if type(degrees) != int:
            raise TypeError(
                f"Expected degrees to be an int, got a {type(degrees).__name__}"
            )
        if degrees % 90 != 0:
            raise ValueError(f"degrees must be a multiple of 90, got {degrees}.")

        rotation = (degrees // 90) % 4
        if rotation == 0:  # 0 degrees
            return self.copy()
        elif rotation == 1:  # 90 degrees
            surface = Surface(self.height, self.width)
            for i in range(self.width):
                for j in range(self.height):
                    surface._pixels[i][-1 - j] = self._pixels[j][i]
        elif rotation == 2:  # 180 degrees
            surface = Surface(self.width, self.height)
            for i in range(self.width):
                for j in range(self.height):
                    surface._pixels[-1 - j][-1 - i] = self._pixels[j][i]
        else:  # -90 degrees
            surface = Surface(self.height, self.width)
            for i in range(self.width):
                for j in range(self.height):
                    surface._pixels[-1 - i][j] = self._pixels[j][i]

        return surface

    def invert(self) -> Surface:
        """Return an independent copy with raised and lowered pixels exchanged.

        Pixel positions and surface dimensions stay the same.
        """
        surface = self.copy()
        for i, row in enumerate(surface._pixels):
            for j, value in enumerate(row):
                surface._pixels[i][j] = not value

        return surface
