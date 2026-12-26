"""Unit tests for CursorRoutingEvent."""

from dataclasses import FrozenInstanceError
from time import perf_counter

import pytest

from bdgl.input.events import CursorRoutingEvent


@pytest.mark.parametrize("cell_index", [0, 4, 17, 1000])
def test_valid_cell_index(cell_index):
    event = CursorRoutingEvent(cell_index=cell_index)

    assert event.cell_index == cell_index


@pytest.mark.parametrize("cell_index", [-1, -10])
def test_negative_cell_index(cell_index):
    with pytest.raises(ValueError):
        CursorRoutingEvent(cell_index=cell_index)


def test_automatic_timestamp():
    before = perf_counter()
    event = CursorRoutingEvent(cell_index=4)
    after = perf_counter()

    assert isinstance(event.timestamp, float)
    assert before <= event.timestamp <= after


def test_explicit_timestamp():
    event = CursorRoutingEvent(cell_index=4, timestamp=10.5)

    assert event.timestamp == 10.5


def test_immutable_cell_index():
    event = CursorRoutingEvent(cell_index=4)

    with pytest.raises(FrozenInstanceError):
        event.cell_index = 5


def test_immutable_timestamp():
    event = CursorRoutingEvent(cell_index=4)

    with pytest.raises(FrozenInstanceError):
        event.timestamp = 10.5


def test_repeated_routing_creates_separate_events():
    first = CursorRoutingEvent(cell_index=4, timestamp=10.5)
    second = CursorRoutingEvent(cell_index=4, timestamp=10.5)

    assert first.cell_index == second.cell_index
    assert first is not second
