"""Windows braille presentation and input handling through wxPython."""

import wx

from bdgl.input.events import CursorRoutingEvent, InputEvent
from bdgl.input.queue import EventQueue

from .native import EM_SETSEL, NativeMessageHook


# Unicode Braille Patterns block, containing all 256 possible
# combinations of an eight-dot braille cell.
BRAILLE_START = 0x2800
BRAILLE_END = 0x28FF


class BrailleTextControl(wx.TextCtrl):
    """Present braille graphics and capture braille display input.

    Uses a read-only Windows text control to present Unicode braille
    patterns through the active screen reader. Each character in
    the control corresponds to one physical braille display cell.

    Insertion point movement is used to encourage the screen reader
    to refresh the braille display without generating speech.

    Native Windows messages are observed to detect cursor routing
    requests and convert them into library input events. Cross-thread
    selection messages are used to distinguish potential cursor
    routing requests from locally generated selection changes.

    The control does not directly communicate with braille display
    hardware or screen reader APIs.

    All control operations must occur on the GUI thread.
    """

    def __init__(
        self,
        parent: wx.Window,
        cell_count: int,
        event_queue: EventQueue[InputEvent],
    ) -> None:
        """Initialize a braille text control.

        The control is initially populated with blank braille cells.
        A native message hook is installed to observe input-related
        Windows messages.

        Args:
            parent: Parent wxPython window.
            cell_count: Number of braille cells available for
                presentation.
            event_queue: Queue into which generated input events
                are placed.

        Raises:
            ValueError: If cell_count is not positive.
            OSError: If the native message hook cannot be installed.
        """
        if cell_count <= 0:
            raise ValueError("cell_count must be positive")

        self._cell_count = cell_count
        self._event_queue = event_queue
        self._next_refresh_position = 1

        super().__init__(
            parent,
            value="\u2800" * cell_count,
            style=wx.TE_READONLY,
        )

        self._native_message_hook = NativeMessageHook(
            self.GetHandle(),
            self._on_native_message,
        )
        self._native_message_hook.install()

    def present(self, braille: str) -> None:
        """Present a complete frame of Unicode braille patterns.

        Replace the contents of the text control and request a
        braille display refresh where supported.

        The supplied string must contain exactly one Unicode
        braille character per configured display cell. All 256
        eight-dot braille patterns, including the blank pattern,
        are supported.

        The frame is validated in its entirety before the contents
        of the control are modified.

        Args:
            braille: Unicode braille string representing the
                complete display frame.

        Raises:
            ValueError: If the string length does not match
                cell_count or contains a character outside the
                Unicode Braille Patterns block.
        """
        if len(braille) != self._cell_count:
            raise ValueError(
                f"Expected str of length {self._cell_count}, "
                f"not {len(braille)}"
            )

        for character in braille:
            if not BRAILLE_START <= ord(character) <= BRAILLE_END:
                raise ValueError(
                    f"U+{ord(character):04X} is not a braille character"
                )

        self.ChangeValue(braille)
        self._refresh_braille()

    def _refresh_braille(self) -> None:
        """Request a screen reader braille display refresh.

        Alternate the insertion point between character positions
        1 and 2 to encourage the screen reader to update its
        braille presentation without generating speech.

        Forced refreshes are skipped when the control does not
        have focus or contains fewer than three braille cells.

        The insertion point sequence is advanced only when a
        refresh is attempted.

        Actual display refresh behavior is dependent on the
        active screen reader.
        """
        if not self.HasFocus():
            return

        if self._cell_count < 3:
            return

        self.SetInsertionPoint(self._next_refresh_position)

        self._next_refresh_position = (
            2 if self._next_refresh_position == 1 else 1
        )

    def _on_native_message(
        self,
        message: int,
        wparam: int,
        lparam: int,
    ) -> None:
        """Observe native Windows messages for cursor routing input.

        A selection message is interpreted as a cursor routing
        request when all of the following conditions are satisfied:

        - The message is EM_SETSEL.
        - The message was sent from another thread.
        - The selection start and end positions are equal.
        - The selection position corresponds to a valid braille cell.

        Valid requests generate individual CursorRoutingEvent
        instances, including repeated requests to the same cell.

        Locally generated selection messages, unrelated messages,
        and invalid selection positions are ignored.

        Cross-thread message origin is used as a heuristic and
        does not guarantee that the sender is a screen reader.

        This method observes messages without consuming or
        modifying them.

        Args:
            message: Native Windows message identifier.
            wparam: Message-specific unsigned parameter. For
                EM_SETSEL, the starting selection position.
            lparam: Message-specific signed parameter. For
                EM_SETSEL, the ending selection position.
        """
        if message != EM_SETSEL:
            return

        if not self._native_message_hook.is_cross_thread_message():
            return

        if wparam != lparam:
            return

        if not 0 <= wparam < self._cell_count:
            return

        self._event_queue.push(CursorRoutingEvent(wparam))

    @property
    def cell_count(self) -> int:
        """Return the configured number of braille display cells."""
        return self._cell_count