"""Internal helpers for validating parameters"""


def _validate_dimension(name: str, value: int, *, minimum: int = 1) -> None:
    """Require a positive integer dimension, excluding booleans."""
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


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
