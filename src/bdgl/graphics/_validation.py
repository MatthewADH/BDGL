"""Internal helpers for validating parameters"""


def _validate_dimension(name: str, value: object, *, minimum: int = 1) -> None:
    """Require a  integer dimension, excluding booleans, at least minimum."""
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def _validate_pair_shape(pair: tuple[int, int]) -> None:
    """Require a two-element tuple, including named tuples."""
    if not isinstance(pair, tuple):
        raise TypeError(f"{type(pair)} is not a tuple")
    if len(pair) != 2:
        raise TypeError(f"pair must be a tuple of length 2, not {len(pair)}")


def _validate_integer_pair(x: int, y: int) -> None:
    """Require built-in integer for both coordinate values."""
    if type(x) is not int:
        raise TypeError(f"Expected x to be int, got {type(x).__name__}")
    if type(y) is not int:
        raise TypeError(f"Expected y to be int, got {type(y).__name__}")


def _validate_integer(num: object) -> None:
    """Require built-in integer."""
    if type(num) != int:
        raise TypeError(f"Expected an int, got {type(num).__name__}")
