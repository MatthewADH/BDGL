"""BDGL Milestone 0: cursor-routing feasibility experiment (Windows).

Run: python cursor_routing_test.py --cells 18 --interval 500
F6: toggle animation; F7: reset to static frame/caret 1 (zero-based);
F8: mark a trial in the log; Escape: close.
No screen reader settings are changed by this program.
"""

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime
import os
from pathlib import Path
import time

import wx


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=18)
    parser.add_argument("--interval", type=int, default=500,
                        help="Animation interval in milliseconds")
    parser.add_argument("--poll", type=int, default=10,
                        help="Caret polling interval in milliseconds")
    parser.add_argument("--no-hook", action="store_true",
                        help="Disable native Windows caret event logging")
    parser.add_argument("--log", type=Path, default=None)
    args = parser.parse_args()
    if args.cells < 3 or args.interval < 1 or args.poll < 1:
        parser.error("Require at least 3 cells and positive intervals")
    if args.log is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        args.log = Path(f"routing_{timestamp}.txt")
    return args


class CaretEventHook:
    """Observe MSAA caret location notifications from this process only."""

    EVENT_OBJECT_LOCATIONCHANGE = 0x800B
    OBJID_CARET = -8
    WINEVENT_OUTOFCONTEXT = 0

    def __init__(self, hwnd, report):
        self.hwnd = hwnd
        self.report = report
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        callback_type = ctypes.WINFUNCTYPE(
            None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND,
            wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD,
        )
        # Keep a reference to the callback for the lifetime of the hook.
        self.callback = callback_type(self.on_event)
        install = self.user32.SetWinEventHook
        install.argtypes = [
            wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE,
            callback_type, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
        ]
        install.restype = wintypes.HANDLE
        self.user32.UnhookWinEvent.argtypes = [wintypes.HANDLE]
        self.user32.UnhookWinEvent.restype = wintypes.BOOL

        self.handle = install(
            self.EVENT_OBJECT_LOCATIONCHANGE,
            self.EVENT_OBJECT_LOCATIONCHANGE,
            None, self.callback, os.getpid(), 0,
            self.WINEVENT_OUTOFCONTEXT,
        )
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())

    def on_event(self, hook, event, hwnd, object_id, child_id,
                 thread_id, event_time):
        if hwnd == self.hwnd and object_id == self.OBJID_CARET:
            self.report(event_time)

    def close(self):
        if self.handle:
            self.user32.UnhookWinEvent(self.handle)
            self.handle = None


class RoutingTest(wx.Frame):
    def __init__(self, args, log):
        super().__init__(None, title="BDGL Cursor Routing Test",
                         size=(1000, 180))
        self.args = args
        self.log_file = log
        self.start = time.perf_counter()
        self.animating = False
        self.frame_number = 0
        self.trial = 0
        self.writing = False
        self.hook = None
        self.closed = False

        panel = wx.Panel(self)
        self.text = wx.TextCtrl(panel, style=wx.TE_READONLY)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(sizer)

        self.text.Bind(wx.EVT_KEY_DOWN, self.on_key_down)
        self.text.Bind(wx.EVT_KEY_UP, self.on_key_up)
        self.text.Bind(wx.EVT_CHAR, self.on_char)
        self.text.Bind(wx.EVT_LEFT_DOWN, self.on_mouse_down)
        self.text.Bind(wx.EVT_LEFT_UP, self.on_mouse_up)
        self.text.Bind(wx.EVT_TEXT, self.on_text)
        self.text.Bind(wx.EVT_SET_FOCUS, self.on_focus)
        self.text.Bind(wx.EVT_KILL_FOCUS, self.on_blur)
        self.Bind(wx.EVT_CLOSE, self.on_close)

        self.poll_timer = wx.Timer(self)
        self.frame_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.poll, self.poll_timer)
        self.Bind(wx.EVT_TIMER, self.animate, self.frame_timer)

        self.last_caret = 0
        self.reset_static()
        self.Show()
        self.text.SetFocus()
        if not args.no_hook:
            try:
                self.hook = CaretEventHook(
                    self.text.GetHandle(), self.on_native_caret
                )
                self.record("HOOK_ENABLED")
            except OSError as exc:
                self.record("HOOK_UNAVAILABLE", str(exc))
        else:
            self.record("HOOK_DISABLED")
        self.poll_timer.Start(args.poll)
        self.record("READY", f"cells={args.cells}, interval={args.interval}, "
                    f"poll={args.poll}; indices are zero-based")

    def record(self, event, details=""):
        if self.closed:
            return
        elapsed = time.perf_counter() - self.start
        mode = "animated" if self.animating else "static"
        print(f"{elapsed:9.3f}s | {mode:8} | frame={self.frame_number:05} "
              f"| {event:20} | {details}", file=self.log_file)

    def focused(self):
        return self.IsActive() and self.text.HasFocus()

    def set_frame(self, masks, caret):
        self.writing = True
        try:
            value = "".join(chr(0x2800 + mask) for mask in masks)
            self.text.SetValue(value)
            self.text.SetInsertionPoint(caret)
            actual = self.text.GetInsertionPoint()
            self.last_caret = actual
            self.record("APP_CARET", f"requested={caret}, actual={actual}")
        finally:
            self.writing = False

    def reset_static(self):
        self.frame_timer.Stop()
        self.animating = False
        # Raised dot 1 in every cell, with a full cell every fifth cell.
        # No blank end cells, so the complete width is easy to inspect.
        masks = [255 if j % 5 == 0 else 1 for j in range(self.args.cells)]
        self.set_frame(masks, 1)
        self.record("STATIC_RESET", "caret index 1 (physical cell 2)")

    def sample_caret(self, source):
        if not self.focused() or self.writing:
            return
        position = self.text.GetInsertionPoint()
        if position != self.last_caret:
            previous = self.last_caret
            self.last_caret = position
            self.record("EXTERNAL_CARET",
                        f"old={previous}, new={position}, "
                        f"source={source}; origin not yet established")

    def poll(self, event):
        self.sample_caret("poll")

    def animate(self, event):
        if not self.focused():
            return
        # Sample immediately before overwriting the text or caret.
        self.sample_caret("before_frame")
        self.frame_number += 1
        masks = [1] * self.args.cells
        masks[self.frame_number % self.args.cells] = 255
        caret = self.frame_number % 2
        self.set_frame(masks, caret)

    def on_native_caret(self, event_time):
        if self.closed or not self.focused():
            return
        # Windows can deliver notifications asynchronously. The sampled
        # position is current, not necessarily the position at event_time.
        self.record("WIN_CARET_EVENT",
                    f"position_now={self.text.GetInsertionPoint()}, "
                    f"event_tick_ms={event_time}, writing={self.writing}")
        self.sample_caret("native_event")

    def on_key_down(self, event):
        key = event.GetKeyCode()
        self.record("KEY_DOWN", f"keycode={key}, "
                    f"position={self.text.GetInsertionPoint()}")
        if key == wx.WXK_F6:
            if self.animating:
                self.reset_static()
            else:
                self.animating = True
                self.record("ANIMATION_START")
                self.frame_timer.Start(self.args.interval)
        elif key == wx.WXK_F7:
            self.reset_static()
        elif key == wx.WXK_F8:
            self.trial += 1
            self.record("TRIAL_MARKER",
                        f"trial={self.trial}, "
                        f"caret={self.text.GetInsertionPoint()}")
        elif key == wx.WXK_ESCAPE:
            self.Close()
        else:
            event.Skip()

    def on_key_up(self, event):
        self.record("KEY_UP", f"keycode={event.GetKeyCode()}")
        event.Skip()

    def on_char(self, event):
        self.record("CHAR", f"keycode={event.GetKeyCode()}")
        event.Skip()

    def on_mouse_down(self, event):
        self.record("MOUSE_DOWN", f"x={event.GetX()}, y={event.GetY()}")
        event.Skip()

    def on_mouse_up(self, event):
        self.record("MOUSE_UP", f"x={event.GetX()}, y={event.GetY()}")
        event.Skip()

    def on_text(self, event):
        self.record("TEXT_CHANGED", f"writing={self.writing}")
        event.Skip()

    def on_focus(self, event):
        self.last_caret = self.text.GetInsertionPoint()
        self.record("FOCUS_GAINED", f"caret={self.last_caret}")
        event.Skip()

    def on_blur(self, event):
        self.record("FOCUS_LOST")
        event.Skip()

    def on_close(self, event):
        self.poll_timer.Stop()
        self.frame_timer.Stop()
        if self.hook is not None:
            self.hook.close()
        self.record("CLOSED")
        self.closed = True
        event.Skip()


def main():
    args = arguments()
    if os.name != "nt":
        raise SystemExit("This experiment is intended for Windows.")
    print(f"Writing log to {args.log.resolve()}", flush=True)
    print("F6: animation; F7: reset static; F8: mark trial; Escape: close.",
          flush=True)
    with args.log.open("x", encoding="utf-8", buffering=1) as log:
        app = wx.App(False)
        frame = RoutingTest(args, log)
        app.MainLoop()


if __name__ == "__main__":
    main()
