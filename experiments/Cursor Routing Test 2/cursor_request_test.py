"""BDGL milestone 0: native cursor-routing request test (Windows).

Run: python cursor_request_test.py --cells 18 --reader JAWS
F6: positive control (send same-position and different-position EM_SETSEL).
F7: reset caret to index 1 (physical cell 2).
F8: mark a trial. Escape: close.
Use --all-messages for a second, more verbose diagnostic if needed.
All positions in the log are zero-based. No screen reader settings are changed.
"""

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime
import os
from pathlib import Path
import time


EM_GETSEL = 0x00B0
EM_SETSEL = 0x00B1
EM_EXGETSEL = 0x0434
EM_EXSETSEL = 0x0437
WM_NCDESTROY = 0x0082

MESSAGES = {
    0x0007: "WM_SETFOCUS",
    0x0008: "WM_KILLFOCUS",
    0x000C: "WM_SETTEXT",
    0x003D: "WM_GETOBJECT",
    EM_GETSEL: "EM_GETSEL",
    EM_SETSEL: "EM_SETSEL",
    0x00B7: "EM_SCROLLCARET",
    0x00C2: "EM_REPLACESEL",
    EM_EXGETSEL: "EM_EXGETSEL",
    EM_EXSETSEL: "EM_EXSETSEL",
    0x0100: "WM_KEYDOWN",
    0x0101: "WM_KEYUP",
    0x0102: "WM_CHAR",
    0x0104: "WM_SYSKEYDOWN",
    0x0105: "WM_SYSKEYUP",
    0x0201: "WM_LBUTTONDOWN",
    0x0202: "WM_LBUTTONUP",
    0x0203: "WM_LBUTTONDBLCLK",
    0x0204: "WM_RBUTTONDOWN",
    0x0205: "WM_RBUTTONUP",
}
# Sample only around selection-setting messages. Other messages are observed
# without making additional queries into the control.
SELECTION_REQUESTS = {EM_SETSEL, EM_EXSETSEL}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=18)
    parser.add_argument("--reader", default="unspecified",
                        help="Screen reader/version, used in the log")
    parser.add_argument("--poll", type=int, default=50,
                        help="Selection polling interval in ms")
    parser.add_argument("--all-messages", action="store_true",
                        help="Log even messages not in the diagnostic list")
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    if args.cells < 5 or args.poll < 1:
        parser.error("Require at least 5 cells and positive polling interval")
    if args.log is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        args.log = Path(f"cursor_request_{stamp}.txt")
    return args


class NativeMonitor:
    """Subclass only our own text control, preserving its normal processing."""

    def __init__(self, control, report, all_messages):
        self.control = control
        self.hwnd = control.GetHandle()
        self.report = report
        self.all_messages = all_messages
        self.origin = "unclassified"
        self.sampling = False
        self.active = False
        self.sequence = 0

        self.comctl32 = ctypes.WinDLL("comctl32", use_last_error=True)
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)

        # WPARAM / UINT_PTR / DWORD_PTR are unsigned pointer-sized values;
        # LPARAM and LRESULT are signed pointer-sized values.
        uint_ptr = ctypes.c_size_t
        int_ptr = ctypes.c_ssize_t
        callback_type = ctypes.WINFUNCTYPE(
            int_ptr, wintypes.HWND, wintypes.UINT, uint_ptr, int_ptr,
            uint_ptr, uint_ptr,
        )
        self.callback = callback_type(self.on_message)
        self.install = self.comctl32.SetWindowSubclass
        self.install.argtypes = [
            wintypes.HWND, callback_type, uint_ptr, uint_ptr,
        ]
        self.install.restype = wintypes.BOOL
        self.remove = self.comctl32.RemoveWindowSubclass
        self.remove.argtypes = [wintypes.HWND, callback_type, uint_ptr]
        self.remove.restype = wintypes.BOOL
        self.forward = self.comctl32.DefSubclassProc
        self.forward.argtypes = [
            wintypes.HWND, wintypes.UINT, uint_ptr, int_ptr,
        ]
        self.forward.restype = int_ptr
        self.send = self.user32.SendMessageW
        self.send.argtypes = [
            wintypes.HWND, wintypes.UINT, uint_ptr, int_ptr,
        ]
        self.send.restype = int_ptr

        get_class = self.user32.GetClassNameW
        get_class.argtypes = [
            wintypes.HWND, wintypes.LPWSTR, ctypes.c_int,
        ]
        get_class.restype = ctypes.c_int
        buffer = ctypes.create_unicode_buffer(256)
        if not get_class(self.hwnd, buffer, len(buffer)):
            raise ctypes.WinError(ctypes.get_last_error())
        self.class_name = buffer.value

        # This is called on the wx GUI thread, which owns the HWND.
        if not self.install(self.hwnd, self.callback, 1, 0):
            raise OSError("SetWindowSubclass failed")
        self.active = True

    def selection(self):
        # GetSelection may itself send EM_GETSEL. Do not log or recursively
        # sample our own query. Restore the previous state on exit.
        previous = self.sampling
        self.sampling = True
        try:
            return tuple(self.control.GetSelection())
        finally:
            self.sampling = previous

    def on_message(self, hwnd, msg, wparam, lparam, subclass_id, ref_data):
        if msg == WM_NCDESTROY:
            # Fallback cleanup if the control is destroyed unexpectedly.
            self.close()
            return self.forward(hwnd, msg, wparam, lparam)

        if self.sampling or not self.active:
            return self.forward(hwnd, msg, wparam, lparam)
        if msg not in MESSAGES and not self.all_messages:
            return self.forward(hwnd, msg, wparam, lparam)

        self.sequence += 1
        seq = self.sequence
        origin = self.origin
        name = MESSAGES.get(msg, f"MSG_0x{msg:04X}")
        is_request = msg in SELECTION_REQUESTS
        before = None
        try:
            if is_request:
                before = self.selection()
            details = (f"id={seq} {name} (0x{msg:04X}) "
                       f"wParam={wparam:#x} lParam={lparam:#x} "
                       f"origin={origin}")
            if msg == EM_SETSEL:
                # EM_SETSEL positions are signed integers (e.g. -1).
                start = ctypes.c_int32(wparam).value
                end = ctypes.c_int32(lparam).value
                details += f" requested=({start}, {end})"
            if msg == EM_EXSETSEL:
                # lParam is a CHARRANGE pointer. Do not dereference an
                # arbitrary incoming process-supplied pointer in Python.
                details += " requested_range_pointer_not_dereferenced"
            if is_request:
                details += f" before={before}"
            self.report("NATIVE_IN", details)
        except Exception as exc:
            self.report_error(exc)

        # Always forward each incoming message exactly once.
        result = self.forward(hwnd, msg, wparam, lparam)

        if is_request and self.active:
            try:
                after = self.selection()
                changed = "unknown" if before is None else after != before
                self.report("NATIVE_OUT",
                            f"id={seq} {name} origin={origin} "
                            f"after={after} changed={changed}")
            except Exception as exc:
                self.report_error(exc)
        return result

    def report_error(self, exc):
        # Never let a diagnostic exception escape a ctypes window callback.
        try:
            self.report("MONITOR_ERROR", repr(exc))
        except Exception:
            pass

    def close(self):
        if self.active:
            if self.remove(self.hwnd, self.callback, 1):
                self.active = False
            else:
                self.report_error(OSError("RemoveWindowSubclass failed"))


def main():
    args = parse_args()
    if os.name != "nt":
        raise SystemExit("This experiment is intended for Windows.")
    import wx

    class TestFrame(wx.Frame):
        def __init__(self, log):
            super().__init__(None, title="BDGL Cursor Request Test",
                             size=(1000, 180))
            self.log = log
            self.start = time.perf_counter()
            self.trial = 0
            self.closed = False
            panel = wx.Panel(self)
            self.text = wx.TextCtrl(panel, style=wx.TE_READONLY)
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
            panel.SetSizer(sizer)

            # Match the static pattern in the previous routing experiment.
            # No extra cells beyond the physical display length.
            value = "".join(chr(0x2800 + (255 if j % 5 == 0 else 1))
                            for j in range(args.cells))
            self.text.SetValue(value)
            self.monitor = NativeMonitor(self.text, self.record,
                                         args.all_messages)
            self.text.Bind(wx.EVT_KEY_DOWN, self.on_key)
            self.text.Bind(wx.EVT_SET_FOCUS, self.on_focus)
            self.text.Bind(wx.EVT_KILL_FOCUS, self.on_blur)
            self.Bind(wx.EVT_CLOSE, self.on_close)
            self.timer = wx.Timer(self)
            self.Bind(wx.EVT_TIMER, self.poll, self.timer)

            self.record("START",
                        f"reader={args.reader!r} cells={args.cells} "
                        f"wx={wx.version()} native_class={self.monitor.class_name} "
                        f"hwnd={self.monitor.hwnd:#x} "
                        f"bits={ctypes.sizeof(ctypes.c_void_p) * 8} "
                        f"all_messages={args.all_messages} poll_ms={args.poll}")
            self.Show()
            self.text.SetFocus()
            self.reset()
            self.timer.Start(args.poll)
            self.record("READY", "All indices are zero-based; F6/F7/F8/Esc")

        def record(self, kind, details=""):
            if not self.closed:
                elapsed = time.perf_counter() - self.start
                print(f"{elapsed:10.3f}s | trial={self.trial:02d} | "
                      f"{kind:16} | {details}", file=self.log)

        def reset(self):
            self.monitor.origin = "app_reset"
            try:
                self.text.SetInsertionPoint(1)
                self.last_selection = self.monitor.selection()
                self.record("RESET", f"selection={self.last_selection}")
            finally:
                self.monitor.origin = "unclassified"

        def positive_control(self):
            self.monitor.origin = "app_positive_control"
            try:
                start, end = self.monitor.selection()
                # Explicitly collapse the selection, then repeat the
                # request to the same caret before requesting a change.
                self.monitor.send(self.monitor.hwnd, EM_SETSEL, start, start)
                self.record("CONTROL_SAME", f"requested={start}")
                self.monitor.send(self.monitor.hwnd, EM_SETSEL, start, start)
                target = 4 if start != 4 else 1
                self.record("CONTROL_MOVE", f"requested={target}")
                self.monitor.send(self.monitor.hwnd, EM_SETSEL, target, target)
                self.last_selection = self.monitor.selection()
                self.record("CONTROL_DONE", f"selection={self.last_selection}")
            finally:
                self.monitor.origin = "unclassified"

        def on_key(self, event):
            key = event.GetKeyCode()
            if key == wx.WXK_F6:
                self.positive_control()
            elif key == wx.WXK_F7:
                self.reset()
            elif key == wx.WXK_F8:
                self.trial += 1
                self.record("TRIAL_MARKER",
                            f"selection={self.monitor.selection()}")
            elif key == wx.WXK_ESCAPE:
                wx.CallAfter(self.Close)
            else:
                event.Skip()

        def on_focus(self, event):
            self.last_selection = self.monitor.selection()
            self.record("FOCUS_GAINED", f"selection={self.last_selection}")
            event.Skip()

        def on_blur(self, event):
            self.record("FOCUS_LOST")
            event.Skip()

        def poll(self, event):
            if not self.text.HasFocus():
                return
            current = self.monitor.selection()
            if current != self.last_selection:
                self.record("SELECTION_CHANGE",
                            f"old={self.last_selection} new={current}")
                self.last_selection = current

        def on_close(self, event):
            self.timer.Stop()
            self.record("CLOSING")
            self.monitor.close()
            self.closed = True
            event.Skip()

    print(f"Writing log to {args.log.resolve()}", flush=True)
    print("F6: positive control; F7: reset; F8: mark trial; Escape: close.",
          flush=True)
    with args.log.open("x", encoding="utf-8", buffering=1) as log:
        app = wx.App(False)
        frame = TestFrame(log)
        app.MainLoop()


if __name__ == "__main__":
    main()
