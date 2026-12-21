import sys
import unittest
from unittest.mock import patch

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    import wx

    from bdgl.backends.windows.braille_text_control import (
        BrailleTextControl,
    )
    from bdgl.input.events import InputEvent, CursorRoutingEvent
    from bdgl.input.queue import EventQueue

    from bdgl.backends.windows.native import (
        EM_SETSEL,
        NativeMessageHook,
    )


@unittest.skipUnless(
    sys.platform == "win32",
    "BrailleTextControl requires Windows",
)
class TestBrailleTextControl(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = wx.GetApp() or wx.App(False)

    def setUp(self):
        self.frame = wx.Frame(None)
        self.queue = EventQueue[InputEvent]()

    def tearDown(self):
        self.frame.Destroy()
        wx.Yield()

    def create_control(self, cell_count=18):
        return BrailleTextControl(
            parent=self.frame,
            cell_count=cell_count,
            event_queue=self.queue,
        )

    def test_inherits_from_text_ctrl(self):
        control = self.create_control()

        self.assertIsInstance(control, wx.TextCtrl)

    def test_parent_window(self):
        control = self.create_control()

        self.assertIs(control.GetParent(), self.frame)

    def test_cell_count_property(self):
        control = self.create_control(18)

        self.assertEqual(control.cell_count, 18)

    def test_cell_count_is_read_only(self):
        control = self.create_control()

        with self.assertRaises(AttributeError):
            control.cell_count = 40

    def test_initial_braille_content(self):
        control = self.create_control(18)

        self.assertEqual(
            control.GetValue(),
            "\u2800" * 18,
        )

    def test_multiple_display_lengths(self):
        for cell_count in (1, 14, 18, 20, 32, 40, 80):
            with self.subTest(cell_count=cell_count):
                control = self.create_control(cell_count)

                self.assertEqual(
                    control.cell_count,
                    cell_count,
                )
                self.assertEqual(
                    len(control.GetValue()),
                    cell_count,
                )
                self.assertEqual(
                    control.GetValue(),
                    "\u2800" * cell_count,
                )

                control.Destroy()

    def test_zero_cell_count(self):
        with self.assertRaises(ValueError):
            self.create_control(0)

    def test_negative_cell_count(self):
        with self.assertRaises(ValueError):
            self.create_control(-1)

    def test_invalid_cell_count_does_not_create_window(self):
        initial_count = len(self.frame.GetChildren())

        with self.assertRaises(ValueError):
            self.create_control(0)

        self.assertEqual(
            len(self.frame.GetChildren()),
            initial_count,
        )

    def test_event_queue_reference(self):
        control = self.create_control()

        self.assertIs(
            control._event_queue,
            self.queue,
        )

    def test_event_queue_initially_empty(self):
        self.create_control()

        self.assertEqual(len(self.queue), 0)

    def test_valid_native_window_handle(self):
        control = self.create_control()

        self.assertNotEqual(control.GetHandle(), 0)

    def test_native_message_hook_installed(self):
        control = self.create_control()

        self.assertTrue(
            control._native_message_hook.is_installed
        )

    def test_native_message_hook_automatic_cleanup(self):
        control = self.create_control()
        hook = control._native_message_hook

        self.assertTrue(hook.is_installed)

        control.Destroy()
        wx.Yield()

        self.assertFalse(hook.is_installed)

    def test_cleanup_when_parent_destroys_children(self):
        control = self.create_control()
        hook = control._native_message_hook

        self.frame.DestroyChildren()
        wx.Yield()

        self.assertFalse(hook.is_installed)

    def test_control_is_read_only(self):
        control = self.create_control()

        self.assertFalse(control.IsEditable())

    def test_control_is_single_line(self):
        control = self.create_control()

        self.assertFalse(
            control.HasFlag(wx.TE_MULTILINE)
        )

    def test_programmatic_value_change(self):
        control = self.create_control(18)
        new_value = "\u28ff" * 18

        control.ChangeValue(new_value)

        self.assertEqual(
            control.GetValue(),
            new_value,
        )

    def test_native_character_input_does_not_modify_value(self):
        control = self.create_control()
        initial_value = control.GetValue()

        WM_CHAR = 0x0102

        user32 = ctypes.WinDLL("user32")

        send_message = user32.SendMessageW
        send_message.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        send_message.restype = ctypes.c_ssize_t

        send_message(
            control.GetHandle(),
            WM_CHAR,
            ord("A"),
            1,
        )

        self.assertEqual(
            control.GetValue(),
            initial_value,
        )

    def test_present_valid_frame(self):
        control = self.create_control(18)
        braille = "\u28ff" * 18

        control.present(braille)

        self.assertEqual(control.GetValue(), braille)

    def test_present_multiple_frames(self):
        control = self.create_control(18)

        frames = [
            "\u2801" * 18,
            "\u2802" * 18,
            "\u28ff" * 18,
        ]

        for frame in frames:
            with self.subTest(frame=frame):
                control.present(frame)

                self.assertEqual(
                    control.GetValue(),
                    frame,
                )

    def test_present_identical_frames(self):
        control = self.create_control(18)
        braille = "\u28ff" * 18

        control.present(braille)
        control.present(braille)

        self.assertEqual(control.GetValue(), braille)

    def test_present_all_braille_patterns(self):
        control = self.create_control(256)

        braille = "".join(
            chr(0x2800 + pattern)
            for pattern in range(256)
        )

        control.present(braille)

        self.assertEqual(control.GetValue(), braille)

    def test_present_blank_braille_cells(self):
        control = self.create_control(18)

        control.present("\u28ff" * 18)
        control.present("\u2800" * 18)

        self.assertEqual(
            control.GetValue(),
            "\u2800" * 18,
        )

    def test_present_frame_too_short(self):
        control = self.create_control(18)

        with self.assertRaises(ValueError):
            control.present("\u28ff" * 17)

    def test_present_frame_too_long(self):
        control = self.create_control(18)

        with self.assertRaises(ValueError):
            control.present("\u28ff" * 19)

    def test_present_empty_frame(self):
        control = self.create_control(18)

        with self.assertRaises(ValueError):
            control.present("")

    def test_present_ordinary_text(self):
        control = self.create_control(18)

        with self.assertRaises(ValueError):
            control.present("a" * 18)

    def test_present_mixed_valid_and_invalid_characters(self):
        control = self.create_control(18)

        braille = "\u28ff" * 17 + "a"

        with self.assertRaises(ValueError):
            control.present(braille)

    def test_present_ordinary_spaces(self):
        control = self.create_control(18)

        with self.assertRaises(ValueError):
            control.present(" " * 18)

    def test_present_newline_character(self):
        control = self.create_control(18)

        braille = "\u28ff" * 17 + "\n"

        with self.assertRaises(ValueError):
            control.present(braille)

    def test_present_character_below_braille_range(self):
        control = self.create_control(18)

        braille = "\u28ff" * 17 + chr(0x27ff)

        with self.assertRaises(ValueError):
            control.present(braille)

    def test_present_character_above_braille_range(self):
        control = self.create_control(18)

        braille = "\u28ff" * 17 + chr(0x2900)

        with self.assertRaises(ValueError):
            control.present(braille)

    def test_invalid_frame_preserves_previous_frame(self):
        control = self.create_control(18)

        initial_frame = "\u28ff" * 18
        control.present(initial_frame)

        invalid_frames = [
            "",
            "\u2801" * 17,
            "\u2801" * 19,
            "\u2801" * 17 + "a",
            "\u2801" * 17 + "\n",
            "\u2801" * 17 + chr(0x27ff),
            "\u2801" * 17 + chr(0x2900),
        ]

        for frame in invalid_frames:
            with self.subTest(frame=frame):
                with self.assertRaises(ValueError):
                    control.present(frame)

                self.assertEqual(
                    control.GetValue(),
                    initial_frame,
                )

    def test_present_after_invalid_frame(self):
        control = self.create_control(18)

        with self.assertRaises(ValueError):
            control.present("a" * 18)

        valid_frame = "\u28ff" * 18
        control.present(valid_frame)

        self.assertEqual(
            control.GetValue(),
            valid_frame,
        )

    def test_present_does_not_generate_text_event(self):
        control = self.create_control(18)
        wx.Yield()

        events = []

        def on_text(event):
            events.append(event.GetString())
            event.Skip()

        control.Bind(wx.EVT_TEXT, on_text)

        control.present("\u28ff" * 18)
        wx.Yield()

        self.assertEqual(len(events), 0)

    def test_present_does_not_generate_input_events(self):
        control = self.create_control(18)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control.present("\u28ff" * 18)
            control.present("\u2801" * 18)
            control.present("\u2800" * 18)

        wx.Yield()

        self.assertEqual(len(self.queue), 0)

    def test_refresh_moves_cursor_from_zero_to_one(self):
        control = self.create_control(18)
        control.SetInsertionPoint(0)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control._refresh_braille()

        self.assertEqual(control.GetInsertionPoint(), 1)

    def test_second_refresh_moves_cursor_from_one_to_two(self):
        control = self.create_control(18)
        control.SetInsertionPoint(0)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control._refresh_braille()
            self.assertEqual(control.GetInsertionPoint(), 1)

            control._refresh_braille()
            self.assertEqual(control.GetInsertionPoint(), 2)

    def test_refresh_sequence_independent_of_external_cursor_movement(self):
        control = self.create_control(18)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            for position, expected in ((10, 1), (5, 2), (0, 1), (8, 2)):
                with self.subTest(position=position, expected=expected):
                    control.SetInsertionPoint(position)
                    control._refresh_braille()

                    self.assertEqual(
                        control.GetInsertionPoint(),
                        expected,
                    )

    def test_successive_refreshes_alternate_cursor(self):
        control = self.create_control(18)
        control.SetInsertionPoint(0)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            for expected_position in (1, 2, 1, 2, 1, 2):
                with self.subTest(position=expected_position):
                    control._refresh_braille()

                    self.assertEqual(
                        control.GetInsertionPoint(),
                        expected_position,
                    )

    def test_refresh_skipped_when_not_focused(self):
        control = self.create_control(18)
        control.SetInsertionPoint(10)

        with patch.object(
            control, "HasFocus", return_value=False
        ):
            control._refresh_braille()

        self.assertEqual(control.GetInsertionPoint(), 10)

    def test_refresh_skipped_for_small_displays(self):
        for cell_count in (1, 2):
            with self.subTest(cell_count=cell_count):
                control = self.create_control(cell_count)
                control.SetInsertionPoint(0)

                with patch.object(
                    control, "HasFocus", return_value=True
                ), patch.object(
                    control, "SetInsertionPoint",
                    wraps=control.SetInsertionPoint,
                ) as set_position:
                    control._refresh_braille()
                    set_position.assert_not_called()

                self.assertEqual(control.GetInsertionPoint(), 0)

                control.Destroy()

    def test_refresh_supported_display_lengths(self):
        for cell_count in (3, 14, 18, 20, 40, 80):
            with self.subTest(cell_count=cell_count):
                control = self.create_control(cell_count)
                control.SetInsertionPoint(0)

                with patch.object(
                    control, "HasFocus", return_value=True
                ):
                    control._refresh_braille()
                    self.assertEqual(
                        control.GetInsertionPoint(), 1
                    )

                    control._refresh_braille()
                    self.assertEqual(
                        control.GetInsertionPoint(), 2
                    )

                control.Destroy()

    def test_refresh_preserves_text(self):
        control = self.create_control(18)
        braille = "\u28ff" * 18
        control.ChangeValue(braille)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control._refresh_braille()

        self.assertEqual(control.GetValue(), braille)

    def test_refresh_does_not_generate_text_event(self):
        control = self.create_control(18)
        wx.Yield()

        events = []

        def on_text(event):
            events.append(event.GetString())
            event.Skip()

        control.Bind(wx.EVT_TEXT, on_text)
        control.SetInsertionPoint(0)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control._refresh_braille()

        wx.Yield()

        self.assertEqual(len(events), 0)

    def test_refresh_does_not_generate_input_event(self):
        control = self.create_control(18)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control._refresh_braille()

        wx.Yield()

        self.assertEqual(len(self.queue), 0)

    def test_present_triggers_refresh(self):
        control = self.create_control(18)
        control.SetInsertionPoint(0)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            control.present("\u28ff" * 18)

        self.assertEqual(control.GetInsertionPoint(), 1)

    def test_successive_presentations_alternate_cursor(self):
        control = self.create_control(18)
        control.SetInsertionPoint(0)

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            for index in range(6):
                braille = chr(0x2801 + index) * 18
                expected_position = 1 + index % 2

                with self.subTest(frame=index):
                    control.present(braille)

                    self.assertEqual(
                        control.GetInsertionPoint(),
                        expected_position,
                    )

    def test_identical_presentations_alternate_cursor(self):
        control = self.create_control(18)
        control.SetInsertionPoint(0)

        braille = "\u28ff" * 18

        with patch.object(
            control, "HasFocus", return_value=True
        ):
            for expected_position in (1, 2, 1, 2):
                control.present(braille)

                self.assertEqual(
                    control.GetInsertionPoint(),
                    expected_position,
                )

    def test_invalid_presentation_does_not_trigger_refresh(self):
        control = self.create_control(18)
        control.SetInsertionPoint(10)

        with patch.object(
            control, "_refresh_braille"
        ) as refresh:
            with self.assertRaises(ValueError):
                control.present("a" * 18)

            refresh.assert_not_called()

        self.assertEqual(control.GetInsertionPoint(), 10)

    def test_unfocused_presentation_updates_text(self):
        control = self.create_control(18)
        braille = "\u28ff" * 18

        with patch.object(
            control, "HasFocus", return_value=False
        ):
            control.present(braille)

        self.assertEqual(control.GetValue(), braille)
        self.assertEqual(control.GetInsertionPoint(), 0)

    def test_skipped_refresh_does_not_advance_sequence(self):
        control = self.create_control(18)

        with patch.object(control, "HasFocus", return_value=False):
            control._refresh_braille()

        with patch.object(control, "HasFocus", return_value=True):
            control._refresh_braille()
            self.assertEqual(control.GetInsertionPoint(), 1)

        with patch.object(control, "HasFocus", return_value=False):
            control._refresh_braille()
            control._refresh_braille()

            self.assertEqual(control.GetInsertionPoint(), 1)

        with patch.object(control, "HasFocus", return_value=True):
            control._refresh_braille()
            self.assertEqual(control.GetInsertionPoint(), 2)

    def test_unfocused_presentations_do_not_advance_refresh_sequence(self):
        control = self.create_control(18)

        with patch.object(control, "HasFocus", return_value=True):
            control.present("\u2801" * 18)
            self.assertEqual(control.GetInsertionPoint(), 1)

        with patch.object(control, "HasFocus", return_value=False):
            control.present("\u2802" * 18)
            control.present("\u2803" * 18)
            self.assertEqual(control.GetValue(), "\u2803" * 18)

        with patch.object(control, "HasFocus", return_value=True):
            control.present("\u2804" * 18)
            self.assertEqual(control.GetInsertionPoint(), 2)

    def test_invalid_presentation_does_not_advance_refresh_sequence(self):
        control = self.create_control(18)

        with patch.object(control, "HasFocus", return_value=True):
            control.present("\u2801" * 18)
            self.assertEqual(control.GetInsertionPoint(), 1)

            with self.assertRaises(ValueError):
                control.present("a" * 18)

            self.assertEqual(control.GetInsertionPoint(), 1)
            self.assertEqual(control.GetValue(), "\u2801" * 18)

            control.present("\u2802" * 18)
            self.assertEqual(control.GetInsertionPoint(), 2)

    def test_small_display_presentation_updates_text_without_refresh(self):
        for cell_count in (1, 2):
            with self.subTest(cell_count=cell_count):
                control = self.create_control(cell_count)

                with patch.object(
                    control, "HasFocus", return_value=True
                ), patch.object(
                    control, "SetInsertionPoint",
                    wraps=control.SetInsertionPoint,
                ) as set_position:
                    control.present("\u28ff" * cell_count)
                    set_position.assert_not_called()

                self.assertEqual(
                    control.GetValue(), "\u28ff" * cell_count
                )
                self.assertEqual(control.GetInsertionPoint(), 0)

                control.Destroy()

    def test_refresh_sequence_survives_change_value(self):
        control = self.create_control(18)

        with patch.object(control, "HasFocus", return_value=True):
            for index, expected in enumerate((1, 2, 1, 2)):
                with self.subTest(index=index):
                    control.ChangeValue(chr(0x2801 + index) * 18)
                    self.assertEqual(control.GetInsertionPoint(), 0)

                    control._refresh_braille()

                    self.assertEqual(
                        control.GetInsertionPoint(), expected
                    )

class TestCursorRouting(unittest.TestCase):
    """Test cursor routing through native selection messages."""

    @classmethod
    def setUpClass(cls) -> None:
        """Initialize wxPython if necessary."""
        cls.app = wx.GetApp()

        if cls.app is None:
            cls.app = wx.App(False)

    def setUp(self) -> None:
        """Create a braille text control and mock message origin."""
        self.cell_count = 18
        self.event_queue = EventQueue[InputEvent]()

        self.frame = wx.Frame(None)
        self.addCleanup(self.frame.Destroy)

        self.control = BrailleTextControl(
            parent=self.frame,
            cell_count=self.cell_count,
            event_queue=self.event_queue,
        )

        self.origin_patcher = patch.object(
            NativeMessageHook,
            "is_cross_thread_message",
            return_value=True,
        )

        self.mock_is_cross_thread = self.origin_patcher.start()
        self.addCleanup(self.origin_patcher.stop)

        self.event_queue.clear()

    def send_selection(
        self,
        start: int,
        end: int,
        cross_thread: bool = True,
    ) -> None:
        """Simulate a native selection message.

        Args:
            start: Starting selection position.
            end: Ending selection position.
            cross_thread: Whether the message originated from
                another thread.
        """
        self.mock_is_cross_thread.return_value = cross_thread

        self.control._on_native_message(
            EM_SETSEL,
            start,
            end,
        )

    def assert_routing_events(
        self,
        expected_indices: list[int],
    ) -> None:
        """Verify the type, number, and order of queued events.

        Args:
            expected_indices: Expected cell indices in FIFO order.
        """
        events = self.event_queue.drain()

        self.assertEqual(len(events), len(expected_indices))

        for event, expected_index in zip(
            events,
            expected_indices,
        ):
            self.assertIsInstance(event, CursorRoutingEvent)
            self.assertEqual(event.cell_index, expected_index)

    def test_valid_cursor_routing(self) -> None:
        """A valid cross-thread selection generates a routing event."""
        self.send_selection(5, 5)

        self.assert_routing_events([5])
        self.mock_is_cross_thread.assert_called_once_with()

    def test_local_selection_ignored(self) -> None:
        """Locally generated selections do not generate events."""
        self.send_selection(5, 5, cross_thread=False)

        self.assert_routing_events([])

    def test_unrelated_message_ignored(self) -> None:
        """Unrelated native messages do not generate routing events."""
        WM_KEYDOWN = 0x0100

        self.control._on_native_message(
            WM_KEYDOWN,
            5,
            5,
        )

        self.assert_routing_events([])

    def test_unrelated_message_skips_origin_detection(self) -> None:
        """Message origin is not inspected for unrelated messages."""
        WM_KEYDOWN = 0x0100

        self.control._on_native_message(
            WM_KEYDOWN,
            0,
            0,
        )

        self.mock_is_cross_thread.assert_not_called()

    def test_first_cell(self) -> None:
        """Routing to cell zero generates a valid event."""
        self.send_selection(0, 0)

        self.assert_routing_events([0])

    def test_last_cell(self) -> None:
        """Routing to the final display cell generates an event."""
        last_cell = self.cell_count - 1

        self.send_selection(last_cell, last_cell)

        self.assert_routing_events([last_cell])

    def test_negative_cell_index(self) -> None:
        """A negative cell index does not generate an event."""
        self.send_selection(-1, -1)

        self.assert_routing_events([])

    def test_cell_index_equal_to_cell_count(self) -> None:
        """A position immediately after the final cell is rejected."""
        self.send_selection(
            self.cell_count,
            self.cell_count,
        )

        self.assert_routing_events([])

    def test_cell_index_beyond_display(self) -> None:
        """A position beyond the display length is rejected."""
        self.send_selection(
            self.cell_count + 10,
            self.cell_count + 10,
        )

        self.assert_routing_events([])

    def test_forward_selection_range(self) -> None:
        """A forward text selection is not a routing request."""
        self.send_selection(3, 7)

        self.assert_routing_events([])

    def test_backward_selection_range(self) -> None:
        """A backward text selection is not a routing request."""
        self.send_selection(7, 3)

        self.assert_routing_events([])

    def test_native_selection_reset(self) -> None:
        """Native selection reset parameters are rejected."""
        unsigned_negative_one = ctypes.c_size_t(-1).value

        self.send_selection(
            unsigned_negative_one,
            -1,
        )

        self.assert_routing_events([])

    def test_select_all(self) -> None:
        """A select-all request is not a routing event."""
        self.send_selection(0, -1)

        self.assert_routing_events([])

    def test_repeated_routing_same_cell(self) -> None:
        """Repeated routing requests generate independent events."""
        self.send_selection(5, 5)
        self.send_selection(5, 5)
        self.send_selection(5, 5)

        self.assert_routing_events([5, 5, 5])

    def test_multiple_routing_events_preserve_order(self) -> None:
        """Routing events are queued in the order received."""
        self.send_selection(5, 5)
        self.send_selection(10, 10)
        self.send_selection(2, 2)
        self.send_selection(17, 17)

        self.assert_routing_events([5, 10, 2, 17])

    def test_interleaved_local_and_cross_thread_messages(self) -> None:
        """Local selection changes do not interfere with routing."""
        self.send_selection(0, 0, cross_thread=False)
        self.send_selection(5, 5, cross_thread=True)
        self.send_selection(1, 1, cross_thread=False)
        self.send_selection(10, 10, cross_thread=True)
        self.send_selection(0, 0, cross_thread=False)
        self.send_selection(2, 2, cross_thread=True)

        self.assert_routing_events([5, 10, 2])

    def test_invalid_messages_do_not_interfere_with_routing(self) -> None:
        """Invalid requests do not affect subsequent valid requests."""
        self.send_selection(5, 5)
        self.send_selection(-1, -1)
        self.send_selection(3, 7)
        self.send_selection(18, 18)
        self.send_selection(10, 10)

        self.assert_routing_events([5, 10])


if __name__ == "__main__":
    unittest.main()


if __name__ == "__main__":
    unittest.main()
