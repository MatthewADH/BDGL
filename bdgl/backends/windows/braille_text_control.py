import wx

from bdgl.input.events import InputEvent
from bdgl.input.queue import EventQueue

from .native import NativeMessageHook

BRAILLE_START = 0x2800
BRAILLE_END = 0x28FF

class BrailleTextControl(wx.TextCtrl):
    def __init__(
        self,
        parent: wx.Window,
        cell_count: int,
        event_queue: EventQueue[InputEvent],
    ) -> None:
        if cell_count <= 0:
            raise ValueError("cell_count must be positive")

        self._cell_count = cell_count
        self._event_queue = event_queue

        super().__init__(
            parent,
            value="\u2800" * cell_count,
            style=wx.TE_READONLY,
        )

        self._internal_update = False

        self._native_message_hook = NativeMessageHook(
            self.GetHandle(),
            self._on_native_message,
        )
        self._native_message_hook.install()
        self._next_refresh_position = 1

    def present(self, braille: str) -> None:
        if len(braille) != self._cell_count:
            raise ValueError(f"Expected str of length {self._cell_count}, not {len(braille)}")
        for c in braille:
            if ord(c) < BRAILLE_START or ord(c) > BRAILLE_END:
                raise ValueError(f"{c} is not a braille character")

        self._internal_update = True
        try:
            self.ChangeValue(braille)
            self._refresh_braille()
        finally:
            self._internal_update = False

    def _refresh_braille(self) -> None:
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
        ...

    @property
    def cell_count(self) -> int:
        return self._cell_count