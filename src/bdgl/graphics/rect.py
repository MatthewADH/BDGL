"""Define rectangular regions in pixel coordinates."""

from dataclasses import dataclass

from ._validation import (
    _validate_dimension,
    _validate_integer,
    _validate_integer_pair,
    _validate_pair_shape,
)


@dataclass(slots=True)
class Rect:
    """A mutable rectangle defined by its top-left corner and size.

    Coordinates increase to the right and downward. The left and top
    edges are inclusive; the right and bottom edges are exclusive.

    Assigning to an edge moves the rectangle without resizing it.
    Changing its dimensions keeps the top-left corner fixed. A rectangle
    with zero width or height is empty.

    All coordinates and dimensions must be built-in integers. Booleans
    are invalid. Coordinates may be negative, but dimensions may not.

    Attributes:
        x: Horizontal coordinate of the left edge.
        y: Vertical coordinate of the top edge.
        width: Number of pixel columns, at least zero.
        height: Number of pixel rows, at least zero.

    Examples:
        >>> paddle = Rect(0, 0, 4, 2)
        >>> paddle.right = 36
        >>> paddle.top_left
        (32, 0)
        >>> paddle.size = (6, 2)
        >>> paddle.right
        38
    """

    x: int
    y: int
    width: int
    height: int

    def __setattr__(self, name: str, value: object) -> None:
        """Validate stored fields and allow assignments to property setters.

        Raises:
            TypeError: A coordinate or dimension is not a built-in int.
            ValueError: A dimension is negative.
        """
        if name == "x" or name == "y":
            _validate_integer(value)
        elif name == "width" or name == "height":
            _validate_dimension(name, value, minimum=0)

        object.__setattr__(self, name, value)

    @property
    def left(self) -> int:
        """Return the inclusive left edge, equal to x."""
        return self.x

    @left.setter
    def left(self, value: int) -> None:
        """Move the left edge to value without resizing."""
        self.x = value

    @property
    def top(self) -> int:
        """Return the inclusive top edge, equal to y."""
        return self.y

    @top.setter
    def top(self, value: int) -> None:
        """Move the top edge to value without resizing."""
        self.y = value

    @property
    def right(self) -> int:
        """Return the exclusive right edge, one column past the rectangle."""
        return self.x + self.width

    @right.setter
    def right(self, value: int) -> None:
        """Move the right edge to value without resizing."""
        _validate_integer(value)
        self.x = value - self.width

    @property
    def bottom(self) -> int:
        """Return the exclusive bottom edge, one row past the rectangle."""
        return self.y + self.height

    @bottom.setter
    def bottom(self, value: int) -> None:
        """Move the bottom edge to value without resizing."""
        _validate_integer(value)
        self.y = value - self.height

    @property
    def top_left(self) -> tuple[int, int]:
        """Return the position as an (x, y) tuple."""
        return (self.x, self.y)

    @top_left.setter
    def top_left(self, value: tuple[int, int]) -> None:
        """Move the rectangle, validating both coordinates before changing either."""
        _validate_pair_shape(value)
        x, y = value
        _validate_integer_pair(x, y)
        self.x = value[0]
        self.y = value[1]

    @property
    def size(self) -> tuple[int, int]:
        """Return the dimensions as a (width, height) tuple."""
        return (self.width, self.height)

    @size.setter
    def size(self, value: tuple[int, int]) -> None:
        """Resize the rectangle, validating both dimensions before changing either."""
        _validate_pair_shape(value)
        width, height = value
        _validate_dimension("width", width, minimum=0)
        _validate_dimension("height", height, minimum=0)
        self.width = value[0]
        self.height = value[1]
