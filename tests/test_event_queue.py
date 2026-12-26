"""Unit tests for BDGL's platform-independent EventQueue."""

import pytest

from bdgl.input.events import CursorRoutingEvent, InputEvent
from bdgl.input.queue import EventQueue


def test_new_queue_is_empty():
    queue = EventQueue[InputEvent]()

    assert len(queue) == 0
    assert not queue


def test_push_increases_length():
    queue = EventQueue[InputEvent]()

    assert queue.push(CursorRoutingEvent(4)) is None
    assert len(queue) == 1
    assert queue

    queue.push(CursorRoutingEvent(9))
    assert len(queue) == 2


def test_pop_returns_oldest_event_and_removes_it():
    queue = EventQueue[InputEvent]()
    first = CursorRoutingEvent(4)
    second = CursorRoutingEvent(9)

    queue.push(first)
    queue.push(second)

    assert queue.pop() is first
    assert len(queue) == 1
    assert queue.pop() is second
    assert len(queue) == 0
    assert not queue


def test_pop_empty_queue():
    queue = EventQueue[InputEvent]()

    assert queue.pop() is None
    assert len(queue) == 0


def test_fifo_order():
    queue = EventQueue[InputEvent]()
    events = [CursorRoutingEvent(index) for index in [4, 9, 1, 17]]

    for event in events:
        queue.push(event)

    for event in events:
        assert queue.pop() is event

    assert queue.pop() is None


def test_duplicate_events_are_preserved():
    queue = EventQueue[InputEvent]()
    first = CursorRoutingEvent(4, timestamp=10.5)
    second = CursorRoutingEvent(4, timestamp=10.5)

    queue.push(first)
    queue.push(second)

    assert len(queue) == 2
    assert queue.pop() is first
    assert queue.pop() is second


def test_same_object_can_be_queued_twice():
    queue = EventQueue[InputEvent]()
    event = CursorRoutingEvent(4)

    queue.push(event)
    queue.push(event)

    assert len(queue) == 2
    assert queue.pop() is event
    assert queue.pop() is event


def test_events_are_not_sorted_by_timestamp():
    queue = EventQueue[InputEvent]()
    first = CursorRoutingEvent(4, timestamp=30.0)
    second = CursorRoutingEvent(9, timestamp=10.0)
    third = CursorRoutingEvent(1, timestamp=20.0)

    for event in (first, second, third):
        queue.push(event)

    assert queue.pop() is first
    assert queue.pop() is second
    assert queue.pop() is third


def test_drain_returns_all_events_in_order_and_empties_queue():
    queue = EventQueue[InputEvent]()
    events = [CursorRoutingEvent(4), CursorRoutingEvent(9)]

    for event in events:
        queue.push(event)

    drained = queue.drain()

    assert isinstance(drained, list)
    assert len(drained) == len(events)
    for actual, expected in zip(drained, events):
        assert actual is expected

    assert len(queue) == 0
    assert queue.pop() is None
    assert queue.drain() == []


def test_drain_empty_queue():
    queue = EventQueue[InputEvent]()

    assert queue.drain() == []


def test_clear():
    queue = EventQueue[InputEvent]()
    queue.push(CursorRoutingEvent(4))
    queue.push(CursorRoutingEvent(9))

    assert queue.clear() is None
    assert len(queue) == 0
    assert queue.pop() is None


def test_clear_empty_queue():
    queue = EventQueue[InputEvent]()

    assert queue.clear() is None
    assert len(queue) == 0


@pytest.mark.parametrize("operation", ["pop", "drain", "clear"])
def test_queue_can_be_reused(operation):
    queue = EventQueue[InputEvent]()
    queue.push(CursorRoutingEvent(4))

    getattr(queue, operation)()
    assert len(queue) == 0

    new_event = CursorRoutingEvent(9)
    queue.push(new_event)

    assert len(queue) == 1
    assert queue.pop() is new_event


def test_queue_instances_are_independent():
    first = EventQueue[InputEvent]()
    second = EventQueue[InputEvent]()

    first.push(CursorRoutingEvent(4))

    assert len(first) == 1
    assert len(second) == 0


def test_generic_queue_accepts_other_object_types():
    queue = EventQueue[str]()
    queue.push("first")
    queue.push("second")

    assert queue.drain() == ["first", "second"]
    assert len(queue) == 0
