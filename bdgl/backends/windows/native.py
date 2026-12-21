"""Windows native message interception utilities."""

import ctypes
import logging
from collections.abc import Callable
from ctypes import wintypes


# Windows window destruction message.
WM_NCDESTROY = 0x0082
# Windows set selection message.
EM_SETSEL = 0x00B1

# Pointer-sized integer types for 32-bit and 64-bit compatibility.
UINT_PTR = ctypes.c_size_t
INT_PTR = ctypes.c_ssize_t

# InSendMessageEx message status flags.ISMEX_NOSEND = 0x0000
ISMEX_NOSEND = 0x0000
ISMEX_SEND = 0x0001
ISMEX_NOTIFY = 0x0002
ISMEX_CALLBACK = 0x0004
ISMEX_REPLIED = 0x0008

# Flags indicating that a message was sent from another thread.
CROSS_THREAD_MASK = ISMEX_SEND | ISMEX_NOTIFY | ISMEX_CALLBACK


class NativeMessageHook:
    """Observe native Windows messages for an existing window.

    Installs a subclass procedure on a Windows window or control,
    allowing a Python callback to observe incoming messages before
    normal Windows message processing occurs.

    The registered callback cannot consume or modify messages.
    Window destruction is handled internally by the hook.

    The hook provides cross-thread message detection, allowing
    observers to distinguish messages sent from another thread
    from messages generated locally or delivered through the
    message queue.

    Installation and removal must occur on the thread that owns
    the native window.

    The owning component must retain the hook instance while it
    is installed to prevent garbage collection of the native
    callback.
    """
    def __init__(
        self,
        hwnd: int,
        callback: Callable[[int, int, int], None],
    ) -> None:
        """Initialize an uninstalled native message hook.

        Args:
            hwnd: Native Windows handle of the window to monitor.
            callback: Function accepting a message identifier,
                wParam, and lParam.
        """
        self._hwnd = hwnd
        self._callback = callback
        self._is_installed = False
        self._subclass_id = 1
        self._window_destroyed = False

        # Define the native subclass procedure signature.
        callback_type = ctypes.WINFUNCTYPE(
            INT_PTR,        # Return type (LRESULT)
            wintypes.HWND,  # Window handle
            wintypes.UINT,  # Message identifier
            UINT_PTR,       # wParam
            INT_PTR,        # lParam
            UINT_PTR,       # Subclass ID
            UINT_PTR,       # Reference data
        )

        # Load the Windows Common Controls library.
        self._comctl32 = ctypes.WinDLL("comctl32")

        # Configure SetWindowSubclass.
        self._set_window_subclass = self._comctl32.SetWindowSubclass
        self._set_window_subclass.argtypes = [
            wintypes.HWND,
            callback_type,
            UINT_PTR,
            UINT_PTR,
        ]
        self._set_window_subclass.restype = wintypes.BOOL

        # Configure RemoveWindowSubclass.
        self._remove_window_subclass = self._comctl32.RemoveWindowSubclass
        self._remove_window_subclass.argtypes = [
            wintypes.HWND,
            callback_type,
            UINT_PTR,
        ]
        self._remove_window_subclass.restype = wintypes.BOOL

        # Configure DefSubclassProc.
        self._def_subclass_proc = self._comctl32.DefSubclassProc
        self._def_subclass_proc.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            UINT_PTR,
            INT_PTR,
        ]
        self._def_subclass_proc.restype = INT_PTR

        # Retain the native callback to prevent garbage collection
        # while Windows holds a reference to its function pointer.
        self._native_callback = callback_type(self._subclass_proc)

        # Load the Windows User Interface library.
        self._user32 = ctypes.WinDLL("user32")

        # Configure InSendMessageEx for cross-thread message detection.
        self._in_send_message_ex = self._user32.InSendMessageEx
        self._in_send_message_ex.argtypes = [ctypes.c_void_p]
        self._in_send_message_ex.restype = wintypes.DWORD

    def _subclass_proc(
        self,
        hwnd: int,
        message: int,
        wparam: int,
        lparam: int,
        subclass_id: int,
        ref_data: int,
    ) -> int:
        """Process an incoming native Windows message.

        Notify the registered observer before forwarding the
        message for normal processing. Handle window destruction
        internally by uninstalling the hook.

        Exceptions raised during observation or cleanup are logged.

        Args:
            hwnd: Handle of the window receiving the message.
            message: Windows message identifier.
            wparam: Message-specific unsigned parameter.
            lparam: Message-specific signed parameter.
            subclass_id: Identifier of the subclass registration.
            ref_data: Application-defined subclass reference data.

        Returns:
            The result of normal Windows message processing.
        """
        try:
            if message == WM_NCDESTROY:
                self._window_destroyed = True
                try:
                    self.uninstall()
                finally:
                    # Retire the hook regardless of whether native
                    # removal succeeded. The window is being destroyed.
                    self._is_installed = False
            else:
                self._callback(message, wparam, lparam)
        except Exception:
            logging.exception("Native message processing failed")

        return self._def_subclass_proc(
            hwnd,
            message,
            wparam,
            lparam,
        )

    def install(self) -> None:
        """Install the native message hook.

        Does nothing if the hook is already installed.

        Raises:
            RuntimeError: If window destruction has been detected.
            OSError: If Windows fails to install the subclass.
        """
        if self._window_destroyed:
            raise RuntimeError(
                "Cannot install a hook on a destroyed window"
            )

        if self._is_installed:
            return

        if not self._set_window_subclass(
            self._hwnd,
            self._native_callback,
            self._subclass_id,
            0,
        ):
            raise OSError("SetWindowSubclass failed")

        self._is_installed = True

    def uninstall(self) -> None:
        """Remove the native message hook.

        Does nothing if the hook is not installed. If removal
        fails, the installation state remains unchanged.

        Raises:
            OSError: If Windows fails to remove the subclass.
        """
        if not self._is_installed:
            return

        if not self._remove_window_subclass(
            self._hwnd,
            self._native_callback,
            self._subclass_id,
        ):
            raise OSError("RemoveWindowSubclass failed")

        self._is_installed = False

    def is_cross_thread_message(self) -> bool:
        """Determine whether the current message was sent from another thread.

        Uses the Windows InSendMessageEx function to inspect the
        delivery status of the message currently being processed.

        This method should be called synchronously from within
        the registered native message observer. The result
        reflects the current message processing context rather
        than the state of the hook instance.

        A cross-thread message may originate from another thread
        in the same process or from a different process.

        Returns:
            True if the current message was sent from another
            thread, otherwise False.
        """
        return bool(
            self._in_send_message_ex(None) & CROSS_THREAD_MASK
        )        

    @property
    def is_installed(self) -> bool:
        """Return the tracked installation state of the hook."""
        return self._is_installed