"""Exercise the wx mouse bindings on BDGL's Windows BrailleTextControl.

From the repository root:
    python -m unittest discover -s tests -p "test_mouse_routing.py" -v

Events are dispatched through wx, not by calling the mouse handlers directly.
Hit testing and focus are controlled so the tests need no screen reader,
braille display, visible window, or particular font or DPI.
"""

import sys
import unittest
from unittest.mock import patch

if sys.platform == "win32":
    import wx

    from bdgl.backends.windows.braille_text_control import BrailleTextControl
    from bdgl.backends.windows.native import EM_SETSEL, NativeMessageHook
    from bdgl.input.events import CursorRoutingEvent, InputEvent
    from bdgl.input.queue import EventQueue


@unittest.skipUnless(sys.platform == "win32", "BrailleTextControl requires Windows")
class TestMouseRouting(unittest.TestCase):
    """Verify mouse routing, focus handling, and default event suppression."""

    @classmethod
    def setUpClass(cls):
        cls.app = wx.GetApp() or wx.App(False)

    def setUp(self):
        self.frame = wx.Frame(None)
        self.addCleanup(wx.Yield)
        self.addCleanup(self.frame.Destroy)

        self.queue = EventQueue[InputEvent]()
        self.create_control(18)

    def create_control(self, cell_count):
        """Use a real control with predictable hit testing and focus."""
        self.control = BrailleTextControl(
            parent=self.frame,
            cell_count=cell_count,
            event_queue=self.queue,
        )

        # A hidden frame avoids stealing focus from the test runner.
        self.focused = self._mock(self.control, "HasFocus", True)
        self.set_focus = self._mock(self.control, "SetFocus", None)
        self.active = self._mock(self.frame, "IsActive", True)
        self.hit = self._mock(self.control, "HitTestPos", (wx.TE_HT_ON_TEXT, 5))
        self.queue.clear()

    def _mock(self, obj, name, result):
        patcher = patch.object(obj, name, return_value=result)
        mock = patcher.start()
        self.addCleanup(patcher.stop)
        return mock

    def dispatch(self, event):
        """Check that a bound handler consumes the event, even for invalid hits."""
        event.SetEventObject(self.control)
        event.SetId(self.control.GetId())
        handled = self.control.GetEventHandler().ProcessEvent(event)
        self.assertTrue(handled, f"Unhandled wx event: {event.GetEventType()}")
        self.assertFalse(event.GetSkipped(), "Default processing was allowed")

    def mouse(self, binder, position=(13, 0), *, dragging=False):
        """Send a synthetic client-coordinate mouse event through wx."""
        event = wx.MouseEvent(binder.typeId)
        event.SetPosition(wx.Point(*position))
        if dragging or binder in (wx.EVT_LEFT_DOWN, wx.EVT_LEFT_DCLICK):
            event.SetLeftDown(True)
        self.dispatch(event)

    def assert_routes(self, *indices):
        """Check type, exact event count, and FIFO order, including duplicates."""
        events = list(self.queue.drain())
        for event in events:
            self.assertIsInstance(event, CursorRoutingEvent)
        self.assertEqual([e.cell_index for e in events], list(indices))
        return events

    def test_left_down_routes_immediately_at_click_position(self):
        self.control.SetInsertionPoint(2)
        self.hit.return_value = (wx.TE_HT_ON_TEXT, 1)

        self.mouse(wx.EVT_LEFT_DOWN, (13, 0))

        self.hit.assert_called_once_with(wx.Point(13, 0))
        self.assert_routes(1)
        self.assertEqual(self.control.GetInsertionPoint(), 2)

    def test_double_click_message_alone_routes_once(self):
        # Windows substitutes DCLICK for the second DOWN.
        self.mouse(wx.EVT_LEFT_DCLICK)
        self.assert_routes(5)

    def test_left_up_does_not_route(self):
        self.mouse(wx.EVT_LEFT_UP)
        self.assert_routes()

    def test_double_click_does_not_require_final_release(self):
        self.control.SetInsertionPoint(5)
        self.mouse(wx.EVT_LEFT_DOWN)
        self.mouse(wx.EVT_LEFT_UP)
        self.mouse(wx.EVT_LEFT_DCLICK)

        first, second = self.assert_routes(5, 5)
        self.assertIsNot(first, second)
        self.assertEqual(self.control.GetSelection(), (5, 5))

        self.mouse(wx.EVT_LEFT_UP)
        self.assert_routes()

    def test_rapid_routing_with_missing_releases(self):
        # Replay the experiment: 20 presses, but only 3 releases.
        for cell, releases in ((1, {0}), (2, {0, 4})):
            self.hit.return_value = (wx.TE_HT_ON_TEXT, cell)
            for i in range(10):
                self.mouse(wx.EVT_LEFT_DOWN if i % 2 == 0 else wx.EVT_LEFT_DCLICK)
                if i in releases:
                    self.mouse(wx.EVT_LEFT_UP)

        self.assert_routes(*([1] * 10 + [2] * 10))

    def test_first_and_last_cells_preserve_order(self):
        for cell in (0, 17, 0):
            self.hit.return_value = (wx.TE_HT_ON_TEXT, cell)
            self.mouse(wx.EVT_LEFT_DOWN)
        self.assert_routes(0, 17, 0)

    def test_bounds_follow_the_configured_display_length(self):
        for count in (1, 14, 40, 80):
            with self.subTest(cell_count=count):
                self.create_control(count)
                self.hit.return_value = (wx.TE_HT_ON_TEXT, count - 1)
                self.mouse(wx.EVT_LEFT_DOWN)
                self.hit.return_value = (wx.TE_HT_ON_TEXT, count)
                self.mouse(wx.EVT_LEFT_DOWN)
                self.assert_routes(count - 1)

    def test_out_of_range_positions_are_consumed_without_routing(self):
        for index in (-1, self.control.cell_count, self.control.cell_count + 10):
            for binder in (wx.EVT_LEFT_DOWN, wx.EVT_LEFT_DCLICK):
                with self.subTest(index=index, event=binder.typeId):
                    self.hit.return_value = (wx.TE_HT_ON_TEXT, index)
                    self.mouse(binder)
                    self.assert_routes()

    def test_non_text_hits_are_ignored_even_with_a_valid_nearby_index(self):
        for result in (
            wx.TE_HT_UNKNOWN,
            wx.TE_HT_BEFORE,
            wx.TE_HT_BELOW,
            wx.TE_HT_BEYOND,
        ):
            for binder in (wx.EVT_LEFT_DOWN, wx.EVT_LEFT_DCLICK):
                with self.subTest(result=result, event=binder.typeId):
                    self.hit.return_value = (result, 4)
                    self.mouse(binder)
                    self.assert_routes()

    def test_already_focused_control_does_not_request_focus(self):
        self.mouse(wx.EVT_LEFT_DOWN)
        self.set_focus.assert_not_called()
        self.assert_routes(5)

    def test_first_click_can_restore_focus_and_route(self):
        self.focused.return_value = False

        def gain_focus():
            self.focused.return_value = True

        self.set_focus.side_effect = gain_focus
        self.mouse(wx.EVT_LEFT_DOWN)
        self.set_focus.assert_called_once_with()
        self.assert_routes(5)

    def test_failed_focus_request_does_not_route(self):
        self.focused.return_value = False
        self.mouse(wx.EVT_LEFT_DOWN)
        self.set_focus.assert_called_once_with()
        self.assert_routes()

    def test_inactive_window_does_not_take_focus_or_route(self):
        self.focused.return_value = False
        self.active.return_value = False
        self.mouse(wx.EVT_LEFT_DOWN)
        self.mouse(wx.EVT_LEFT_DCLICK)
        self.set_focus.assert_not_called()
        self.assert_routes()

    def test_other_mouse_events_are_consumed_without_routing(self):
        for binder in (
            wx.EVT_RIGHT_DOWN,
            wx.EVT_RIGHT_UP,
            wx.EVT_RIGHT_DCLICK,
            wx.EVT_MIDDLE_DOWN,
            wx.EVT_MIDDLE_UP,
            wx.EVT_MIDDLE_DCLICK,
            wx.EVT_MOUSEWHEEL,
            wx.EVT_MOTION,
        ):
            with self.subTest(event=binder.typeId):
                self.mouse(binder)
                self.assert_routes()

    def test_drag_motion_is_consumed_without_routing(self):
        self.mouse(wx.EVT_MOTION, (22, 0), dragging=True)
        self.assert_routes()

    def test_context_menu_is_consumed_with_or_without_mouse_position(self):
        for position in (wx.Point(33, 17), wx.DefaultPosition):
            with self.subTest(position=position):
                event = wx.ContextMenuEvent(
                    wx.EVT_CONTEXT_MENU.typeId, self.control.GetId(), position
                )
                self.dispatch(event)
                self.assert_routes()

    def test_selection_and_mouse_routing_share_one_ordered_queue(self):
        with patch.object(
            NativeMessageHook, "is_cross_thread_message", return_value=True
        ):
            for index in (5, 10, 17, 0):
                self.control._on_native_message(EM_SETSEL, index, index)
                self.hit.return_value = (wx.TE_HT_ON_TEXT, index)
                self.mouse(wx.EVT_LEFT_DOWN)
                self.mouse(wx.EVT_LEFT_UP)
                self.mouse(wx.EVT_LEFT_DCLICK)

        self.assert_routes(5, 5, 5, 10, 10, 10, 17, 17, 17, 0, 0, 0)


if __name__ == "__main__":
    unittest.main()
