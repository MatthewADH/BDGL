from dataclasses import dataclass, field
from time import perf_counter
from typing import TypeAlias

@dataclass(frozen=True, slots=True)
class CursorRoutingEvent:
    """Represents a discrete cursor routing button activation.

    Attributes:
        cell_index: Zero-based index of the selected braille cell.
        timestamp: Event detection time in monotonic seconds,
            using the time.perf_counter() clock.
    """

    cell_index: int
    timestamp: float = field(default_factory=perf_counter)

    def __post_init__(self) -> None:
        if self.cell_index < 0:
            raise ValueError("cell_index must be non-negative")

InputEvent: TypeAlias = CursorRoutingEvent