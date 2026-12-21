"""Interactive experiment for testing BDGL cursor routing."""

import argparse
import logging
from pathlib import Path
from time import perf_counter

import wx

from bdgl.backends.windows.braille_text_control import BrailleTextControl
from bdgl.input.events import CursorRoutingEvent, InputEvent
from bdgl.input.queue import EventQueue


BLANK_CELL = "\u2800"
FULL_CELL = "\u28FF"
SINGLE_DOT = "\u2801"

INPUT_POLL_INTERVAL = 10

logger = logging.getLogger(__name__)


class CursorRoutingExperiment(wx.Frame):
    """Test cursor routing by moving a fully raised braille cell."""

    def __init__(
        self,
        cell_count: int,
        refresh_interval: int,
    ) -> None:
        super().__init__(
            None,
            title="BDGL Cursor Routing Experiment",
        )

        self._cell_count = cell_count
        self._refresh_interval = refresh_interval
        self._event_queue = EventQueue[InputEvent]()

        self._selected_cell: int | None = None
        self._event_count = 0
        self._frame_count = 0
        self._pulse = False
        self._start_time = perf_counter()
        self._last_render_time = 0.0

        self._control = BrailleTextControl(
            parent=self,
            cell_count=cell_count,
            event_queue=self._event_queue,
        )

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self._control, 1, wx.EXPAND)
        self.SetSizer(sizer)

        self._timer = wx.Timer(self)

        self.Bind(
            wx.EVT_TIMER,
            self._on_timer,
            self._timer,
        )
        self.Bind(wx.EVT_CLOSE, self._on_close)

        self.Show()
        wx.CallAfter(self._start)

    def _start(self) -> None:
        """Focus the control and begin the experiment."""
        self._control.SetFocus()
        self._render()

        self._timer.Start(INPUT_POLL_INTERVAL)

        logger.info(
            "Experiment started: cells=%d, refresh_interval=%d ms",
            self._cell_count,
            self._refresh_interval,
        )

    def _process_input(self) -> bool:
        """Process queued routing events.

        Returns:
            True if at least one cursor routing event was received.
        """
        routing_received = False

        for event in self._event_queue.drain():
            if isinstance(event, CursorRoutingEvent):
                self._selected_cell = event.cell_index
                self._event_count += 1
                routing_received = True

                logger.info(
                    "Event %d: cell=%d, timestamp=%.6f, "
                    "elapsed=%.6f",
                    self._event_count,
                    event.cell_index,
                    event.timestamp,
                    event.timestamp - self._start_time,
                )

        return routing_received

    def _render(self) -> None:
        """Construct and present the current braille frame."""
        frame = [BLANK_CELL] * self._cell_count

        # In continuous mode, alternate a single dot to ensure
        # the frame contents change between presentations.
        if self._refresh_interval > 0 and self._cell_count > 1:
            pulse_cell = self._cell_count - 1

            if pulse_cell == self._selected_cell:
                pulse_cell = 0

            if self._pulse:
                frame[pulse_cell] = SINGLE_DOT

            self._pulse = not self._pulse

        # Draw the fully raised cell at the last routed position.
        if self._selected_cell is not None:
            frame[self._selected_cell] = FULL_CELL

        self._control.present("".join(frame))

        self._frame_count += 1
        self._last_render_time = perf_counter()

    def _on_timer(self, event: wx.TimerEvent) -> None:
        """Process input and render when necessary."""
        routing_received = self._process_input()

        if self._refresh_interval == 0:
            if routing_received:
                self._render()

            return

        elapsed_ms = (
            perf_counter() - self._last_render_time
        ) * 1000

        if elapsed_ms >= self._refresh_interval:
            self._render()

    def _on_close(self, event: wx.CloseEvent) -> None:
        """Stop the experiment and record summary statistics."""
        self._timer.Stop()
        self._process_input()

        logger.info(
            "Experiment completed: events=%d, frames=%d",
            self._event_count,
            self._frame_count,
        )

        event.Skip()


def main() -> None:
    """Parse experiment settings and launch the application."""
    parser = argparse.ArgumentParser(
        description="BDGL cursor routing experiment"
    )

    parser.add_argument(
        "--cells",
        type=int,
        default=18,
        help="Number of braille display cells",
    )

    parser.add_argument(
        "--refresh-ms",
        type=int,
        default=0,
        help="Continuous refresh interval in ms. Zero for static mode.",
    )

    parser.add_argument(
        "--log",
        type=Path,
        default=Path("cursor_routing.log"),
        help="Path to the experiment log file",
    )

    args = parser.parse_args()

    if args.cells <= 0:
        parser.error("--cells must be positive")

    if args.refresh_ms < 0:
        parser.error("--refresh-ms must be non-negative")

    logging.basicConfig(
        filename=args.log,
        filemode="w",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    app = wx.App(False)

    frame = CursorRoutingExperiment(
        cell_count=args.cells,
        refresh_interval=args.refresh_ms,
    )

    app.MainLoop()


if __name__ == "__main__":
    main()