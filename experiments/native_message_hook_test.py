"""BDGL milestone 0: NativeMessageHook Windows integration experiment.

From the repository root:
    python -m experiments.native_message_hook_test

F5: move the caret to a different position using wxPython.
F6: send EM_SETSEL for the current caret position.
F7: toggle the native hook (off/on).
F8: record a trial marker and the current hook state.
F9: uninstall explicitly, then close.
Escape: close without explicit uninstallation.

Run two instances to test both shutdown paths. No braille display is required.
"""

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime
import logging
import sys
import time
from pathlib import Path


EM_SETSEL = 0x00B1
MESSAGES = {
    0x0007: "WM_SETFOCUS",
    0x0008: "WM_KILLFOCUS",
    EM_SETSEL: "EM_SETSEL",
    0x0100: "WM_KEYDOWN",
    0x0101: "WM_KEYUP",
    0x0102: "WM_CHAR",
    0x0201: "WM_LBUTTONDOWN",
    0x0202: "WM_LBUTTONUP",
    0x0203: "WM_LBUTTONDBLCLK",
}

COMMANDS = (
    "F5: move caret; F6: same-position request; F7: toggle hook; "
    "F8: mark trial; F9: explicit cleanup and close; "
    "Escape: automatic cleanup and close."
)


class ErrorCounter(logging.Filter):
    """Count errors from the hook and the integration application."""

    def __init__(self):
        super().__init__()
        self.count = 0

    def filter(self, record):
        if record.levelno >= logging.ERROR:
            self.count += 1
        return True


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--log", type=Path, help="Log path (must not already exist)."
    )
    args = parser.parse_args()
    if args.log is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        args.log = Path(f"native_hook_{stamp}.txt")
    return args


def main():
    args = parse_args()
    if sys.platform != "win32":
        raise SystemExit("This integration test requires Windows.")

    import wx

    from bdgl.backends.windows.native import NativeMessageHook

    log = logging.getLogger("native_hook_experiment")
    handler = logging.FileHandler(
        args.log, mode="x", encoding="utf-8"
    )
    errors = ErrorCounter()
    handler.addFilter(errors)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[handler],
        force=True,
    )

    # F6 sends an actual native selection request independently of wx
    # optimizations. No API interception is reimplemented here.
    user32 = ctypes.WinDLL("user32")
    send_message = user32.SendMessageW
    send_message.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        ctypes.c_size_t,
        ctypes.c_ssize_t,
    ]
    send_message.restype = ctypes.c_ssize_t

    class TestFrame(wx.Frame):
        def __init__(self):
            super().__init__(
                None, title="BDGL Native Message Hook Test",
                size=(900, 160),
            )
            self.started = time.perf_counter()
            self.trial = 0
            self.native_count = 0
            self.failures = 0
            self.close_mode = "automatic"

            panel = wx.Panel(self)
            self.text = wx.TextCtrl(
                panel, value="Type here to test normal text editing."
            )
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
            panel.SetSizer(sizer)

            self.text.Bind(wx.EVT_KEY_DOWN, self.on_key)
            self.text.Bind(wx.EVT_TEXT, self.on_text)
            self.text.Bind(wx.EVT_SET_FOCUS, self.on_focus)
            self.text.Bind(wx.EVT_KILL_FOCUS, self.on_blur)
            self.Bind(wx.EVT_CLOSE, self.on_close)

            self.hook = NativeMessageHook(
                hwnd=self.text.GetHandle(),
                callback=self.on_native_message,
            )
            self.record(
                "START",
                f"wx={wx.version()} bits={ctypes.sizeof(ctypes.c_void_p)*8} "
                f"hwnd={self.text.GetHandle():#x}",
            )
            self.hook.install()
            self.record(
                "INSTALL", f"installed={self.hook.is_installed}"
            )
            self.Show()
            self.text.SetFocus()
            self.record("READY", COMMANDS)

        def record(self, event, details=""):
            seconds = time.perf_counter() - self.started
            log.info(
                "%9.3fs | trial=%02d | %-20s | %s",
                seconds, self.trial, event, details,
            )

        def on_native_message(self, message, wparam, lparam):
            # Keep the native callback observational and lightweight.
            name = MESSAGES.get(message)
            if name is None:
                return
            self.native_count += 1
            details = (
                f"count={self.native_count} {name} ({message:#06x}) "
                f"wParam={wparam:#x} lParam={lparam:#x}"
            )
            if message == EM_SETSEL:
                start = ctypes.c_int32(wparam).value
                end = ctypes.c_int32(lparam).value
                details += f" requested=({start}, {end})"
            self.record("NATIVE_MESSAGE", details)

        def record_selection(self, event):
            selection = self.text.GetSelection()
            self.record(
                event,
                f"selection={selection} "
                f"installed={self.hook.is_installed} "
                f"native_count={self.native_count}",
            )

        def move_caret(self):
            current = self.text.GetInsertionPoint()
            length = self.text.GetLastPosition()
            if length == 0:
                self.record(
                    "MOVE_SKIPPED", "Enter some text before using F5."
                )
                return
            target = min(4, length) if current == 0 else 0
            self.record(
                "MOVE_REQUEST", f"before={current} requested={target}"
            )
            self.text.SetInsertionPoint(target)
            self.record_selection("MOVE_RESULT")

        def same_position_request(self):
            # Ensure F6 starts with a collapsed selection so the request
            # truly leaves the caret position unchanged.
            start, end = self.text.GetSelection()
            if start != end:
                self.record(
                    "SAME_SKIPPED", "Collapse the selection using an arrow key."
                )
                return
            caret = self.text.GetInsertionPoint()
            self.record(
                "SAME_REQUEST", f"before={caret} requested={caret}"
            )
            send_message(self.text.GetHandle(), EM_SETSEL, caret, caret)
            self.record_selection("SAME_RESULT")

        def toggle_hook(self):
            try:
                if self.hook.is_installed:
                    self.hook.uninstall()
                    self.record("UNINSTALL", "Explicitly removed hook.")
                else:
                    self.hook.install()
                    self.record("INSTALL", "Reinstalled hook.")

                self.record_selection("HOOK_STATE")
            except Exception:
                self.failures += 1
                log.exception("Hook toggle failed")

        def mark_trial(self):
            self.trial += 1
            self.record_selection("TRIAL_MARKER")

        def on_key(self, event):
            # Defer lifecycle actions until the native message callback
            # that caused this wx event has returned.
            actions = {
                wx.WXK_F5: self.move_caret,
                wx.WXK_F6: self.same_position_request,
                wx.WXK_F7: self.toggle_hook,
                wx.WXK_F8: self.mark_trial,
                wx.WXK_F9: lambda: self.request_close("explicit"),
                wx.WXK_ESCAPE: lambda: self.request_close("automatic"),
            }
            action = actions.get(event.GetKeyCode())
            if action is not None:
                wx.CallAfter(action)
            else:
                event.Skip()

        def on_text(self, event):
            # Independent wx-level evidence that editing still works,
            # including while the native hook is uninstalled.
            self.record(
                "WX_TEXT_CHANGED",
                f"length={self.text.GetLastPosition()} "
                f"installed={self.hook.is_installed}",
            )
            event.Skip()

        def on_focus(self, event):
            self.record("WX_FOCUS_GAINED")
            event.Skip()

        def on_blur(self, event):
            self.record("WX_FOCUS_LOST")
            event.Skip()

        def request_close(self, mode):
            self.close_mode = mode
            self.Close()

        def on_close(self, event):
            self.record(
                "CLOSE_REQUEST",
                f"mode={self.close_mode} "
                f"installed_before={self.hook.is_installed}",
            )
            if not self.hook.is_installed:
                self.record(
                    "CLOSE_NOT_TESTED",
                    "Hook was already uninstalled before closing.",
                )
                self.failures += 1

            if self.close_mode == "explicit":
                try:
                    self.hook.uninstall()
                    self.record(
                        "EXPLICIT_CLEANUP",
                        f"installed={self.hook.is_installed}",
                    )
                except Exception:
                    self.failures += 1
                    log.exception("Explicit cleanup failed")
            else:
                # Deliberately leave the hook installed so destruction
                # invokes its internal WM_NCDESTROY handling.
                self.record("AUTOMATIC_CLEANUP_PENDING")

            # Let wx perform ordinary frame/control destruction.
            event.Skip()

    print(f"Writing log to {args.log.resolve()}", flush=True)
    print(COMMANDS, flush=True)

    try:
        app = wx.App(False)
        frame = TestFrame()
        # Keep a separate reference across destruction of the wx objects.
        hook = frame.hook
        app.MainLoop()

        # Check the Python hook state after native window destruction.
        # WM_NCDESTROY is intentionally not sent to the observer.
        frame.record(
            "MAIN_LOOP_EXIT",
            f"mode={frame.close_mode} "
            f"installed_after={hook.is_installed} "
            f"failures={frame.failures} logged_errors={errors.count}",
        )
        success = (
            not hook.is_installed
            and frame.failures == 0
            and errors.count == 0
        )
        log.info(
            "SHUTDOWN_RESULT | %s",
            "PASS" if success else "FAIL",
        )
        print(
            f"Shutdown check: {'PASS' if success else 'FAIL'}",
            flush=True,
        )
        return 0 if success else 1
    finally:
        logging.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
