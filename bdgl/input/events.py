from dataclasses import dataclass, field
from time import perf_counter


@dataclass(frozen=True)
class CursorRoutingEvent:
    cell_index: int
    timestamp: float = field(default_factory=perf_counter)

    def __post_init__(self):
        if self.cell_index < 0:
            raise ValueError("cell_index must be non-negative")