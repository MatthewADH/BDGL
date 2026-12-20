"""BDGL cross-thread EM_SETSEL stress experiment.

From the repository root:
    python -m experiments.native_selection_stress --mode normal --reader None
    python -m experiments.native_selection_stress --mode overlap --reader None

F5 starts one run. Escape cancels/closes. A finished run writes a text log.
Do not press routing buttons during a counted trial.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
import ctypes
from ctypes import wintypes
from dataclasses import dataclass, asdict
from datetime import datetime
import json
from pathlib import Path
import sys
import threading
from time import perf_counter_ns, sleep

EM_SETSEL = 0x00B1
ISMEX_SEND = 0x01
ISMEX_NOTIFY = 0x02
ISMEX_CALLBACK = 0x04
EXTERNAL_FLAGS = ISMEX_SEND | ISMEX_NOTIFY | ISMEX_CALLBACK
SMTO_BLOCK = 0x0001
SMTO_ABORTIFHUNG = 0x0002


@dataclass(frozen=True)
class Sent:
    index: int
    cell: int
    begin_ns: int
    end_ns: int
    success: bool
    error: int


@dataclass(frozen=True)
class Received:
    time_ns: int
    start: int
    end: int
    flags: int
    frame: int
    operation: str
    during_present: bool


def make_sequence(count: int, cells: int) -> list[int]:
    # Repeated identical requests, refresh positions, and display boundaries.
    pattern = [0, 0, 1, 1, 2, 2, cells - 1, cells // 2, 1, 2, 0, 2]
    pattern.extend(range(cells))
    return [pattern[i % len(pattern)] for i in range(count)]


def evaluate(sent: list[Sent], received: list[Received],
             expected_internal: list[tuple[int, int, int]],
             frame_count: int, count: int, mode: str,
             errors: list[str]) -> dict:
    """Evaluate both message order and individual synchronous send windows."""
    external = [r for r in received if r.flags & EXTERNAL_FLAGS]
    internal = [r for r in received if not r.flags & EXTERNAL_FLAGS]
    begins = [s.begin_ns for s in sent]
    buckets = [[] for _ in sent]
    unmatched = []
    for r in external:
        i = bisect_right(begins, r.time_ns) - 1
        if i >= 0 and r.time_ns <= sent[i].end_ns:
            buckets[i].append(r)
        else:
            unmatched.append(asdict(r))

    missing = []
    duplicates = []
    wrong = []
    for s, bucket in zip(sent, buckets):
        if not bucket:
            missing.append(s.index)
        elif len(bucket) > 1:
            duplicates.append({"send": s.index, "receives": len(bucket)})
        for r in bucket:
            if (r.start, r.end) != (s.cell, s.cell):
                wrong.append({"send": s.index, "expected": s.cell,
                              "actual": [r.start, r.end]})

    expected = [(s.cell, s.cell) for s in sent]
    observed = [(r.start, r.end) for r in external]
    local = [(r.frame, r.start, r.end) for r in internal]
    inside = sum(r.during_present for r in external)
    # In normal mode, ordinary scheduling may defer every input until
    # after present() returns. That is a valid outcome, not a failure.
    overlap_ok = mode != "overlap" or inside == count
    passed = (
        len(sent) == count and all(s.success for s in sent)
        and not missing and not duplicates and not wrong and not unmatched
        and expected == observed and local == expected_internal
        and frame_count > 0 and overlap_ok and not errors
    )
    return {
        "result": "PASS" if passed else "FAIL",
        "requested": count, "send_attempts": len(sent),
        "successful_sends": sum(s.success for s in sent),
        "external_messages": len(external),
        "external_during_present": inside,
        "external_outside_present": len(external) - inside,
        "missing_send_indices": missing,
        "multiple_receives_per_send": duplicates,
        "wrong_positions": wrong,
        "external_outside_send_windows": unmatched,
        "external_sequence_matches": expected == observed,
        "frames": frame_count,
        "expected_internal_messages": len(expected_internal),
        "actual_internal_messages": len(internal),
        "internal_sequence_matches": local == expected_internal,
        "focus_or_runtime_errors": errors,
        "send_failures": [asdict(s) for s in sent if not s.success],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("normal", "overlap"), default="normal")
    parser.add_argument("--reader", default="None")
    parser.add_argument("--cells", type=int, default=18)
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--frame-ms", type=int, default=10)
    parser.add_argument("--send-gap-ms", type=int, default=3)
    parser.add_argument("--timeout-ms", type=int, default=3000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Windows is required")
    if args.cells < 3 or min(args.count, args.frame_ms, args.timeout_ms) < 1:
        parser.error("At least 3 cells and positive count/frame/timeout are required")
    if args.send_gap_ms < 0:
        parser.error("Send gap must be nonnegative")

    import wx
    from bdgl.backends.windows.braille_text_control import BrailleTextControl
    from bdgl.input.queue import EventQueue
    from bdgl.input.events import InputEvent

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    in_send = user32.InSendMessageEx
    in_send.argtypes = [ctypes.c_void_p]
    in_send.restype = wintypes.DWORD
    send_timeout = user32.SendMessageTimeoutW
    send_timeout.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]
    send_timeout.restype = ctypes.c_ssize_t

    sequence = make_sequence(args.count, args.cells)
    sent: list[Sent] = []
    received: list[Received] = []
    expected_internal: list[tuple[int, int, int]] = []
    errors: list[str] = []
    frame_times = []
    stop = threading.Event()
    done = threading.Event()
    release = threading.Event()
    acknowledged = threading.Event()
    origin = perf_counter_ns()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    label = "".join(c if c.isalnum() else "_" for c in args.reader)
    path = args.output or Path(f"native_selection_stress_{label}_{args.mode}_{timestamp}.txt")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the log name without overwriting an earlier run.
    with path.open("x", encoding="utf-8") as log:
        log.write(f"START | mode={args.mode} reader={args.reader!r} "
                  f"cells={args.cells} count={args.count} "
                  f"frame_ms={args.frame_ms} send_gap_ms={args.send_gap_ms} "
                  f"wx={wx.version()!r} python={sys.version.split()[0]} "
                  f"origin_ns={origin}\n")

    def sender(hwnd: int):
        """No wx calls on this worker thread."""
        try:
            for index, cell in enumerate(sequence):
                if args.mode == "overlap":
                    release.wait()
                    release.clear()
                if stop.is_set():
                    break
                result = ctypes.c_size_t()
                ctypes.set_last_error(0)
                begin = perf_counter_ns()
                ok = send_timeout(
                    hwnd, EM_SETSEL, cell, cell,
                    SMTO_BLOCK | SMTO_ABORTIFHUNG, args.timeout_ms,
                    ctypes.byref(result),
                )
                end = perf_counter_ns()
                error = 0 if ok else ctypes.get_last_error()
                sent.append(Sent(index, cell, begin, end, bool(ok), error))
                if args.mode == "overlap":
                    acknowledged.set()
                if not ok:
                    # A timeout can be ambiguous: never retry a request.
                    break
                if args.mode == "normal" and stop.wait(args.send_gap_ms / 1000):
                    break
        except Exception as exc:
            errors.append(f"sender exception: {exc!r}")
        finally:
            done.set()
            acknowledged.set()

    class ProbeControl(BrailleTextControl):
        """Observe actual BDGL presentation without applying a filter."""

        def __init__(self, owner):
            self.owner = owner
            super().__init__(owner, args.cells, EventQueue[InputEvent]())

        def _on_native_message(self, message, wparam, lparam):
            # Sample at entry; no control queries and no message pumping.
            arrival = perf_counter_ns()
            if message != EM_SETSEL or not self.owner.capturing:
                return
            flags = in_send(None)
            owner = self.owner
            received.append(Received(
                arrival, ctypes.c_ssize_t(wparam).value,
                ctypes.c_ssize_t(lparam).value, flags,
                owner.frame_number if owner.rendering else -1,
                owner.operation, owner.rendering,
            ))

        def ChangeValue(self, value):
            owner = self.owner
            if not owner.rendering:
                return super().ChangeValue(value)
            owner.operation = "ChangeValue"
            try:
                result = super().ChangeValue(value)
                if args.mode == "overlap" and not done.is_set():
                    # Deliberate experimental reentrancy only, AFTER the
                    # actual ChangeValue returns but BEFORE present returns.
                    owner.operation = "forced_overlap"
                    owner.force_one_send()
                return result
            finally:
                owner.operation = "-"

        def SetInsertionPoint(self, position):
            owner = self.owner
            if not owner.rendering:
                return super().SetInsertionPoint(position)
            owner.operation = "SetInsertionPoint"
            try:
                return super().SetInsertionPoint(position)
            finally:
                owner.operation = "-"

    class Frame(wx.Frame):
        def __init__(self):
            super().__init__(None, title="BDGL Native Selection Stress", size=(800, 200))
            self.capturing = False
            self.rendering = False
            self.operation = "-"
            self.frame_number = 0
            self.started = False
            self.finished = False
            self.closing = False
            self.settle = None
            self.worker = None
            self.control = ProbeControl(self)
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(self.control, 1, wx.EXPAND)
            self.SetSizer(sizer)
            self.timer = wx.Timer(self)
            self.Bind(wx.EVT_TIMER, self.tick, self.timer)
            self.Bind(wx.EVT_CHAR_HOOK, self.on_key)
            self.Bind(wx.EVT_CLOSE, self.on_close)
            self.Show()
            wx.CallAfter(self.control.SetFocus)

        def force_one_send(self):
            # One outstanding request per frame. Deliberately dispatch
            # pending messages while presentation is still on the stack.
            acknowledged.clear()
            release.set()
            deadline = perf_counter_ns() + (args.timeout_ms + 1000) * 1_000_000
            while not acknowledged.is_set() and not stop.is_set() and not done.is_set():
                wx.Yield()
                if perf_counter_ns() >= deadline:
                    errors.append("forced overlap acknowledgment timeout")
                    self.cancel()
                    break
                sleep(0.0005)

        def start_run(self):
            if self.started or self.closing:
                return
            if not self.control.HasFocus():
                print("Control is not focused; focus it before pressing F5.")
                return
            self.started = True
            self.capturing = True
            hwnd = self.control.GetHandle()
            self.worker = threading.Thread(target=sender, args=(hwnd,), daemon=True)
            self.worker.start()
            self.timer.Start(args.frame_ms)
            self.tick(None)

        def tick(self, event):
            if self.rendering or self.finished:
                return
            if done.is_set() or stop.is_set():
                if done.is_set():
                    self.timer.Stop()
                    if self.settle is None:
                        self.settle = wx.CallLater(250, self.finish)
                return
            if not self.control.HasFocus():
                errors.append("control lost focus during counted run")
                self.cancel()
                return

            # Alternate *different* contents on every frame, starting with
            # a nonblank value. The known implementation emits (0,0) and
            # then alternates refresh targets (1,1), (2,2).
            self.frame_number += 1
            f = self.frame_number
            frame = ("\u28ff" if f % 2 else "\u2801") * args.cells
            refresh = 1 if f % 2 else 2
            expected_internal.extend(((f, 0, 0), (f, refresh, refresh)))
            begin = perf_counter_ns()
            self.rendering = True
            try:
                self.control.present(frame)
            except Exception as exc:
                errors.append(f"presentation exception: {exc!r}")
                self.cancel()
            finally:
                self.rendering = False
                self.operation = "-"
                frame_times.append((f, begin, perf_counter_ns()))

        def cancel(self):
            stop.set()
            release.set()

        def finish(self):
            if self.finished:
                return
            if self.rendering or not done.is_set():
                self.settle = wx.CallLater(50, self.finish)
                return
            self.finished = True
            self.capturing = False
            self.timer.Stop()
            report = evaluate(sent, received, expected_internal,
                              self.frame_number, args.count, args.mode, errors)
            report["frames_during_sender_activity"] = (
                sum(begin <= sent[-1].end_ns and end >= sent[0].begin_ns
                    for _, begin, end in frame_times) if sent else 0
            )
            # A normal run needs at least one frame during sender activity,
            # even though individual callbacks may all arrive between frames.
            if not report["frames_during_sender_activity"]:
                report["result"] = "FAIL"
            with path.open("a", encoding="utf-8") as log:
                for s in sent:
                    log.write("SEND | " + json.dumps(asdict(s)) + "\n")
                for r in received:
                    log.write("RECEIVE | " + json.dumps(asdict(r)) + "\n")
                for f, begin, end in frame_times:
                    log.write(f"FRAME | {f} | {begin} | {end}\n")
                for record in expected_internal:
                    log.write("EXPECTED_INTERNAL | " + json.dumps(record) + "\n")
                for key, value in report.items():
                    log.write(f"SUMMARY | {key} | {json.dumps(value)}\n")
                log.write("RUN_COMPLETE\n")
            print(json.dumps(report, indent=2))
            print(f"Log written to {path.resolve()}")
            if self.closing:
                self.Close()

        def on_key(self, event):
            if event.GetKeyCode() == wx.WXK_F5:
                wx.CallAfter(self.start_run)
            elif event.GetKeyCode() == wx.WXK_ESCAPE:
                self.Close()
            else:
                event.Skip()

        def on_close(self, event):
            if self.started and not self.finished and event.CanVeto():
                self.closing = True
                self.cancel()
                event.Veto()
                # Keep the HWND alive and GUI pumping until the worker
                # returns; never join a synchronous sender on this thread.
                return
            self.cancel()
            self.timer.Stop()
            if self.settle is not None:
                self.settle.Stop()
            event.Skip()

    app = wx.App(False)
    frame = Frame()
    print(f"Log: {path.resolve()}")
    print("Focus the control and press F5. Do not interact during the trial.")
    app.MainLoop()


if __name__ == "__main__":
    main()
