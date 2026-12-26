import ctypes
import unittest
from ctypes import wintypes
from unittest.mock import Mock, patch

from bdgl.backends.windows.native import (
    CROSS_THREAD_MASK,
    ISMEX_CALLBACK,
    ISMEX_NOSEND,
    ISMEX_NOTIFY,
    ISMEX_REPLIED,
    ISMEX_SEND,
    NativeMessageHook,
)


class TestNativeMessageOrigin(unittest.TestCase):
    """Test native Windows message origin detection."""

    def setUp(self) -> None:
        """Create an uninstalled hook, substituting missing Win32 APIs."""
        if not hasattr(ctypes, "WINFUNCTYPE"):
            self.enterContext(
                patch.object(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE, create=True)
            )

        if not hasattr(ctypes, "WinDLL"):
            self.enterContext(
                patch.object(
                    ctypes, "WinDLL", create=True, side_effect=lambda name: Mock()
                )
            )

        self.hook = NativeMessageHook(
            hwnd=0,
            callback=Mock(),
        )

    def test_message_status_constants(self) -> None:
        """Verify that message flags match their Win32 values."""
        self.assertEqual(ISMEX_NOSEND, 0x0000)
        self.assertEqual(ISMEX_SEND, 0x0001)
        self.assertEqual(ISMEX_NOTIFY, 0x0002)
        self.assertEqual(ISMEX_CALLBACK, 0x0004)
        self.assertEqual(ISMEX_REPLIED, 0x0008)

    def test_cross_thread_mask(self) -> None:
        """Verify that the mask contains only delivery flags."""
        self.assertEqual(CROSS_THREAD_MASK, 0x0007)

    def test_in_send_message_ex_argtypes(self) -> None:
        """Verify the native function argument configuration."""
        self.assertEqual(
            self.hook._in_send_message_ex.argtypes,
            [ctypes.c_void_p],
        )

    def test_in_send_message_ex_restype(self) -> None:
        """Verify the native function return type."""
        self.assertIs(
            self.hook._in_send_message_ex.restype,
            wintypes.DWORD,
        )

    def assert_message_origin(
        self,
        flags: int,
        expected: bool,
    ) -> None:
        """Verify message classification for a given flag combination."""
        with patch.object(
            self.hook,
            "_in_send_message_ex",
            return_value=flags,
        ) as mock_in_send_message_ex:
            result = self.hook.is_cross_thread_message()

            self.assertIs(result, expected)
            mock_in_send_message_ex.assert_called_once_with(None)

    def test_no_send_message(self) -> None:
        """A message without delivery flags is not cross-thread."""
        self.assert_message_origin(ISMEX_NOSEND, False)

    def test_send_message(self) -> None:
        """A synchronously sent message is cross-thread."""
        self.assert_message_origin(ISMEX_SEND, True)

    def test_notify_message(self) -> None:
        """A notification delivery flag indicates a cross-thread message."""
        self.assert_message_origin(ISMEX_NOTIFY, True)

    def test_callback_message(self) -> None:
        """A callback delivery flag indicates a cross-thread message."""
        self.assert_message_origin(ISMEX_CALLBACK, True)

    def test_replied_flag_only(self) -> None:
        """The replied flag alone does not establish message origin."""
        self.assert_message_origin(ISMEX_REPLIED, False)

    def test_send_message_with_replied(self) -> None:
        """A replied synchronous message remains cross-thread."""
        self.assert_message_origin(
            ISMEX_SEND | ISMEX_REPLIED,
            True,
        )

    def test_notify_message_with_replied(self) -> None:
        """The replied flag does not invalidate the notify flag."""
        self.assert_message_origin(
            ISMEX_NOTIFY | ISMEX_REPLIED,
            True,
        )

    def test_callback_message_with_replied(self) -> None:
        """The replied flag does not invalidate the callback flag."""
        self.assert_message_origin(
            ISMEX_CALLBACK | ISMEX_REPLIED,
            True,
        )

    def test_combined_delivery_flags(self) -> None:
        """Multiple delivery flags are classified as cross-thread."""
        self.assert_message_origin(
            ISMEX_SEND | ISMEX_NOTIFY | ISMEX_CALLBACK,
            True,
        )

    def test_all_flags_combined(self) -> None:
        """All defined flags combined are classified as cross-thread."""
        self.assert_message_origin(
            ISMEX_SEND | ISMEX_NOTIFY | ISMEX_CALLBACK | ISMEX_REPLIED,
            True,
        )

    def test_unknown_flag(self) -> None:
        """An unknown flag alone does not indicate cross-thread delivery."""
        self.assert_message_origin(0x0010, False)

    def test_unknown_flag_with_delivery_flag(self) -> None:
        """Unknown flags do not invalidate recognized delivery flags."""
        self.assert_message_origin(
            0x0010 | ISMEX_SEND,
            True,
        )

    def test_unknown_flag_with_replied_flag(self) -> None:
        """Unknown flags combined with REPLIED do not establish origin."""
        self.assert_message_origin(
            0x0010 | ISMEX_REPLIED,
            False,
        )

    def test_message_origin_not_cached(self) -> None:
        """Message origin is evaluated independently on every call."""
        with patch.object(
            self.hook,
            "_in_send_message_ex",
            side_effect=[
                ISMEX_NOSEND,
                ISMEX_SEND,
                ISMEX_NOSEND,
            ],
        ) as mock_in_send_message_ex:
            self.assertIs(
                self.hook.is_cross_thread_message(),
                False,
            )
            self.assertIs(
                self.hook.is_cross_thread_message(),
                True,
            )
            self.assertIs(
                self.hook.is_cross_thread_message(),
                False,
            )

            self.assertEqual(
                mock_in_send_message_ex.call_count,
                3,
            )


if __name__ == "__main__":
    unittest.main()
