"""Test suppression of default text control mouse behavior."""

import argparse
import logging
from pathlib import Path
from time import perf_counter

import wx

from bdgl.input.events import CursorRoutingEvent, InputEvent
from bdgl.input.queue import EventQueue

from .mouse_routing import DiagnosticBrailleTextControl


POLL_INTERVAL = 10

logger = logging.getLogger(__name__)


class SuppressedMouseTextControl(DiagnosticBrailleTextControl):
    """Observe and consume mouse events without default processing."""

    def __init__(
        self,
        parent: wx.Window,
        cell_count: int,
        event_queue: EventQueue[InputEvent],
    ) -> None:
        self._mouse_event_count = 0
        self._routing_candidate_count = 0

        super().__init__(
            parent=parent,
            cell_count=cell_count,
            event_queue=event_queue,
            log_mouse_moves=False,
        )

        # Left mouse events are already bound by
        # DiagnosticBrailleTextControl.
        #
        # Its handlers call our overridden _log_wx_mouse_event
        # method, which consumes the events.

        additional_events = (
            (wx.EVT_RIGHT_DOWN, "EVT_RIGHT_DOWN"),
            (wx.EVT_RIGHT_UP, "EVT_RIGHT_UP"),
            (wx.EVT_RIGHT_DCLICK, "EVT_RIGHT_DCLICK"),
            (wx.EVT_MIDDLE_DOWN, "EVT_MIDDLE_DOWN"),
            (wx.EVT_MIDDLE_UP, "EVT_MIDDLE_UP"),
            (wx.EVT_MIDDLE_DCLICK, "EVT_MIDDLE_DCLICK"),
            (wx.EVT_MOUSEWHEEL, "EVT_MOUSEWHEEL"),
        )

        for binder, name in additional_events:
            self.Bind(
                binder,
                lambda event, name=name:
                    self._log_wx_mouse_event(name, event),
            )

        self.Bind(wx.EVT_MOTION, self._on_motion)
        self.Bind(wx.EVT_CONTEXT_MENU, self._on_context_menu)

    def _log_wx_mouse_event(
        self,
        name: str,
        event: wx.MouseEvent,
    ) -> None:
        """Observe and consume a wxPython mouse event.

        Unlike the parent implementation, this method does not
        call event.Skip(), preventing normal event processing.
        """
        self._mouse_event_count += 1

        position = event.GetPosition()
        hit_test = self._get_hit_test(
            position.x,
            position.y,
        )

        logger.info(
            "[%.6f] CONSUMED %s coordinates=(%d, %d) "
            "hit_test=%r caret=%d selection=%s focus=%s",
            self._elapsed(),
            name,
            position.x,
            position.y,
            hit_test,
            self.GetInsertionPoint(),
            self.GetSelection(),
            self.HasFocus(),
        )

        # Preserve click-to-focus behavior without allowing
        # the text control to move its insertion point.
        if name == "EVT_LEFT_DOWN" and not self.HasFocus():
            frame = wx.GetTopLevelParent(self)

            if frame.IsActive():
                self.SetFocus()

                logger.info(
                    "Mouse focus requested focus=%s",
                    self.HasFocus(),
                )

        # Identify potential mouse-based routing events.
        if name == "EVT_LEFT_UP":
            self._process_routing_candidate(hit_test)

        # Intentionally do not call event.Skip().

    def _process_routing_candidate(self, hit_test) -> None:
        """Validate and log a potential cursor routing event.

        Events are logged rather than added to the event queue.
        Production mouse-based routing will be implemented later.
        """
        if hit_test is None:
            logger.info("MOUSE CANDIDATE rejected: no hit test")
            return

        result, position = hit_test

        if not self.HasFocus():
            logger.info("MOUSE CANDIDATE rejected: no focus")
            return

        if result != wx.TE_HT_ON_TEXT:
            logger.info(
                "MOUSE CANDIDATE rejected: hit result=%s",
                result,
            )
            return

        if not 0 <= position < self.cell_count:
            logger.info(
                "MOUSE CANDIDATE rejected: position=%d",
                position,
            )
            return

        self._routing_candidate_count += 1

        logger.info(
            "[%.6f] MOUSE CANDIDATE #%d cell=%d",
            self._elapsed(),
            self._routing_candidate_count,
            position,
        )

    def _on_motion(self, event: wx.MouseEvent) -> None:
        """Suppress mouse motion and potential drag selection."""
        if event.Dragging():
            self._log_wx_mouse_event(
                "EVT_MOTION_DRAGGING",
                event,
            )

        # Intentionally consume motion without logging every
        # ordinary mouse movement.

    def _on_context_menu(
        self,
        event: wx.ContextMenuEvent,
    ) -> None:
        """Suppress the default text control context menu."""
        logger.info("CONSUMED EVT_CONTEXT_MENU")

        # Intentionally do not call event.Skip().

    @property
    def mouse_event_count(self) -> int:
        """Return the number of recorded mouse events."""
        return self._mouse_event_count

    @property
    def routing_candidate_count(self) -> int:
        """Return the number of valid mouse routing candidates."""
        return self._routing_candidate_count


class MouseSuppressionExperiment(wx.Frame):
    """Test mouse event suppression during braille presentation."""

    def __init__(
        self,
        cell_count: int,
        refresh_interval: int,
    ) -> None:
        super().__init__(
            None,
            title="BDGL Mouse Suppression Experiment",
        )

        self._cell_count = cell_count
        self._refresh_interval = refresh_interval
        self._event_queue = EventQueue[InputEvent]()

        self._start_time = perf_counter()
        self._last_render_time = 0.0
        self._previous_state = None

        self._frame_count = 0
        self._event_count = 0
        self._marker_count = 0
        self._pulse = False

        self._control = SuppressedMouseTextControl(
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
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)

        self.Show()
        wx.CallAfter(self._start)

    def _start(self) -> None:
        """Initialize presentation and begin the experiment."""
        self._control.SetFocus()
        self._render()
        self._set_caret(1)

        self._timer.Start(POLL_INTERVAL)

        logger.info(
            "EXPERIMENT STARTED cells=%d refresh_interval=%d",
            self._cell_count,
            self._refresh_interval,
        )

    def _render(self) -> None:
        """Present a braille frame to the text control."""
        frame = [
            chr(0x2800 + (1 << (index % 8)))
            for index in range(self._cell_count)
        ]

        # Toggle the final cell during continuous rendering
        # to make presentation changes tactilely observable.
        if self._refresh_interval > 0:
            if self._pulse:
                frame[-1] = "\u28FF"

            self._pulse = not self._pulse

        self._control.present("".join(frame))

        self._frame_count += 1
        self._last_render_time = perf_counter()

        logger.info(
            "FRAME #%d caret=%d selection=%s focus=%s",
            self._frame_count,
            self._control.GetInsertionPoint(),
            self._control.GetSelection(),
            self._control.HasFocus(),
        )

    def _set_caret(self, position: int) -> None:
        """Move the insertion point to a known position."""
        logger.info(
            "MANUAL CARET CHANGE requested=%d previous=%d",
            position,
            self._control.GetInsertionPoint(),
        )

        self._control.SetInsertionPoint(position)

        logger.info(
            "MANUAL CARET CHANGE completed caret=%d selection=%s",
            self._control.GetInsertionPoint(),
            self._control.GetSelection(),
        )

    def _on_key(self, event: wx.KeyEvent) -> None:
        """Handle experimental function key commands.

        All other keyboard events retain their normal behavior.
        """
        if (
            event.AltDown()
            or event.ControlDown()
            or event.ShiftDown()
        ):
            event.Skip()
            return

        positions = {
            wx.WXK_F1: 1,
            wx.WXK_F2: 2,
            wx.WXK_F3: 5,
            wx.WXK_F4: 0,
            wx.WXK_F5: self._cell_count - 1,
        }

        key = event.GetKeyCode()

        if key in positions:
            self._set_caret(positions[key])
            return

        if key == wx.WXK_F6:
            self._marker_count += 1

            logger.info(
                "========== MARKER %d ==========",
                self._marker_count,
            )
            return

        # No keyboard input suppression.
        event.Skip()

    def _process_input(self) -> None:
        """Record existing EM_SETSEL cursor routing events."""
        for event in self._event_queue.drain():
            if isinstance(event, CursorRoutingEvent):
                self._event_count += 1

                logger.info(
                    "BDGL EVENT #%d cell=%d "
                    "timestamp=%.6f elapsed=%.6f",
                    self._event_count,
                    event.cell_index,
                    event.timestamp,
                    event.timestamp - self._start_time,
                )

    def _observe_state(self) -> None:
        """Log changes to the insertion point, selection, or focus."""
        state = (
            self._control.GetInsertionPoint(),
            self._control.GetSelection(),
            self._control.HasFocus(),
        )

        if state != self._previous_state:
            logger.info(
                "STATE CHANGE caret=%d selection=%s focus=%s",
                *state,
            )

            self._previous_state = state

    def _on_timer(self, event: wx.TimerEvent) -> None:
        """Process input, observe state, and render if necessary."""
        self._process_input()
        self._observe_state()

        if self._refresh_interval == 0:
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
        self._observe_state()

        logger.info(
            "EXPERIMENT COMPLETED "
            "selection_routing_events=%d "
            "mouse_routing_candidates=%d "
            "mouse_events=%d frames=%d markers=%d",
            self._event_count,
            self._control.routing_candidate_count,
            self._control.mouse_event_count,
            self._frame_count,
            self._marker_count,
        )

        event.Skip()


def main() -> None:
    """Parse configuration and launch the experiment."""
    parser = argparse.ArgumentParser(
        description="BDGL mouse suppression experiment"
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
        help="Continuous refresh interval. Zero for static mode.",
    )

    parser.add_argument(
        "--log",
        type=Path,
        default=Path("mouse_suppression.log"),
        help="Path to the experiment log file",
    )

    args = parser.parse_args()

    if args.cells < 6:
        parser.error(
            "This experiment requires at least six cells"
        )

    if args.refresh_ms < 0:
        parser.error(
            "--refresh-ms must be non-negative"
        )

    logging.basicConfig(
        filename=args.log,
        filemode="w",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    logger.info("wxPython version: %s", wx.version())

    app = wx.App(False)

    frame = MouseSuppressionExperiment(
        cell_count=args.cells,
        refresh_interval=args.refresh_ms,
    )

    app.MainLoop()


if __name__ == "__main__":
    main()