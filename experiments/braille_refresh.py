import argparse
import wx

from bdgl.backends.windows.braille_text_control import (
    BrailleTextControl,
)
from bdgl.input.events import InputEvent
from bdgl.input.queue import EventQueue


BLANK_CELL = "\u2800"
FULL_CELL = "\u28ff"


class ExperimentFrame(wx.Frame):
    def __init__(
        self,
        cell_count: int,
        interval: int,
    ) -> None:
        super().__init__(
            None,
            title="BDGL Braille Refresh Experiment",
            size=(800, 200),
        )

        self._cell_count = cell_count
        self._interval = interval
        self._position = 2

        self._queue = EventQueue[InputEvent]()

        self._control = BrailleTextControl(
            parent=self,
            cell_count=cell_count,
            event_queue=self._queue,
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
        self._control.SetFocus()
        self._control.SetInsertionPoint(0)

        self._timer.Start(self._interval)

    def _on_timer(self, event: wx.TimerEvent) -> None:
        cells = [BLANK_CELL] * self._cell_count
        cells[self._position] = FULL_CELL

        self._control.present("".join(cells))

        self._position += 1

        if self._position >= self._cell_count:
            self._position = 2

    def _on_key(self, event: wx.KeyEvent) -> None:
        key = event.GetKeyCode()

        intervals = {
            wx.WXK_F1: 1000,
            wx.WXK_F2: 500,
            wx.WXK_F3: 250,
            wx.WXK_F4: 100,
            wx.WXK_F5: 50,
            wx.WXK_F6: 25,
        }

        if key in intervals:
            self._interval = intervals[key]
            self._timer.Start(self._interval)

        elif key == wx.WXK_SPACE:
            if self._timer.IsRunning():
                self._timer.Stop()
            else:
                self._timer.Start(self._interval)

        elif key == wx.WXK_ESCAPE:
            self.Close()

        else:
            event.Skip()

    def _on_close(self, event: wx.CloseEvent) -> None:
        self._timer.Stop()
        event.Skip()


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--cells",
        type=int,
        default=18,
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=1000,
    )

    args = parser.parse_args()

    if args.cells < 3:
        parser.error(
            "The experiment requires at least three cells."
        )

    if args.interval <= 0:
        parser.error(
            "The refresh interval must be positive."
        )

    app = wx.App(False)

    frame = ExperimentFrame(
        cell_count=args.cells,
        interval=args.interval,
    )

    app.MainLoop()


if __name__ == "__main__":
    main()