"""Characterize mouse-based braille cursor routing on Windows."""

import argparse
import ctypes
import logging
from pathlib import Path
from time import perf_counter

import wx

from bdgl.backends.windows.braille_text_control import BrailleTextControl
from bdgl.backends.windows.native import EM_SETSEL
from bdgl.input.events import CursorRoutingEvent, InputEvent
from bdgl.input.queue import EventQueue


# Native Windows mouse messages.
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_CAPTURECHANGED = 0x0215

MOUSE_MESSAGES = {
    WM_MOUSEMOVE: "WM_MOUSEMOVE",
    WM_LBUTTONDOWN: "WM_LBUTTONDOWN",
    WM_LBUTTONUP: "WM_LBUTTONUP",
    WM_LBUTTONDBLCLK: "WM_LBUTTONDBLCLK",
}

OBSERVED_MESSAGES = {
    **MOUSE_MESSAGES,
    EM_SETSEL: "EM_SETSEL",
    WM_CAPTURECHANGED: "WM_CAPTURECHANGED",
}

POLL_INTERVAL = 25

logger = logging.getLogger(__name__)


def decode_mouse_position(lparam: int) -> tuple[int, int]:
    """Extract signed client coordinates from a mouse message.

    Windows stores the horizontal coordinate in the lower 16 bits
    of lParam and the vertical coordinate in the upper 16 bits.

    Args:
        lparam: Native mouse message parameter.

    Returns:
        A tuple containing the x and y coordinates.
    """
    x = ctypes.c_int16(lparam & 0xFFFF).value
    y = ctypes.c_int16((lparam >> 16) & 0xFFFF).value

    return x, y


class DiagnosticBrailleTextControl(BrailleTextControl):
    """Extend BrailleTextControl with diagnostic message logging.

    Native and wxPython mouse messages are observed without
    suppressing their normal behavior.
    """

    def __init__(
        self,
        parent: wx.Window,
        cell_count: int,
        event_queue: EventQueue[InputEvent],
        log_mouse_moves: bool = False,
    ) -> None:
        self._diagnostics_ready = False
        self._start_time = perf_counter()
        self._message_count = 0
        self._log_mouse_moves = log_mouse_moves

        super().__init__(
            parent=parent,
            cell_count=cell_count,
            event_queue=event_queue,
        )

        self.Bind(wx.EVT_LEFT_DOWN, self._on_left_down)
        self.Bind(wx.EVT_LEFT_UP, self._on_left_up)
        self.Bind(wx.EVT_LEFT_DCLICK, self._on_left_dclick)

        if log_mouse_moves:
            self.Bind(wx.EVT_MOTION, self._on_mouse_move)

        self._diagnostics_ready = True

    def _elapsed(self) -> float:
        """Return elapsed experiment time in seconds."""
        return perf_counter() - self._start_time

    def _get_hit_test(self, x: int, y: int):
        """Retrieve the text position associated with a point."""
        try:
            return self.HitTestPos(wx.Point(x, y))
        except Exception:
            logger.exception("Hit testing failed")
            return None

    def _log_state(self, label: str) -> None:
        """Record the current insertion point and selection."""
        logger.info(
            "[%.6f] %s caret=%d selection=%s focus=%s",
            self._elapsed(),
            label,
            self.GetInsertionPoint(),
            self.GetSelection(),
            self.HasFocus(),
        )

    def _log_deferred_state(self, message_id: int) -> None:
        """Record state after returning to the GUI event loop.

        This is a deferred observation rather than a guaranteed
        snapshot immediately after native message processing.
        """
        if not self or self.IsBeingDeleted():
            return

        self._log_state(
            f"DEFERRED message={message_id}"
        )

    def _on_native_message(
        self,
        message: int,
        wparam: int,
        lparam: int,
    ) -> None:
        """Log relevant native messages and preserve BDGL behavior."""
        if not self._diagnostics_ready:
            super()._on_native_message(
                message,
                wparam,
                lparam,
            )
            return

        if message not in OBSERVED_MESSAGES:
            super()._on_native_message(
                message,
                wparam,
                lparam,
            )
            return

        if message == WM_MOUSEMOVE and not self._log_mouse_moves:
            return

        elapsed = self._elapsed()

        # Inspect message origin before making additional native
        # calls to retrieve control state.
        cross_thread = (
            self._native_message_hook.is_cross_thread_message()
        )

        self._message_count += 1
        message_id = self._message_count
        message_name = OBSERVED_MESSAGES[message]

        caret = self.GetInsertionPoint()
        selection = self.GetSelection()

        logger.info(
            "[%.6f] NATIVE #%d %s "
            "wparam=%d lparam=%d cross_thread=%s "
            "caret=%d selection=%s focus=%s",
            elapsed,
            message_id,
            message_name,
            wparam,
            lparam,
            cross_thread,
            caret,
            selection,
            self.HasFocus(),
        )

        if message in MOUSE_MESSAGES:
            x, y = decode_mouse_position(lparam)
            hit_test = self._get_hit_test(x, y)

            logger.info(
                "[%.6f] NATIVE #%d coordinates=(%d, %d) "
                "hit_test=%r",
                self._elapsed(),
                message_id,
                x,
                y,
                hit_test,
            )

        # Retain the existing EM_SETSEL routing implementation.
        super()._on_native_message(
            message,
            wparam,
            lparam,
        )

        if message != WM_MOUSEMOVE:
            # Observe selection state after message processing
            # has returned to the application event loop.
            wx.CallAfter(
                self._log_deferred_state,
                message_id,
            )

    def _log_wx_mouse_event(
        self,
        name: str,
        event: wx.MouseEvent,
    ) -> None:
        """Log a wxPython mouse event without consuming it."""
        try:
            position = event.GetPosition()
            x, y = position.x, position.y

            logger.info(
                "[%.6f] WX %s coordinates=(%d, %d) "
                "hit_test=%r caret=%d selection=%s focus=%s",
                self._elapsed(),
                name,
                x,
                y,
                self._get_hit_test(x, y),
                self.GetInsertionPoint(),
                self.GetSelection(),
                self.HasFocus(),
            )
        finally:
            # Preserve normal wxPython and Windows behavior.
            event.Skip()

    def _on_left_down(self, event: wx.MouseEvent) -> None:
        """Observe left mouse button down events."""
        self._log_wx_mouse_event(
            "EVT_LEFT_DOWN",
            event,
        )

    def _on_left_up(self, event: wx.MouseEvent) -> None:
        """Observe left mouse button up events."""
        self._log_wx_mouse_event(
            "EVT_LEFT_UP",
            event,
        )

    def _on_left_dclick(self, event: wx.MouseEvent) -> None:
        """Observe left mouse button double-click events."""
        self._log_wx_mouse_event(
            "EVT_LEFT_DCLICK",
            event,
        )

    def _on_mouse_move(self, event: wx.MouseEvent) -> None:
        """Observe mouse movement events when enabled."""
        self._log_wx_mouse_event(
            "EVT_MOTION",
            event,
        )


class MouseRoutingExperiment(wx.Frame):
    """Interactive application for mouse routing characterization."""

    def __init__(
        self,
        cell_count: int,
        log_mouse_moves: bool,
    ) -> None:
        super().__init__(
            None,
            title="BDGL Mouse Routing Experiment",
        )

        self._cell_count = cell_count
        self._event_queue = EventQueue[InputEvent]()
        self._event_count = 0
        self._marker_count = 0
        self._start_time = perf_counter()
        self._previous_state = None

        self._control = DiagnosticBrailleTextControl(
            parent=self,
            cell_count=cell_count,
            event_queue=self._event_queue,
            log_mouse_moves=log_mouse_moves,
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
        """Present the initial frame and start input polling."""
        self._control.SetFocus()

        # Use a repeating sequence of individual raised dots.
        # The frame remains unchanged throughout the experiment.
        braille = "".join(
            chr(0x2800 + (1 << (index % 8)))
            for index in range(self._cell_count)
        )

        self._control.present(braille)

        self._set_caret(1)

        self._timer.Start(POLL_INTERVAL)

        logger.info(
            "EXPERIMENT STARTED cells=%d",
            self._cell_count,
        )

    def _set_caret(self, position: int) -> None:
        """Move the insertion point to a known cell position."""
        if not 0 <= position < self._cell_count:
            logger.warning(
                "Requested caret position %d is invalid",
                position,
            )
            return

        logger.info(
            "MANUAL CARET CHANGE requested=%d previous=%d "
            "selection=%s",
            position,
            self._control.GetInsertionPoint(),
            self._control.GetSelection(),
        )

        self._control.SetInsertionPoint(position)

        logger.info(
            "MANUAL CARET CHANGE completed caret=%d selection=%s",
            self._control.GetInsertionPoint(),
            self._control.GetSelection(),
        )

    def _on_key(self, event: wx.KeyEvent) -> None:
        """Handle experimental keyboard commands."""
        key = event.GetKeyCode()

        # Preserve system commands such as Alt+F4.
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

        event.Skip()

    def _process_input(self) -> None:
        """Record routing events generated by existing BDGL logic."""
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

    def _on_timer(self, event: wx.TimerEvent) -> None:
        """Poll for BDGL input events and changes in control state."""
        self._process_input()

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

    def _on_close(self, event: wx.CloseEvent) -> None:
        """Stop the experiment and record summary statistics."""
        self._timer.Stop()
        self._process_input()

        logger.info(
            "EXPERIMENT COMPLETED routing_events=%d markers=%d",
            self._event_count,
            self._marker_count,
        )

        event.Skip()


def main() -> None:
    """Parse experiment configuration and launch the application."""
    parser = argparse.ArgumentParser(
        description="BDGL mouse routing characterization"
    )

    parser.add_argument(
        "--cells",
        type=int,
        default=18,
        help="Number of braille display cells",
    )

    parser.add_argument(
        "--log",
        type=Path,
        default=Path("mouse_routing.log"),
        help="Path to the experiment log file",
    )

    parser.add_argument(
        "--log-mouse-moves",
        action="store_true",
        help="Include mouse movement messages in the log",
    )

    args = parser.parse_args()

    if args.cells < 6:
        parser.error(
            "This experiment requires at least six cells"
        )

    logging.basicConfig(
        filename=args.log,
        filemode="w",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    logger.info(
        "wxPython version: %s",
        wx.version(),
    )

    app = wx.App(False)

    frame = MouseRoutingExperiment(
        cell_count=args.cells,
        log_mouse_moves=args.log_mouse_moves,
    )

    app.MainLoop()


if __name__ == "__main__":
    main()