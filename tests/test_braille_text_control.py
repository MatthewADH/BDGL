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
    from bdgl.input.events import InputEvent
    from bdgl.input.queue import EventQueue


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


if __name__ == "__main__":
    unittest.main()
