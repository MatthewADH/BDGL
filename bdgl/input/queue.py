from collections import deque
from typing import Generic, TypeVar


T = TypeVar("T")


class EventQueue(Generic[T]):
    """A nonblocking, first-in, first-out (FIFO) event queue.

    Stores events in insertion order until they are retrieved or
    discarded. Duplicate events are preserved, and events are
    returned without modification.

    The queue is independent of specific event types and provides
    static type checking through a generic type parameter.

    This class is intended for single-threaded use. None should
    not be stored as an event because it represents an empty
    queue when returned by pop().
    """

    def __init__(self) -> None:
        """Initialize an empty event queue."""
        self._events: deque[T] = deque()

    def push(self, event: T) -> None:
        """Append an event to the end of the queue.

        Args:
            event: The event to enqueue.
        """
        self._events.append(event)

    def pop(self) -> T | None:
        """Remove and return the oldest pending event.

        Returns:
            The oldest event, or None if the queue is empty.
        """
        if self._events:
            return self._events.popleft()
        return None

    def drain(self) -> list[T]:
        """Remove and return all pending events in insertion order.

        Returns:
            A list of queued events, or an empty list if no
            events are pending.
        """
        events = list(self._events)
        self._events.clear()
        return events

    def clear(self) -> None:
        """Discard all pending events without returning them."""
        self._events.clear()

    def __len__(self) -> int:
        """Return the number of pending events."""
        return len(self._events)